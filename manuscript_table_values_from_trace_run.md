# Manuscript Table Values From Trace Run

All values below come from `data/final_traceable_manuscript_run_20260703_191713`.

## Table 1
| board | policy | L0_mean_ci | L1_mean_ci | L1_delta_vs_L0 | L1_d | L1_p_value | L2_mean_ci | L2_delta_vs_L0 | L2_d | L2_p_value | L3_mean_ci | L3_delta_vs_L0 | L3_d | L3_p_value |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5x5 | Random | 22.43 +/- 0.41 | 31.62 +/- 0.83 | 9.20 | 2.06 | <0.001 | 31.14 +/- 0.67 | 8.71 | 2.36 | <0.001 | 28.88 +/- 0.60 | 6.45 | 1.98 | <0.001 |
| 5x5 | Checkerboard + follow-up | 17.65 +/- 0.62 | 25.29 +/- 0.94 | 7.64 | 2.27 | <0.001 | 25.38 +/- 0.97 | 7.72 | 1.53 | <0.001 | 22.43 +/- 0.72 | 4.78 | 1.19 | <0.001 |
| 5x5 | Belief-state | 16.55 +/- 0.36 | 23.94 +/- 0.80 | 7.39 | 2.19 | <0.001 | 23.50 +/- 0.83 | 6.95 | 1.70 | <0.001 | 20.79 +/- 0.67 | 4.24 | 1.15 | <0.001 |
| 5x5 | Greedy max-probability | 16.55 +/- 0.36 | 24.05 +/- 0.77 | 7.50 | 2.13 | <0.001 | 23.65 +/- 0.72 | 7.10 | 1.88 | <0.001 | 21.80 +/- 0.81 | 5.25 | 1.31 | <0.001 |
| 10x10 | Random | 88.10 +/- 1.88 | 104.06 +/- 1.20 | 15.96 | 1.54 | <0.001 | 104.30 +/- 1.29 | 16.20 | 1.55 | <0.001 | 100.55 +/- 1.68 | 12.45 | 1.02 | <0.001 |
| 10x10 | Checkerboard + follow-up | 41.48 +/- 2.13 | 50.25 +/- 2.24 | 8.78 | 2.29 | <0.001 | 54.52 +/- 1.72 | 13.05 | 1.01 | <0.001 | 51.58 +/- 2.35 | 10.10 | 0.82 | <0.001 |
| 10x10 | Belief-state | 40.80 +/- 1.75 | 49.49 +/- 1.85 | 8.69 | 2.10 | <0.001 | 47.77 +/- 2.07 | 6.97 | 0.58 | <0.001 | 46.46 +/- 2.12 | 5.66 | 0.44 | <0.001 |
| 10x10 | Greedy max-probability | 40.80 +/- 1.75 | 49.09 +/- 1.88 | 8.29 | 2.16 | <0.001 | 51.00 +/- 2.00 | 10.20 | 0.97 | <0.001 | 43.77 +/- 1.93 | 2.98 | 0.25 | 0.030 |

## Table 2
| board | policy | level | measurement_probability | n | p1_wins | p2_wins | draws | starting_player_win_rate | win_rate_disparity | draw_rate | mirrored_start_parity |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5x5 | Random | L0 | baseline | 80 | 42 | 38 | 0 | 0.600 | 0.050 | 0.000 | 0.950 |
| 5x5 | Random | L1 | 0.50 | 80 | 32 | 48 | 0 | 0.600 | 0.200 | 0.000 | 0.800 |
| 5x5 | Random | L2 | 0.50 | 80 | 46 | 34 | 0 | 0.500 | 0.150 | 0.000 | 0.850 |
| 5x5 | Random | L3 | 0.50 | 80 | 46 | 30 | 4 | 0.512 | 0.200 | 0.050 | 0.825 |
| 5x5 | Checkerboard + follow-up | L0 | baseline | 80 | 45 | 35 | 0 | 0.562 | 0.125 | 0.000 | 0.875 |
| 5x5 | Checkerboard + follow-up | L1 | 0.50 | 80 | 43 | 37 | 0 | 0.512 | 0.075 | 0.000 | 0.925 |
| 5x5 | Checkerboard + follow-up | L2 | 0.50 | 80 | 36 | 44 | 0 | 0.525 | 0.100 | 0.000 | 0.900 |
| 5x5 | Checkerboard + follow-up | L3 | 0.50 | 80 | 42 | 38 | 0 | 0.550 | 0.050 | 0.000 | 0.950 |
| 5x5 | Belief-state | L0 | baseline | 80 | 42 | 38 | 0 | 0.575 | 0.050 | 0.000 | 0.950 |
| 5x5 | Belief-state | L1 | 0.50 | 80 | 43 | 37 | 0 | 0.537 | 0.075 | 0.000 | 0.925 |
| 5x5 | Belief-state | L2 | 0.50 | 80 | 42 | 38 | 0 | 0.600 | 0.050 | 0.000 | 0.950 |
| 5x5 | Belief-state | L3 | 0.50 | 80 | 37 | 37 | 6 | 0.500 | 0.000 | 0.075 | 0.950 |
| 5x5 | Greedy max-probability | L0 | baseline | 80 | 42 | 38 | 0 | 0.575 | 0.050 | 0.000 | 0.950 |
| 5x5 | Greedy max-probability | L1 | 0.50 | 80 | 40 | 40 | 0 | 0.600 | 0.000 | 0.000 | 1.000 |
| 5x5 | Greedy max-probability | L2 | 0.50 | 80 | 41 | 39 | 0 | 0.438 | 0.025 | 0.000 | 0.975 |
| 5x5 | Greedy max-probability | L3 | 0.50 | 80 | 40 | 34 | 6 | 0.575 | 0.075 | 0.075 | 0.950 |
| 10x10 | Random | L0 | baseline | 80 | 44 | 36 | 0 | 0.475 | 0.100 | 0.000 | 0.900 |
| 10x10 | Random | L1 | 0.50 | 80 | 43 | 37 | 0 | 0.562 | 0.075 | 0.000 | 0.925 |
| 10x10 | Random | L2 | 0.50 | 80 | 43 | 37 | 0 | 0.463 | 0.075 | 0.000 | 0.925 |
| 10x10 | Random | L3 | 0.50 | 80 | 38 | 40 | 2 | 0.512 | 0.025 | 0.025 | 0.975 |
| 10x10 | Checkerboard + follow-up | L0 | baseline | 80 | 52 | 28 | 0 | 0.500 | 0.300 | 0.000 | 0.700 |
| 10x10 | Checkerboard + follow-up | L1 | 0.50 | 80 | 49 | 31 | 0 | 0.487 | 0.225 | 0.000 | 0.775 |
| 10x10 | Checkerboard + follow-up | L2 | 0.50 | 80 | 47 | 33 | 0 | 0.588 | 0.175 | 0.000 | 0.825 |
| 10x10 | Checkerboard + follow-up | L3 | 0.50 | 80 | 42 | 38 | 0 | 0.475 | 0.050 | 0.000 | 0.950 |
| 10x10 | Belief-state | L0 | baseline | 80 | 53 | 27 | 0 | 0.512 | 0.325 | 0.000 | 0.675 |
| 10x10 | Belief-state | L1 | 0.50 | 80 | 49 | 31 | 0 | 0.512 | 0.225 | 0.000 | 0.775 |
| 10x10 | Belief-state | L2 | 0.50 | 80 | 45 | 35 | 0 | 0.512 | 0.125 | 0.000 | 0.875 |
| 10x10 | Belief-state | L3 | 0.50 | 80 | 43 | 33 | 4 | 0.463 | 0.125 | 0.050 | 0.875 |
| 10x10 | Greedy max-probability | L0 | baseline | 80 | 53 | 27 | 0 | 0.512 | 0.325 | 0.000 | 0.675 |
| 10x10 | Greedy max-probability | L1 | 0.50 | 80 | 57 | 23 | 0 | 0.537 | 0.425 | 0.000 | 0.575 |
| 10x10 | Greedy max-probability | L2 | 0.50 | 80 | 58 | 22 | 0 | 0.500 | 0.450 | 0.000 | 0.550 |
| 10x10 | Greedy max-probability | L3 | 0.50 | 80 | 40 | 38 | 2 | 0.512 | 0.025 | 0.025 | 0.975 |

## Table 3
| board | policy | level | L0_baseline_mean_terminal_turns | p_0.25_mean_terminal_turns | p_0.50_mean_terminal_turns | p_0.75_mean_terminal_turns |
| --- | --- | --- | --- | --- | --- | --- |
| 5x5 | Random | L1 | 22.43 | 46.89 | 31.62 | 25.48 |
| 5x5 | Random | L2 | 22.43 | 45.73 | 31.14 | 25.81 |
| 5x5 | Random | L3 | 22.43 | 40.24 | 28.88 | 23.11 |
| 5x5 | Checkerboard + follow-up | L1 | 17.65 | 40.77 | 25.29 | 20.31 |
| 5x5 | Checkerboard + follow-up | L2 | 17.65 | 39.83 | 25.38 | 20.64 |
| 5x5 | Checkerboard + follow-up | L3 | 17.65 | 37.15 | 22.43 | 18.88 |
| 5x5 | Belief-state | L1 | 16.55 | 38.21 | 23.94 | 19.14 |
| 5x5 | Belief-state | L2 | 16.55 | 39.62 | 23.50 | 18.77 |
| 5x5 | Belief-state | L3 | 16.55 | 33.59 | 20.79 | 16.44 |
| 5x5 | Greedy max-probability | L1 | 16.55 | 38.99 | 24.05 | 18.88 |
| 5x5 | Greedy max-probability | L2 | 16.55 | 39.33 | 23.65 | 18.59 |
| 5x5 | Greedy max-probability | L3 | 16.55 | 33.59 | 21.80 | 16.98 |
| 10x10 | Random | L1 | 88.10 | 121.36 | 104.06 | 95.00 |
| 10x10 | Random | L2 | 88.10 | 121.28 | 104.30 | 93.85 |
| 10x10 | Random | L3 | 88.10 | 115.06 | 100.55 | 88.12 |
| 10x10 | Checkerboard + follow-up | L1 | 41.48 | 66.11 | 50.25 | 44.21 |
| 10x10 | Checkerboard + follow-up | L2 | 41.48 | 68.14 | 54.52 | 47.23 |
| 10x10 | Checkerboard + follow-up | L3 | 41.48 | 63.81 | 51.58 | 46.29 |
| 10x10 | Belief-state | L1 | 40.80 | 66.08 | 49.49 | 43.74 |
| 10x10 | Belief-state | L2 | 40.80 | 65.45 | 47.77 | 42.12 |
| 10x10 | Belief-state | L3 | 40.80 | 60.94 | 46.46 | 40.88 |
| 10x10 | Greedy max-probability | L1 | 40.80 | 64.16 | 49.09 | 43.64 |
| 10x10 | Greedy max-probability | L2 | 40.80 | 66.88 | 51.00 | 43.54 |
| 10x10 | Greedy max-probability | L3 | 40.80 | 58.88 | 43.77 | 40.59 |

## Table 4
| board | policy | n | direct_target_hits | direct_hit_rate | correlated_damage_events | correlated_damage_rate | sunk_ship_events | terminal_correlated_count | L3_delta_vs_L0_turns |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 5x5 | Random | 80 | 1053 | 23.0% | 240 | 5.2% | 361 | 58 | 6.45 |
| 5x5 | Checkerboard + follow-up | 80 | 1067 | 30.1% | 240 | 6.8% | 381 | 31 | 4.78 |
| 5x5 | Belief-state | 80 | 1101 | 33.5% | 240 | 7.3% | 393 | 68 | 4.24 |
| 5x5 | Greedy max-probability | 80 | 1090 | 31.7% | 240 | 7.0% | 386 | 64 | 5.25 |
| 10x10 | Random | 80 | 1076 | 6.7% | 240 | 1.5% | 369 | 58 | 12.45 |
| 10x10 | Checkerboard + follow-up | 80 | 1047 | 12.7% | 240 | 2.9% | 382 | 36 | 10.10 |
| 10x10 | Belief-state | 80 | 1080 | 14.6% | 240 | 3.2% | 388 | 69 | 5.66 |
| 10x10 | Greedy max-probability | 80 | 1067 | 15.3% | 240 | 3.4% | 379 | 61 | 2.98 |