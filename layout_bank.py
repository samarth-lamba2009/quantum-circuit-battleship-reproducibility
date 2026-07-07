from __future__ import annotations

import argparse
import json
import random
from pathlib import Path


SHIP_LENGTHS = (2, 3, 4)


def all_ship_placements(board_size: int, length: int) -> list[list[str]]:
    placements: list[list[str]] = []
    for row in range(board_size):
        for col in range(board_size):
            if col + length <= board_size:
                placements.append([f"{chr(65 + row)}{col + offset + 1}" for offset in range(length)])
            if row + length <= board_size:
                placements.append([f"{chr(65 + row + offset)}{col + 1}" for offset in range(length)])
    return placements


def generate_layout(board_size: int, rng: random.Random) -> list[dict]:
    occupied: set[str] = set()
    ships: list[dict] = []
    for index, length in enumerate(SHIP_LENGTHS, start=1):
        placements = all_ship_placements(board_size, length)
        rng.shuffle(placements)
        chosen = next(cells for cells in placements if not (set(cells) & occupied))
        occupied.update(chosen)
        ships.append({"ship_id": f"s{index}", "length": length, "cells": chosen})
    return ships


def branch_candidates(board_size: int, layout: list[dict], rng: random.Random) -> dict[str, list[list[str]]]:
    base_occupied = {cell for ship in layout for cell in ship["cells"]}
    candidate_lists: list[tuple[dict, list[list[str]]]] = []
    for ship in sorted(layout, key=lambda item: item["length"], reverse=True):
        placements = all_ship_placements(board_size, ship["length"])
        rng.shuffle(placements)
        candidates = [
            cells
            for cells in placements
            if set(cells) != set(ship["cells"]) and not (set(cells) & base_occupied)
        ]
        if not candidates:
            raise ValueError(f"No distinct alternate branch available for {ship['ship_id']}")
        candidate_lists.append((ship, candidates))

    selected: dict[str, list[str]] = {}

    def search(index: int, occupied: set[str]) -> bool:
        if index >= len(candidate_lists):
            return True

        ship, candidates = candidate_lists[index]
        for cells in candidates:
            cell_set = set(cells)
            if cell_set & occupied:
                continue
            selected[ship["ship_id"]] = cells
            if search(index + 1, occupied | cell_set):
                return True
            selected.pop(ship["ship_id"], None)
        return False

    if not search(0, set()):
        raise ValueError("No complete non-overlapping alternate branch fleet available")

    return {
        ship["ship_id"]: [ship["cells"], selected[ship["ship_id"]]]
        for ship in layout
    }


def generate_branchable_layout_packet(board_size: int, rng: random.Random) -> tuple[list[dict], dict[str, list[list[str]]]]:
    for _ in range(500):
        layout = generate_layout(board_size, rng)
        try:
            return layout, branch_candidates(board_size, layout, rng)
        except ValueError:
            continue
    raise RuntimeError(
        f"Could not generate a branchable {board_size}x{board_size} layout packet after 500 attempts"
    )


def link_candidates(p1_layout: list[dict], p2_layout: list[dict]) -> list[dict]:
    links: list[dict] = []
    for p1_ship, p2_ship in zip(p1_layout, p2_layout):
        links.append(
            {
                "p1_ship_id": p1_ship["ship_id"],
                "p1_segment_index": 0,
                "p1_coord": p1_ship["cells"][0],
                "p2_ship_id": p2_ship["ship_id"],
                "p2_segment_index": 0,
                "p2_coord": p2_ship["cells"][0],
            }
        )
    return links


def generate_layout_bank(board_size: int, trials: int = 100, seed: int = 42) -> dict:
    rng = random.Random(seed + board_size)
    rows = []
    for trial_index in range(1, trials + 1):
        p1_layout, p1_branches = generate_branchable_layout_packet(board_size, rng)
        p2_layout, p2_branches = generate_branchable_layout_packet(board_size, rng)
        rows.append(
            {
                "trial_id": f"{trial_index:04d}",
                "board_size": board_size,
                "layout_seed": seed + board_size,
                "trial_seed": f"{seed + board_size}:{trial_index:04d}",
                "p1_layout": p1_layout,
                "p2_layout": p2_layout,
                "branch_candidates": {
                    "p1": p1_branches,
                    "p2": p2_branches,
                },
                "link_candidates": link_candidates(p1_layout, p2_layout),
            }
        )
    return {"board_size": board_size, "trials": rows}


def save_layout_bank(board_size: int, output_dir: Path, trials: int = 100, seed: int = 42) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / f"layout_bank_{board_size}x{board_size}.json"
    path.write_text(json.dumps(generate_layout_bank(board_size, trials, seed), indent=2))
    return path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--trials", type=int, default=100)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output-dir", type=Path, default=Path("backend/experiment_outputs/layout_banks"))
    args = parser.parse_args()
    for board_size in (5, 10):
        print(save_layout_bank(board_size, args.output_dir, args.trials, args.seed))


if __name__ == "__main__":
    main()
