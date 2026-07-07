from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import subprocess
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path

from app.experiments.layout_bank import generate_layout_bank, save_layout_bank
from app.experiments.policies import SHIP_LENGTHS, all_coordinates, probability_map, select_target
from app.experiments.visualize_layouts import generate_visual_set
from app.services.quantum_executor import QiskitLocalExecutor


LEVELS = ("L0", "L1", "L2", "L3")
POLICIES = ("random", "checkerboard", "belief", "greedy")
MAIN_PROBABILITY = 0.50
SENSITIVITY_PROBABILITIES = (0.25, 0.75)
START_ORDERS = ("P1", "P2")
BOARD_SIZES = (5, 10)
ATTACK_TYPES = ("bomb", "torpedo")


def _attacker_order(start_order: str) -> list[str]:
    return ["P1", "P2"] if start_order == "P1" else ["P2", "P1"]


def _sample_transition(executor, event_type: str, probability: float) -> dict:
    return executor.sample_rule_bit(
        event_type=event_type,
        probability=probability,
        metadata={"experiment": True},
    )


def _sample_correlated_transition(executor, probability: float) -> dict:
    return executor.sample_correlated_bits(
        event_type="correlated_link",
        probability=probability,
        metadata={"experiment": True},
    )


def _side_key(side: str) -> str:
    return "p1" if side == "P1" else "p2"


def _fleet_state(trial: dict, side: str, level: str) -> dict[str, dict]:
    layout_key = "p1_layout" if side == "P1" else "p2_layout"
    branch_bank = trial.get("branch_candidates", {}).get(_side_key(side), {})
    fleet: dict[str, dict] = {}

    for ship in trial[layout_key]:
        ship_id = ship["ship_id"]
        if level in ("L2", "L3"):
            branch_cells = branch_bank.get(ship_id, [ship["cells"], ship["cells"]])
            if len(branch_cells) == 1:
                branch_cells = [branch_cells[0], branch_cells[0]]
            branches = [
                {"index": index, "cells": list(cells), "active": None}
                for index, cells in enumerate(branch_cells[:2])
            ]
            collapsed = False
            active_branch_index = None
        else:
            branches = [{"index": 0, "cells": list(ship["cells"]), "active": True}]
            collapsed = True
            active_branch_index = 0

        fleet[ship_id] = {
            "ship_id": ship_id,
            "length": ship["length"],
            "branches": branches,
            "collapsed": collapsed,
            "active_branch_index": active_branch_index,
            "damage": set(),
        }

    return fleet


def _active_cells(ship: dict) -> list[str]:
    active_index = ship["active_branch_index"]
    if active_index is None:
        return []
    return ship["branches"][active_index]["cells"]


def _candidate_at(fleet: dict[str, dict], coordinate: str) -> dict | None:
    for ship in fleet.values():
        if ship["collapsed"]:
            cells = _active_cells(ship)
            if coordinate in cells:
                return {
                    "ship": ship,
                    "ship_id": ship["ship_id"],
                    "branch_index": ship["active_branch_index"],
                    "segment_index": cells.index(coordinate),
                    "coordinate": coordinate,
                }
            continue

        for branch in ship["branches"]:
            cells = branch["cells"]
            if coordinate in cells:
                return {
                    "ship": ship,
                    "ship_id": ship["ship_id"],
                    "branch_index": branch["index"],
                    "segment_index": cells.index(coordinate),
                    "coordinate": coordinate,
                }

    return None


def _collapse_ship(ship: dict, branch_index: int) -> list[str]:
    branch_index = min(max(int(branch_index), 0), len(ship["branches"]) - 1)
    ship["collapsed"] = True
    ship["active_branch_index"] = branch_index
    for branch in ship["branches"]:
        branch["active"] = branch["index"] == branch_index
    return _active_cells(ship)


def _apply_damage(fleet: dict[str, dict], ship_id: str, segment_index: int) -> dict:
    ship = fleet[ship_id]
    cells = _active_cells(ship)
    if segment_index < 0 or segment_index >= len(cells):
        return {"applied": False, "coordinate": None, "result": "miss"}
    if segment_index in ship["damage"]:
        return {"applied": False, "coordinate": cells[segment_index], "result": "miss"}

    ship["damage"].add(segment_index)
    return {
        "applied": True,
        "coordinate": cells[segment_index],
        "result": "sunk" if len(ship["damage"]) >= ship["length"] else "hit",
    }


def _fleet_destroyed(fleet: dict[str, dict]) -> bool:
    return all(len(ship["damage"]) >= ship["length"] for ship in fleet.values())


def _sunk_count(fleet: dict[str, dict]) -> int:
    return sum(1 for ship in fleet.values() if len(ship["damage"]) >= ship["length"])


def _damaged_coordinates(fleet: dict[str, dict]) -> set[str]:
    damaged: set[str] = set()
    for ship in fleet.values():
        cells = _active_cells(ship)
        for segment_index in ship["damage"]:
            if 0 <= segment_index < len(cells):
                damaged.add(cells[segment_index])
    return damaged


def _link_state(trial: dict, level: str) -> list[dict]:
    if level != "L3":
        return []
    return [
        {
            "link_id": f"link_{index + 1}",
            "active": True,
            "p1_ship_id": link["p1_ship_id"],
            "p1_segment_index": link["p1_segment_index"],
            "p1_coord": link.get("p1_coord"),
            "p2_ship_id": link["p2_ship_id"],
            "p2_segment_index": link["p2_segment_index"],
            "p2_coord": link.get("p2_coord"),
        }
        for index, link in enumerate(trial.get("link_candidates", []))
    ]


def _experiment_event_record(sample: dict, mapped_gameplay_result: dict) -> dict:
    return {
        "event_type": sample.get("event_type"),
        "measurement_output": sample.get("measurement_output"),
        "circuit_type": sample.get("circuit_type"),
        "source": sample.get("source"),
        "backend": sample.get("backend"),
        "probability": sample.get("probability"),
        "mapped_gameplay_result": mapped_gameplay_result,
    }


def _target_selection(
    policy: str,
    board_size: int,
    shots: list[str],
    hits: set[str],
    misses: set[str],
    rng: random.Random,
) -> tuple[str, dict]:
    target = select_target(
        policy,
        board_size,
        shots,
        hits,
        misses,
        remaining_lengths=SHIP_LENGTHS,
        rng=rng,
    )
    info = {"policy": policy, "selected_coordinate": target}
    if policy in {"belief", "greedy"}:
        heatmap = probability_map(board_size, SHIP_LENGTHS, misses, hits)
        legal = [coord for coord in all_coordinates(board_size) if coord not in shots]
        max_score = max((heatmap.get(coord, 0.0) for coord in legal), default=0.0)
        ties = sorted(coord for coord in legal if heatmap.get(coord, 0.0) == max_score)
        info.update(
            {
                "selected_score": heatmap.get(target, 0.0),
                "max_legal_score": max_score,
                "tie_count": len(ties),
                "tie_break": "lexicographic",
            }
        )
    return target, info


def _maybe_resolve_branch(
    *,
    level: str,
    executor,
    probability: float,
    ship: dict,
    target: str,
    actor: str,
    defender: str,
    quantum_event_log: list[dict],
    branch_selection_log: list[dict],
    backend_sources: list[str],
) -> tuple[bool, int]:
    if level not in ("L2", "L3") or ship["collapsed"]:
        cells = _active_cells(ship)
        return target in cells, cells.index(target) if target in cells else -1

    branch_sample = _sample_transition(executor, "branch_resolution", probability)
    backend_sources.append(branch_sample.get("source", "unknown"))
    selected_index = int(branch_sample.get("bit", 0))
    active_cells = _collapse_ship(ship, selected_index)
    target_in_selected_branch = target in active_cells
    selected_segment_index = active_cells.index(target) if target_in_selected_branch else -1
    mapped_result = {
        "attacker": actor,
        "defender": defender,
        "ship_id": ship["ship_id"],
        "target": target,
        "selected_branch_index": selected_index,
        "active_branch_cells": active_cells,
        "inactive_branch_indices": [
            branch["index"] for branch in ship["branches"] if branch["index"] != selected_index
        ],
        "target_in_selected_branch": target_in_selected_branch,
    }
    quantum_event_log.append(_experiment_event_record(branch_sample, mapped_result))
    branch_selection_log.append(mapped_result)
    return target_in_selected_branch, selected_segment_index


def _resolve_correlated_links(
    *,
    links: list[dict],
    fleets: dict[str, dict[str, dict]],
    damaged_side: str,
    damaged_ship_id: str,
    damaged_segment_index: int,
    actor: str,
    executor,
    probability: float,
    quantum_event_log: list[dict],
    branch_selection_log: list[dict],
    link_resolution_log: list[dict],
    backend_sources: list[str],
) -> tuple[int, int]:
    resolved_links = 0
    correlated_damage = 0
    for link in links:
        if not link["active"]:
            continue

        if (
            damaged_side == "P1"
            and link["p1_ship_id"] == damaged_ship_id
            and link["p1_segment_index"] == damaged_segment_index
        ):
            partner_side = "P2"
            partner_ship_id = link["p2_ship_id"]
            partner_segment_index = link["p2_segment_index"]
        elif (
            damaged_side == "P2"
            and link["p2_ship_id"] == damaged_ship_id
            and link["p2_segment_index"] == damaged_segment_index
        ):
            partner_side = "P1"
            partner_ship_id = link["p1_ship_id"]
            partner_segment_index = link["p1_segment_index"]
        else:
            continue

        correlated_sample = _sample_correlated_transition(executor, probability)
        resolved_links += 1
        backend_sources.append(correlated_sample.get("source", "unknown"))
        bits = correlated_sample.get("bits", [0, 0])
        partner_ship = fleets[partner_side][partner_ship_id]

        selected_branch_index = partner_ship["active_branch_index"]
        if not partner_ship["collapsed"]:
            selected_branch_index = int(bits[0]) if bits else 0
            active_cells = _collapse_ship(partner_ship, selected_branch_index)
            branch_record = {
                "attacker": actor,
                "defender": partner_side,
                "ship_id": partner_ship_id,
                "target": None,
                "selected_branch_index": selected_branch_index,
                "active_branch_cells": active_cells,
                "inactive_branch_indices": [
                    branch["index"] for branch in partner_ship["branches"] if branch["index"] != selected_branch_index
                ],
                "target_in_selected_branch": True,
                "resolved_by": "correlated_link",
            }
            branch_selection_log.append(branch_record)

        damage_result = _apply_damage(fleets[partner_side], partner_ship_id, partner_segment_index)
        link["active"] = False
        link_record = {
            "link_id": link["link_id"],
            "attacker": actor,
            "triggered_side": damaged_side,
            "triggered_ship_id": damaged_ship_id,
            "triggered_segment_index": damaged_segment_index,
            "partner_side": partner_side,
            "partner_ship_id": partner_ship_id,
            "partner_segment_index": partner_segment_index,
            "partner_branch_index": selected_branch_index,
            "partner_coordinate": damage_result["coordinate"],
            "partner_destroyed": damage_result["applied"],
            "measurement_bits": bits,
        }
        quantum_event_log.append(_experiment_event_record(correlated_sample, link_record))
        link_resolution_log.append(link_record)
        if damage_result["applied"]:
            correlated_damage += 1

    return resolved_links, correlated_damage


def run_two_player_game(
    trial: dict,
    level: str,
    policy: str,
    probability: float | str | None,
    start_order: str,
    seed: int = 42,
    max_rounds: int | None = None,
) -> dict:
    board_size = trial["board_size"]
    effective_probability = MAIN_PROBABILITY if level == "L0" else float(probability)
    measurement_probability = "baseline" if level == "L0" else f"{effective_probability:.2f}"
    rng = random.Random(f"{seed}:{trial['trial_id']}:{level}:{policy}:{measurement_probability}:{start_order}")
    max_rounds = max_rounds or board_size * board_size * 50
    fleets = {
        "P1": _fleet_state(trial, "P1", level),
        "P2": _fleet_state(trial, "P2", level),
    }
    links = _link_state(trial, level)
    hits = {"P1": set(), "P2": set()}
    misses = {"P1": set(), "P2": set()}
    shots = {"P1": [], "P2": []}
    blocked_targets = {"P1": [], "P2": []}
    moves = {"P1": 0, "P2": 0}
    first_hit = {"P1": None, "P2": None}
    direct_hits = {"P1": 0, "P2": 0}
    direct_destructions = {"P1": 0, "P2": 0}
    correlated_events = {"P1": 0, "P2": 0}
    sunk_events = {"P1": 0, "P2": 0}
    quantum_events = 0
    terminal_caused_by_correlated_damage = False
    winner = "draw"
    draw_reason = "max_rounds"
    executor = QiskitLocalExecutor()
    executor_used = "qiskit_statevector" if executor.enabled else "classical_fallback"
    backend_sources = []
    quantum_event_log = []
    branch_selection_log = []
    link_resolution_log = []
    shot_log = []
    warnings = []

    for turn in range(1, max_rounds + 1):
        for player in _attacker_order(start_order):
            opponent = "P2" if player == "P1" else "P1"
            blocked_for_selection = sorted(set(blocked_targets[player]) | _damaged_coordinates(fleets[opponent]))
            target, target_info = _target_selection(policy, board_size, blocked_for_selection, hits[player], misses[player], rng)
            attack_type = rng.choice(ATTACK_TYPES)
            shots[player].append(target)
            moves[player] += 1

            before_sunk_total = _sunk_count(fleets["P1"]) + _sunk_count(fleets["P2"])
            candidate = _candidate_at(fleets[opponent], target)
            occupied_before_resolution = candidate is not None
            target_exists = False
            vulnerable = True
            vulnerability_bit = ""
            segment_index = -1
            damage_applied = False
            correlated_damage_this_shot = 0
            shot_warnings = []

            if candidate is None:
                misses[player].add(target)
                if target not in blocked_targets[player]:
                    blocked_targets[player].append(target)
            else:
                if level in ("L1", "L2", "L3"):
                    quantum_events += 1
                    transition = _sample_transition(executor, "vulnerability", effective_probability)
                    backend_sources.append(transition.get("source", "unknown"))
                    vulnerability_bit = transition.get("bit")
                    vulnerable = vulnerability_bit == 1
                    quantum_event_log.append(
                        _experiment_event_record(
                            transition,
                            mapped_gameplay_result={
                                "vulnerable": vulnerable,
                                "attack_type": attack_type,
                                "attacker": player,
                                "defender": opponent,
                                "target": target,
                                "ship_id": candidate["ship_id"],
                            },
                        )
                    )

                if level in ("L2", "L3") and not candidate["ship"]["collapsed"]:
                    quantum_events += 1
                target_exists, segment_index = _maybe_resolve_branch(
                    level=level,
                    executor=executor,
                    probability=effective_probability,
                    ship=candidate["ship"],
                    target=target,
                    actor=player,
                    defender=opponent,
                    quantum_event_log=quantum_event_log,
                    branch_selection_log=branch_selection_log,
                    backend_sources=backend_sources,
                )

                if target_exists and vulnerable:
                    damage_result = _apply_damage(fleets[opponent], candidate["ship_id"], segment_index)
                    damage_applied = bool(damage_result["applied"])
                    if damage_applied:
                        if damage_result["coordinate"] not in blocked_targets[player]:
                            blocked_targets[player].append(damage_result["coordinate"])
                        direct_hits[player] += 1
                        direct_destructions[player] += 1
                        hits[player].add(damage_result["coordinate"])
                        if first_hit[player] is None:
                            first_hit[player] = moves[player]

                        if level == "L3":
                            resolved_links, link_damage = _resolve_correlated_links(
                                links=links,
                                fleets=fleets,
                                damaged_side=opponent,
                                damaged_ship_id=candidate["ship_id"],
                                damaged_segment_index=segment_index,
                                actor=player,
                                executor=executor,
                                probability=effective_probability,
                                quantum_event_log=quantum_event_log,
                                branch_selection_log=branch_selection_log,
                                link_resolution_log=link_resolution_log,
                                backend_sources=backend_sources,
                            )
                            if resolved_links:
                                quantum_events += resolved_links
                            if link_damage:
                                correlated_events[player] += link_damage
                                correlated_damage_this_shot = link_damage
                else:
                    if not target_exists:
                        misses[player].add(target)
                        if target not in blocked_targets[player]:
                            blocked_targets[player].append(target)

            after_sunk_total = _sunk_count(fleets["P1"]) + _sunk_count(fleets["P2"])
            sunk_delta = max(0, after_sunk_total - before_sunk_total)
            sunk_events[player] += sunk_delta
            if correlated_damage_this_shot and sunk_delta:
                terminal_caused_by_correlated_damage = True

            shot_log.append(
                {
                    "turn": turn,
                    "player": player,
                    "target": target,
                    "attack_type": attack_type,
                    "occupied": occupied_before_resolution,
                    "target_exists_after_branch_resolution": target_exists,
                    "vulnerability_bit": vulnerability_bit,
                    "damage_applied": damage_applied,
                    "correlated_damage_events": correlated_damage_this_shot,
                    "selection": target_info,
                    "warnings": shot_warnings,
                }
            )

            p1_lost = _fleet_destroyed(fleets["P1"])
            p2_lost = _fleet_destroyed(fleets["P2"])
            if p1_lost or p2_lost:
                if p1_lost and p2_lost:
                    winner = "draw"
                    draw_reason = "simultaneous_completion"
                else:
                    winner = "P2" if p1_lost else "P1"
                    draw_reason = ""
                if correlated_damage_this_shot:
                    terminal_caused_by_correlated_damage = True
                return _result(
                    trial,
                    level,
                    policy,
                    measurement_probability,
                    effective_probability,
                    start_order,
                    winner,
                    draw_reason,
                    turn,
                    moves,
                    shots,
                    first_hit,
                    direct_hits,
                    direct_destructions,
                    correlated_events,
                    sunk_events,
                    quantum_events,
                    executor_used,
                    backend_sources,
                    quantum_event_log,
                    branch_selection_log,
                    link_resolution_log,
                    shot_log,
                    terminal_caused_by_correlated_damage,
                    warnings,
                )

    warnings.append("max_rounds_reached_before_terminal_fleet_sink")
    return _result(
        trial,
        level,
        policy,
        measurement_probability,
        effective_probability,
        start_order,
        winner,
        draw_reason,
        max_rounds,
        moves,
        shots,
        first_hit,
        direct_hits,
        direct_destructions,
        correlated_events,
        sunk_events,
        quantum_events,
        executor_used,
        backend_sources,
        quantum_event_log,
        branch_selection_log,
        link_resolution_log,
        shot_log,
        terminal_caused_by_correlated_damage,
        warnings,
    )


def _result(
    trial,
    level,
    policy,
    measurement_probability,
    effective_probability,
    start_order,
    winner,
    draw_reason,
    terminal_turns,
    moves,
    shots,
    first_hit,
    direct_hits,
    direct_destructions,
    correlated_events,
    sunk_events,
    quantum_events,
    executor_used,
    backend_sources,
    quantum_event_log,
    branch_selection_log,
    link_resolution_log,
    shot_log,
    terminal_caused_by_correlated_damage,
    warnings,
) -> dict:
    total_damage = direct_destructions["P1"] + direct_destructions["P2"] + correlated_events["P1"] + correlated_events["P2"]
    source = "none"
    if backend_sources:
        source = "+".join(sorted(set(backend_sources)))
    p1_packet_id = f"{trial['board_size']}x{trial['board_size']}:{trial['trial_id']}:P1"
    p2_packet_id = f"{trial['board_size']}x{trial['board_size']}:{trial['trial_id']}:P2"
    branch_indices: dict[str, dict[str, int]] = {"P1": {}, "P2": {}}
    for item in branch_selection_log:
        defender = item.get("defender")
        if defender in branch_indices:
            branch_indices[defender][item["ship_id"]] = item["selected_branch_index"]
    return {
        "board_size": trial["board_size"],
        "trial_id": trial["trial_id"],
        "layout_id": trial["trial_id"],
        "p1_layout_id": p1_packet_id,
        "p2_layout_id": p2_packet_id,
        "policy": policy,
        "level": level,
        "start_order": start_order,
        "measurement_probability": measurement_probability,
        "effective_probability": "" if level == "L0" else effective_probability,
        "executor_used": executor_used if level != "L0" else "none_baseline",
        "quantum_backend_source": source,
        "terminal_result": "draw" if winner == "draw" else f"{winner} win",
        "terminal_winner": winner,
        "winner": winner,
        "draw": winner == "draw",
        "draw_reason": draw_reason,
        "terminal_turns": terminal_turns,
        "p1_shots": moves["P1"],
        "p2_shots": moves["P2"],
        "p1_moves": moves["P1"],
        "p2_moves": moves["P2"],
        "p1_shot_sequence": json.dumps(shots["P1"], separators=(",", ":")),
        "p2_shot_sequence": json.dumps(shots["P2"], separators=(",", ":")),
        "p1_first_hit_turn": first_hit["P1"] or "",
        "p2_first_hit_turn": first_hit["P2"] or "",
        "first_hit_turn": min([turn for turn in first_hit.values() if turn is not None], default=""),
        "direct_target_hits": direct_hits["P1"] + direct_hits["P2"],
        "direct_target_destructions": direct_destructions["P1"] + direct_destructions["P2"],
        "correlated_damage_events": correlated_events["P1"] + correlated_events["P2"],
        "correlated_damage_coordinates": json.dumps(
            [entry["partner_coordinate"] for entry in link_resolution_log if entry.get("partner_destroyed")],
            separators=(",", ":"),
        ),
        "sunk_ship_events": sunk_events["P1"] + sunk_events["P2"],
        "total_damage_events": total_damage,
        "terminal_caused_or_accelerated_by_correlated_damage": terminal_caused_by_correlated_damage,
        "quantum_events_count": quantum_events,
        "selected_branch_indices": json.dumps(branch_indices, separators=(",", ":")),
        "correlated_link_candidates_used": json.dumps(
            [entry["link_id"] for entry in link_resolution_log],
            separators=(",", ":"),
        ),
        "quantum_event_log": json.dumps(quantum_event_log, separators=(",", ":")),
        "branch_selection_log": json.dumps(branch_selection_log, separators=(",", ":")),
        "link_resolution_log": json.dumps(link_resolution_log, separators=(",", ":")),
        "shot_log": json.dumps(shot_log, separators=(",", ":")),
        "l3_direct_hit_rate": (direct_hits["P1"] + direct_hits["P2"]) / max(moves["P1"] + moves["P2"], 1) if level == "L3" else "",
        "l3_correlated_damage_rate": (correlated_events["P1"] + correlated_events["P2"]) / max(moves["P1"] + moves["P2"], 1) if level == "L3" else "",
        "l3_direct_hits_per_move": direct_hits["P1"] / max(moves["P1"], 1) if level == "L3" else "",
        "l3_direct_destructions_per_move": direct_destructions["P1"] / max(moves["P1"], 1) if level == "L3" else "",
        "l3_correlated_damage_events_per_move": correlated_events["P1"] / max(moves["P1"], 1) if level == "L3" else "",
        "l3_total_damage_events_per_move": total_damage / max(moves["P1"] + moves["P2"], 1) if level == "L3" else "",
        "all_trials_two_player": True,
        "errors_warnings": json.dumps(warnings, separators=(",", ":")),
    }


def _probabilities_for_level(level: str, include_sensitivity: bool = True) -> tuple[float | str, ...]:
    if level == "L0":
        return ("baseline",)
    if include_sensitivity:
        return (0.25, 0.50, 0.75)
    return (0.50,)


def run_matrix(
    board_sizes=BOARD_SIZES,
    levels=LEVELS,
    policies=POLICIES,
    trials=40,
    seed=42,
    include_sensitivity: bool = True,
) -> list[dict]:
    rows: list[dict] = []
    for board_size in board_sizes:
        bank = generate_layout_bank(board_size, trials=trials, seed=seed)
        for trial in bank["trials"]:
            for level in levels:
                for policy in policies:
                    for probability in _probabilities_for_level(level, include_sensitivity):
                        for start_order in START_ORDERS:
                            rows.append(run_two_player_game(trial, level, policy, probability, start_order, seed=seed))
    return rows


def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _float(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _stdev(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    avg = _mean(values)
    return math.sqrt(sum((value - avg) ** 2 for value in values) / (len(values) - 1))


def _paired_p_value(differences: list[float]) -> float | str:
    if len(differences) < 2:
        return ""
    try:
        from scipy import stats

        return float(stats.ttest_1samp(differences, 0.0).pvalue)
    except Exception:
        return "scipy_unavailable"


def _effect_size(differences: list[float]) -> float:
    sd = _stdev(differences)
    return _mean(differences) / sd if sd else 0.0


def summarize(rows: list[dict]) -> list[dict]:
    grouped: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[(row["board_size"], row["policy"], row["level"], row["measurement_probability"])].append(row)

    l0_lookup = {
        (row["board_size"], row["policy"], row["trial_id"], row["start_order"]): _float(row["terminal_turns"])
        for row in rows
        if row["level"] == "L0"
    }

    summaries = []
    for (board_size, policy, level, probability), group in sorted(grouped.items()):
        turns = [_float(row["terminal_turns"]) for row in group]
        diffs = [
            _float(row["terminal_turns"]) - l0_lookup[(row["board_size"], row["policy"], row["trial_id"], row["start_order"])]
            for row in group
            if (row["board_size"], row["policy"], row["trial_id"], row["start_order"]) in l0_lookup
        ]
        p1_wins = sum(1 for row in group if row["winner"] == "P1")
        p2_wins = sum(1 for row in group if row["winner"] == "P2")
        draws = sum(1 for row in group if row["winner"] == "draw")
        total = len(group)
        starting_wins = sum(1 for row in group if row["winner"] == row["start_order"])
        p1_start = [row for row in group if row["start_order"] == "P1"]
        p2_start = [row for row in group if row["start_order"] == "P2"]
        p1_starting_win_rate = sum(1 for row in p1_start if row["winner"] == row["start_order"]) / len(p1_start) if p1_start else 0.0
        p2_starting_win_rate = sum(1 for row in p2_start if row["winner"] == row["start_order"]) / len(p2_start) if p2_start else 0.0
        summaries.append(
            {
                "board_size": board_size,
                "policy": policy,
                "level": level,
                "measurement_probability": probability,
                "n": total,
                "mean_terminal_turns": _mean(turns),
                "sd_terminal_turns": _stdev(turns),
                "ci95_terminal_turns": 1.96 * _stdev(turns) / math.sqrt(total) if total else 0.0,
                "paired_l_minus_l0_difference": _mean(diffs),
                "paired_p_value": _paired_p_value(diffs),
                "paired_effect_size": _effect_size(diffs),
                "p1_wins": p1_wins,
                "p2_wins": p2_wins,
                "draws": draws,
                "starting_player_advantage": starting_wins / total if total else 0.0,
                "win_rate_disparity": abs(p1_wins - p2_wins) / total if total else 0.0,
                "draw_rate": draws / total if total else 0.0,
                "mirrored_start_outcome_parity": 1.0 - abs(p1_starting_win_rate - p2_starting_win_rate),
                "l3_direct_hit_rate": _mean([_float(row["l3_direct_hit_rate"]) for row in group if row["l3_direct_hit_rate"]]),
                "l3_correlated_damage_rate": _mean([_float(row["l3_correlated_damage_rate"]) for row in group if row["l3_correlated_damage_rate"]]),
                "l3_terminal_acceleration_vs_paired_l0": -_mean(diffs) if level == "L3" and diffs else "",
            }
        )
    return summaries


def fairness_summary(rows: list[dict]) -> list[dict]:
    grouped: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[(row["board_size"], row["policy"], row["level"], row["measurement_probability"])].append(row)
    output = []
    for key, group in sorted(grouped.items()):
        board_size, policy, level, probability = key
        total = len(group)
        p1_wins = sum(1 for row in group if row["winner"] == "P1")
        p2_wins = sum(1 for row in group if row["winner"] == "P2")
        draws = sum(1 for row in group if row["winner"] == "draw")
        starting_wins = sum(1 for row in group if row["winner"] == row["start_order"])
        output.append(
            {
                "board_size": board_size,
                "policy": policy,
                "level": level,
                "measurement_probability": probability,
                "n": total,
                "p1_wins": p1_wins,
                "p2_wins": p2_wins,
                "draws": draws,
                "starting_player_win_rate": starting_wins / total if total else 0.0,
                "starting_player_advantage_over_50pct": (starting_wins / total - 0.5) if total else 0.0,
                "win_rate_disparity": abs(p1_wins - p2_wins) / total if total else 0.0,
                "draw_rate": draws / total if total else 0.0,
                "mean_terminal_turns": _mean([_float(row["terminal_turns"]) for row in group]),
            }
        )
    return output


def l3_decomposition_summary(rows: list[dict]) -> list[dict]:
    grouped: dict[tuple, list[dict]] = defaultdict(list)
    for row in rows:
        if row["level"] == "L3":
            grouped[(row["board_size"], row["policy"], row["measurement_probability"])].append(row)
    output = []
    for (board_size, policy, probability), group in sorted(grouped.items()):
        total_shots = sum(_float(row["p1_shots"]) + _float(row["p2_shots"]) for row in group)
        output.append(
            {
                "board_size": board_size,
                "policy": policy,
                "measurement_probability": probability,
                "n": len(group),
                "direct_target_hits": sum(_float(row["direct_target_hits"]) for row in group),
                "direct_target_destructions": sum(_float(row["direct_target_destructions"]) for row in group),
                "correlated_damage_events": sum(_float(row["correlated_damage_events"]) for row in group),
                "sunk_ship_events": sum(_float(row["sunk_ship_events"]) for row in group),
                "l3_direct_hit_rate": sum(_float(row["direct_target_hits"]) for row in group) / total_shots if total_shots else 0.0,
                "l3_correlated_damage_rate": sum(_float(row["correlated_damage_events"]) for row in group) / total_shots if total_shots else 0.0,
                "terminal_correlated_count": sum(
                    1 for row in group if str(row["terminal_caused_or_accelerated_by_correlated_damage"]) == "True"
                ),
            }
        )
    return output


def validate_belief_policy() -> dict:
    state = None
    results = []
    state = __import__("app.experiments.policies", fromlist=["BeliefState"]).BeliefState.from_ship_length(5, 3)
    results.append({"check": "initial_normalizes_to_1", "passed": abs(sum(state.states.values()) - 1.0) < 1e-9})
    state.update_miss("A1")
    results.append(
        {
            "check": "miss_removes_impossible_states",
            "passed": abs(sum(state.states.values()) - 1.0) < 1e-9 and all("A1" not in placement for placement in state.states),
        }
    )
    branch = next(iter(state.states))
    state.update_branch(list(branch))
    results.append(
        {
            "check": "branch_resolution_matches_selected_branch",
            "passed": len(state.states) == 1 and set(next(iter(state.states))) == set(branch),
        }
    )
    hits = {branch[0]}
    misses = {"A1"}
    heatmap = probability_map(5, SHIP_LENGTHS, misses, hits)
    target = select_target("belief", 5, shots=[], hits=hits, misses=misses)
    legal = [coord for coord in all_coordinates(5) if coord not in misses]
    max_score = max(heatmap.get(coord, 0.0) for coord in legal)
    ties = sorted(coord for coord in legal if heatmap.get(coord, 0.0) == max_score)
    results.append(
        {
            "check": "belief_selects_highest_scoring_legal_coordinate",
            "passed": heatmap.get(target, 0.0) == max_score and target == ties[0],
            "target": target,
            "score": heatmap.get(target, 0.0),
            "tie_count": len(ties),
            "tie_break": "lexicographic",
        }
    )
    return {
        "all_passed": all(item["passed"] for item in results),
        "checks": results,
    }


def _write_json(data: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2))


def _git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    except Exception:
        return "unavailable"


def _command_used(args: argparse.Namespace) -> str:
    return f"python -m app.experiments.runner --trials {args.trials} --seed {args.seed} --output-dir {args.output_dir}"


def _split_rows(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    main = [row for row in rows if row["level"] == "L0" or row["measurement_probability"] == "0.50"]
    sensitivity = [row for row in rows if row["level"] != "L0" and row["measurement_probability"] in {"0.25", "0.75"}]
    return main, sensitivity


def _expected_config_count() -> int:
    per_board_policy = 2 + (3 * 3 * 2)
    return len(BOARD_SIZES) * len(POLICIES) * per_board_policy


def _verify_counts(rows: list[dict], trials: int) -> dict:
    grouped: dict[tuple, int] = defaultdict(int)
    for row in rows:
        grouped[(row["board_size"], row["policy"], row["level"], row["measurement_probability"], row["start_order"])] += 1
    bad = {str(key): count for key, count in grouped.items() if count != trials}
    return {
        "completed_configurations": len(grouped),
        "expected_configurations": _expected_config_count(),
        "completed_games": len(rows),
        "expected_games": _expected_config_count() * trials,
        "bad_configuration_counts": bad,
        "all_configurations_have_40_runs": not bad and all(count == trials for count in grouped.values()),
        "l0_probability_values": sorted({row["measurement_probability"] for row in rows if row["level"] == "L0"}),
        "all_two_player": all(str(row.get("all_trials_two_player")) == "True" for row in rows),
    }


def _duplicate_branch_pair_count(layout_bank_path: Path) -> int:
    bank = json.loads(layout_bank_path.read_text())
    duplicates = 0
    for trial in bank["trials"]:
        for side in ("p1", "p2"):
            for branches in trial["branch_candidates"][side].values():
                if len(branches) < 2 or set(branches[0]) == set(branches[1]):
                    duplicates += 1
    return duplicates


def run_requested_experiment(trials: int, seed: int, output_dir: Path, command: str) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    layout_dir = output_dir / "layout_banks"
    for board_size in BOARD_SIZES:
        save_layout_bank(board_size, layout_dir, trials=trials, seed=seed)
    duplicate_branch_pairs_after = {
        f"{board_size}x{board_size}": _duplicate_branch_pair_count(layout_dir / f"layout_bank_{board_size}x{board_size}.json")
        for board_size in BOARD_SIZES
    }
    visual_files = generate_visual_set(layout_dir, output_dir / "layout_visuals", trial_id="0001")

    rows = run_matrix(trials=trials, seed=seed, include_sensitivity=True)
    main_rows, sensitivity_rows = _split_rows(rows)

    files = {
        "trial_logs_main": output_dir / "trial_logs_main_p050.csv",
        "trial_logs_sensitivity": output_dir / "trial_logs_sensitivity_p025_p075.csv",
        "summary_main": output_dir / "summary_main_p050.csv",
        "summary_sensitivity": output_dir / "summary_sensitivity.csv",
        "fairness_summary": output_dir / "fairness_summary.csv",
        "l3_decomposition_summary": output_dir / "l3_decomposition_summary.csv",
        "belief_policy_validation": output_dir / "belief_policy_validation.json",
        "manifest": output_dir / "experiment_run_manifest.json",
    }
    write_csv(main_rows, files["trial_logs_main"])
    write_csv(sensitivity_rows, files["trial_logs_sensitivity"])
    write_csv(summarize(main_rows), files["summary_main"])
    write_csv(summarize(rows), files["summary_sensitivity"])
    write_csv(fairness_summary(rows), files["fairness_summary"])
    write_csv(l3_decomposition_summary(rows), files["l3_decomposition_summary"])
    validation = validate_belief_policy()
    _write_json(validation, files["belief_policy_validation"])

    executor = QiskitLocalExecutor()
    verification = _verify_counts(rows, trials)
    manifest = {
        "command_used": command,
        "git_commit": _git_commit(),
        "timestamp": datetime.now(UTC).isoformat(),
        "board_sizes": BOARD_SIZES,
        "policies": POLICIES,
        "levels": LEVELS,
        "start_orders": START_ORDERS,
        "main_measurement_probability": MAIN_PROBABILITY,
        "sensitivity_measurement_probabilities": SENSITIVITY_PROBABILITIES,
        "seeds": {"layout_seed": seed, "game_seed": seed},
        "qiskit_available": executor.enabled,
        "executor_used": "qiskit_statevector" if executor.enabled else "classical_fallback",
        "number_of_configurations": verification["completed_configurations"],
        "number_of_completed_games": verification["completed_games"],
        "number_of_failed_games": sum(1 for row in rows if json.loads(row["errors_warnings"])),
        "all_trials_two_player": verification["all_two_player"],
        "runs_per_configuration": trials,
        "confirmation_40_runs_per_configuration_completed": verification["all_configurations_have_40_runs"],
        "paired_layout_packet_reused_across_levels": True,
        "duplicate_branch_pairs_after_fix": duplicate_branch_pairs_after,
        "l0_probability_values": verification["l0_probability_values"],
        "verification": verification,
        "output_files": {name: str(path) for name, path in files.items()},
        "visualized_trial_ids": ["0001"],
        "layout_visualization_files": [str(path) for path in visual_files],
    }
    _write_json(manifest, files["manifest"])
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=40)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=Path, default=Path("backend/experiment_outputs/manuscript_revision"))
    parser.add_argument("--output", type=Path, default=None, help="Legacy single CSV output path.")
    args = parser.parse_args()
    if args.output:
        rows = run_matrix(trials=args.trials, seed=args.seed, include_sensitivity=True)
        write_csv(rows, args.output)
        print(args.output)
        return

    manifest = run_requested_experiment(args.trials, args.seed, args.output_dir, _command_used(args))
    print(args.output_dir)
    print(json.dumps(manifest["verification"], indent=2))


def _probabilities_from_env(default: tuple[float, ...]) -> tuple[float, ...]:
    values = []
    for name in ("QB_R1_PROBABILITY", "QB_R2_PROBABILITY", "QB_R3_PROBABILITY"):
        raw_value = os.getenv(name)
        if raw_value is None:
            continue
        try:
            values.append(max(0.0, min(float(raw_value), 1.0)))
        except ValueError:
            continue

    return tuple(sorted(set(values))) if values else default


if __name__ == "__main__":
    main()
