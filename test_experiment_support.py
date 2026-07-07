import json
import unittest

from app.experiments.layout_bank import generate_layout_bank
from app.experiments.policies import BeliefState, select_target
from app.experiments.runner import (
    _fleet_state,
    _link_state,
    _resolve_correlated_links,
    _verify_counts,
    l3_decomposition_summary,
    run_matrix,
    run_two_player_game,
)


def _branch_trial():
    return {
        "trial_id": "branch-test",
        "board_size": 5,
        "p1_layout": [
            {"ship_id": "s1", "length": 2, "cells": ["B1", "B2"]},
            {"ship_id": "s2", "length": 3, "cells": ["B3", "B4", "B5"]},
            {"ship_id": "s3", "length": 4, "cells": ["C1", "C2", "C3", "C4"]},
        ],
        "p2_layout": [
            {"ship_id": "s1", "length": 2, "cells": ["A1", "A2"]},
            {"ship_id": "s2", "length": 3, "cells": ["D1", "D2", "D3"]},
            {"ship_id": "s3", "length": 4, "cells": ["E1", "E2", "E3", "E4"]},
        ],
        "branch_candidates": {
            "p1": {
                "s1": [["B1", "B2"], ["D1", "D2"]],
                "s2": [["B3", "B4", "B5"], ["C3", "D3", "E3"]],
                "s3": [["C1", "C2", "C3", "C4"], ["A2", "B2", "C2", "D2"]],
            },
            "p2": {
                "s1": [["A1", "A2"], ["C1", "C2"]],
                "s2": [["D1", "D2", "D3"], ["A3", "B3", "C3"]],
                "s3": [["E1", "E2", "E3", "E4"], ["A5", "B5", "C5", "D5"]],
            },
        },
        "link_candidates": [
            {
                "p1_ship_id": "s1",
                "p1_segment_index": 0,
                "p1_coord": "B1",
                "p2_ship_id": "s1",
                "p2_segment_index": 0,
                "p2_coord": "A1",
            }
        ],
    }


class FakeCorrelatedExecutor:
    def sample_correlated_bits(self, event_type="correlated_link", probability=0.5, metadata=None):
        return {
            "bits": [1, 1],
            "event_type": event_type,
            "probability": probability,
            "circuit_type": "test_bell_pair",
            "backend": "test",
            "measurement_output": "11",
            "source": "test",
            "metadata": metadata or {},
        }


class ExperimentSupportTests(unittest.TestCase):
    def test_layout_bank_reuses_trial_ids_across_levels(self):
        bank = generate_layout_bank(5, trials=3, seed=7)
        self.assertEqual(len(bank["trials"]), 3)
        self.assertIn("p1_layout", bank["trials"][0])
        self.assertIn("p2_layout", bank["trials"][0])
        self.assertIn("branch_candidates", bank["trials"][0])
        self.assertIn("link_candidates", bank["trials"][0])

    def test_layout_bank_alternate_branches_do_not_overlap_within_side(self):
        bank = generate_layout_bank(5, trials=2, seed=17)
        for trial in bank["trials"]:
            for side in ("p1", "p2"):
                alternate_cells = []
                for branches in trial["branch_candidates"][side].values():
                    self.assertNotEqual(set(branches[0]), set(branches[1]))
                    alternate_cells.extend(branches[1])
                self.assertEqual(len(alternate_cells), len(set(alternate_cells)))

    def test_forty_5x5_trial_packets_have_no_duplicate_branch_pairs(self):
        bank = generate_layout_bank(5, trials=40, seed=42)
        duplicates = []
        for trial in bank["trials"]:
            for side in ("p1", "p2"):
                for ship_id, branches in trial["branch_candidates"][side].items():
                    if set(branches[0]) == set(branches[1]):
                        duplicates.append((trial["trial_id"], side, ship_id))
        self.assertEqual(duplicates, [])

    def test_requested_matrix_runs_both_start_orders_and_expected_config_counts(self):
        rows = run_matrix(board_sizes=(5,), levels=("L0", "L1"), policies=("random",), trials=1, seed=5)
        self.assertEqual({row["start_order"] for row in rows}, {"P1", "P2"})
        self.assertEqual(len(rows), 8)
        verification = _verify_counts(rows, trials=1)
        self.assertEqual(verification["bad_configuration_counts"], {})
        self.assertEqual(verification["l0_probability_values"], ["baseline"])

    def test_all_levels_run_as_two_player_games(self):
        trial = generate_layout_bank(5, trials=1, seed=9)["trials"][0]
        for level in ("L0", "L1", "L2", "L3"):
            result = run_two_player_game(trial, level, "checkerboard", 0.5, "P1", seed=3)
            self.assertEqual(result["level"], level)
            self.assertIn(result["terminal_winner"], {"P1", "P2", "draw"})
            self.assertGreaterEqual(result["p1_moves"], 1)
            self.assertGreaterEqual(result["p2_moves"], 0)

    def test_l3_decomposition_exposes_sunk_ship_events(self):
        rows = [
            {
                "board_size": 5,
                "policy": "random",
                "level": "L3",
                "measurement_probability": "0.50",
                "p1_shots": 3,
                "p2_shots": 2,
                "direct_target_hits": 2,
                "direct_target_destructions": 2,
                "correlated_damage_events": 1,
                "sunk_ship_events": 2,
                "terminal_caused_or_accelerated_by_correlated_damage": "True",
            },
            {
                "board_size": 5,
                "policy": "random",
                "level": "L3",
                "measurement_probability": "0.50",
                "p1_shots": 4,
                "p2_shots": 1,
                "direct_target_hits": 1,
                "direct_target_destructions": 1,
                "correlated_damage_events": 0,
                "sunk_ship_events": 1,
                "terminal_caused_or_accelerated_by_correlated_damage": "False",
            },
        ]

        summary = l3_decomposition_summary(rows)

        self.assertEqual(summary[0]["sunk_ship_events"], 3)

    def test_l2_first_relevant_shot_resolves_stored_branch_candidate(self):
        result = run_two_player_game(
            _branch_trial(),
            "L2",
            "checkerboard",
            1.0,
            "P1",
            seed=1,
            max_rounds=1,
        )
        branch_log = json.loads(result["branch_selection_log"])

        first_p1_resolution = next(
            entry
            for entry in branch_log
            if entry["attacker"] == "P1" and entry["defender"] == "P2" and entry["ship_id"] == "s1"
        )
        self.assertEqual(first_p1_resolution["target"], "A1")
        self.assertEqual(first_p1_resolution["selected_branch_index"], 1)
        self.assertEqual(first_p1_resolution["active_branch_cells"], ["C1", "C2"])
        self.assertFalse(first_p1_resolution["target_in_selected_branch"])

    def test_l3_correlated_damage_can_collapse_unresolved_partner_branch(self):
        trial = _branch_trial()
        fleets = {
            "P1": _fleet_state(trial, "P1", "L3"),
            "P2": _fleet_state(trial, "P2", "L3"),
        }
        quantum_event_log = []
        branch_selection_log = []
        link_resolution_log = []
        backend_sources = []

        resolved_links, correlated_damage = _resolve_correlated_links(
            links=_link_state(trial, "L3"),
            fleets=fleets,
            damaged_side="P2",
            damaged_ship_id="s1",
            damaged_segment_index=0,
            actor="P1",
            executor=FakeCorrelatedExecutor(),
            probability=1.0,
            quantum_event_log=quantum_event_log,
            branch_selection_log=branch_selection_log,
            link_resolution_log=link_resolution_log,
            backend_sources=backend_sources,
        )

        self.assertEqual(resolved_links, 1)
        self.assertEqual(correlated_damage, 1)
        self.assertEqual(fleets["P1"]["s1"]["active_branch_index"], 1)
        self.assertEqual(fleets["P1"]["s1"]["damage"], {0})
        self.assertEqual(branch_selection_log[0]["resolved_by"], "correlated_link")
        self.assertEqual(branch_selection_log[0]["active_branch_cells"], ["D1", "D2"])
        self.assertEqual(link_resolution_log[0]["partner_coordinate"], "D1")

    def test_greedy_policy_selects_high_probability_cell(self):
        target = select_target(
            "greedy",
            board_size=5,
            shots=[],
            hits={"A1"},
            misses={"E5"},
        )
        self.assertNotEqual(target, "E5")

    def test_belief_state_probabilities_normalize_after_updates(self):
        state = BeliefState.from_ship_length(5, 2)
        self.assertAlmostEqual(sum(state.states.values()), 1.0)
        state.update_miss("A1")
        self.assertAlmostEqual(sum(state.states.values()), 1.0)
        self.assertTrue(all("A1" not in placement for placement in state.states))
        before = state.cell_probabilities().get("B1", 0.0)
        state.update_hit("B1")
        after = state.cell_probabilities().get("B1", 0.0)
        self.assertAlmostEqual(sum(state.states.values()), 1.0)
        self.assertGreaterEqual(after, before)

    def test_belief_state_l1_l2_l3_updates_are_defined(self):
        state = BeliefState.from_ship_length(5, 2)
        state.update_vulnerability(vulnerable=True)
        self.assertAlmostEqual(sum(state.states.values()), 1.0)
        branch = next(iter(state.states))
        state.update_branch(list(branch))
        self.assertEqual(len(state.states), 1)
        state.update_correlated_damage(branch[0])
        self.assertAlmostEqual(sum(state.states.values()), 1.0)

    def test_belief_tie_breaking_is_deterministic(self):
        first = select_target("belief", 5, shots=[], hits=set(), misses=set())
        second = select_target("belief", 5, shots=[], hits=set(), misses=set())
        self.assertEqual(first, second)


if __name__ == "__main__":
    unittest.main()
