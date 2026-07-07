from __future__ import annotations

import argparse
import json
from pathlib import Path


COLORS = {
    "s1": "#2F6F8F",
    "s2": "#C77C2F",
    "s3": "#4F8F5B",
}
BRANCH_A = "#2F6F8F"
BRANCH_B = "#B8403A"
LINK_COLOR = "#1F1F1F"


def _load_trial(layout_bank_path: Path, trial_id: str) -> dict:
    bank = json.loads(layout_bank_path.read_text())
    return next(trial for trial in bank["trials"] if trial["trial_id"] == trial_id)


def _coord_to_xy(coord: str) -> tuple[int, int]:
    return int(coord[1:]) - 1, ord(coord[0]) - 65


def _draw_grid(ax, board_size: int, title: str) -> None:
    ax.set_title(title, fontsize=9, pad=6, weight="bold")
    ax.set_xlim(0, board_size)
    ax.set_ylim(board_size, 0)
    ax.set_xticks(range(board_size + 1))
    ax.set_yticks(range(board_size + 1))
    ax.grid(True, color="#d8dde3", linewidth=0.7)
    ax.set_aspect("equal")
    ax.set_xticklabels([])
    ax.set_yticklabels([])
    for row in range(board_size):
        ax.text(-0.22, row + 0.5, chr(65 + row), ha="right", va="center", fontsize=6)
    for col in range(board_size):
        ax.text(col + 0.5, -0.12, str(col + 1), ha="center", va="bottom", fontsize=6)


def _draw_cells(
    ax,
    cells: list[str],
    color: str,
    label: str | None = None,
    alpha: float = 0.55,
    hatch: str | None = None,
    text: bool = False,
) -> None:
    import matplotlib.patches as patches

    for index, coord in enumerate(cells):
        x, y = _coord_to_xy(coord)
        rect = patches.Rectangle(
            (x + 0.05, y + 0.05),
            0.9,
            0.9,
            facecolor=color,
            edgecolor=color,
            linewidth=1.5,
            alpha=alpha,
            hatch=hatch,
        )
        ax.add_patch(rect)
        if text and label and index == 0:
            ax.text(x + 0.5, y + 0.5, label, ha="center", va="center", fontsize=7, color="white", weight="bold")


def _draw_base_layout(ax, layout: list[dict]) -> None:
    for ship in layout:
        _draw_cells(ax, ship["cells"], COLORS.get(ship["ship_id"], "#666666"), ship["ship_id"].upper())


def _draw_branches(ax, branches: dict[str, list[list[str]]]) -> None:
    for ship_id, candidate_branches in branches.items():
        if not candidate_branches:
            continue
        _draw_cells(ax, candidate_branches[0], BRANCH_A, f"{ship_id.upper()} A", alpha=0.34)
        if len(candidate_branches) > 1:
            _draw_cells(ax, candidate_branches[1], BRANCH_B, f"{ship_id.upper()} B", alpha=0.24, hatch="///")


def _draw_links(ax_left, ax_right, trial: dict) -> None:
    for index, link in enumerate(trial.get("link_candidates", []), start=1):
        x1, y1 = _coord_to_xy(link["p1_coord"])
        x2, y2 = _coord_to_xy(link["p2_coord"])
        ax_left.scatter([x1 + 0.5], [y1 + 0.5], color=LINK_COLOR, s=22, zorder=5)
        ax_right.scatter([x2 + 0.5], [y2 + 0.5], color=LINK_COLOR, s=22, zorder=5)
        ax_left.annotate(
            f"L{index}",
            (x1 + 0.5, y1 + 0.5),
            xytext=(5, -6),
            textcoords="offset points",
            fontsize=5.5,
            color=LINK_COLOR,
        )
        ax_right.annotate(
            f"L{index}",
            (x2 + 0.5, y2 + 0.5),
            xytext=(5, -6),
            textcoords="offset points",
            fontsize=5.5,
            color=LINK_COLOR,
        )


def _add_base_legend(ax) -> None:
    import matplotlib.patches as patches

    handles = [
        patches.Patch(facecolor=COLORS[ship_id], edgecolor=COLORS[ship_id], alpha=0.55, label=f"{ship_id.upper()} length {length}")
        for ship_id, length in (("s1", 2), ("s2", 3), ("s3", 4))
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=3, fontsize=6, frameon=False)


def _add_branch_legend(ax, include_link: bool = False) -> None:
    import matplotlib.patches as patches
    from matplotlib.lines import Line2D

    handles = [
        patches.Patch(facecolor=BRANCH_A, edgecolor=BRANCH_A, alpha=0.34, label="Branch A"),
        patches.Patch(facecolor=BRANCH_B, edgecolor=BRANCH_B, alpha=0.24, hatch="///", label="Branch B"),
    ]
    if include_link:
        handles.append(Line2D([0], [0], marker="o", color="none", markerfacecolor=LINK_COLOR, markersize=4, label="Linked segment"))
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=len(handles), fontsize=6, frameon=False)


def paired_layout_visual(layout_bank_path: Path, output_path: Path, trial_id: str = "0001") -> None:
    import matplotlib.pyplot as plt

    trial = _load_trial(layout_bank_path, trial_id)
    board_size = trial["board_size"]
    fig, axes = plt.subplots(4, 2, figsize=(9.5, 14.0))
    fig.suptitle(
        f"Same paired layout packet reused across L0-L3 | {board_size}x{board_size} | trial_id {trial_id}",
        fontsize=11,
        weight="bold",
    )

    for row, level in enumerate(("L0", "L1", "L2", "L3")):
        for col, side in enumerate(("P1", "P2")):
            ax = axes[row][col]
            _draw_grid(ax, board_size, f"{level} {side}")
            if level in ("L0", "L1"):
                _draw_base_layout(ax, trial[f"{side.lower()}_layout"])
                _add_base_legend(ax)
                if level == "L1":
                    ax.text(
                        board_size / 2,
                        board_size + 0.38,
                        "Same base layout; adds attack-vulnerability measurements",
                        ha="center",
                        fontsize=6,
                    )
            else:
                _draw_branches(ax, trial["branch_candidates"][side.lower()])
                _add_branch_legend(ax, include_link=level == "L3")
        if level == "L3":
            _draw_links(axes[row][0], axes[row][1], trial)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=(0, 0, 1, 0.965), h_pad=2.0, w_pad=1.2)
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def paired_layout_comparison(layout_bank_path: Path, output_path: Path, trial_id: str = "0001") -> None:
    paired_layout_visual(layout_bank_path, output_path, trial_id)


def l2_branch_resolution_example(layout_bank_path: Path, output_path: Path, trial_id: str = "0001") -> None:
    import matplotlib.pyplot as plt

    trial = _load_trial(layout_bank_path, trial_id)
    board_size = trial["board_size"]
    side = "p1"
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.8))
    fig.suptitle(f"L2 branch-resolution example | {board_size}x{board_size} | trial_id {trial_id}", fontsize=11, weight="bold")
    _draw_grid(axes[0], board_size, "Before resolution: both stored branches retained")
    _draw_branches(axes[0], trial["branch_candidates"][side])
    _add_branch_legend(axes[0])
    _draw_grid(axes[1], board_size, "After example resolution: branch A active")
    for ship_id, branches in trial["branch_candidates"][side].items():
        _draw_cells(axes[1], branches[0], COLORS.get(ship_id, BRANCH_A), f"{ship_id.upper()} A", alpha=0.55)
    _add_base_legend(axes[1])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=1.2)
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def l3_link_example(layout_bank_path: Path, output_path: Path, trial_id: str = "0001") -> None:
    import matplotlib.pyplot as plt

    trial = _load_trial(layout_bank_path, trial_id)
    board_size = trial["board_size"]
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.8))
    fig.suptitle(f"L3 stored branch and correlated-link candidates | {board_size}x{board_size} | trial_id {trial_id}", fontsize=11, weight="bold")
    for index, side in enumerate(("P1", "P2")):
        _draw_grid(axes[index], board_size, side)
        _draw_branches(axes[index], trial["branch_candidates"][side.lower()])
        _add_branch_legend(axes[index], include_link=True)
    _draw_links(axes[0], axes[1], trial)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=(0, 0, 1, 0.92), w_pad=1.2)
    fig.savefig(output_path, dpi=180)
    plt.close(fig)


def generate_visual_set(layout_dir: Path, output_dir: Path, trial_id: str = "0001") -> list[Path]:
    outputs: list[Path] = []
    for board_size in (5, 10):
        bank_path = layout_dir / f"layout_bank_{board_size}x{board_size}.json"
        visual = output_dir / f"paired_layout_visual_{board_size}x{board_size}_trial_{trial_id}.png"
        comparison = output_dir / f"paired_layout_comparison_{board_size}x{board_size}.png"
        l2_example = output_dir / f"l2_branch_resolution_example_{board_size}x{board_size}_trial_{trial_id}.png"
        l3_example = output_dir / f"l3_link_example_{board_size}x{board_size}_trial_{trial_id}.png"
        paired_layout_visual(bank_path, visual, trial_id)
        paired_layout_comparison(bank_path, comparison, trial_id)
        l2_branch_resolution_example(bank_path, l2_example, trial_id)
        l3_link_example(bank_path, l3_example, trial_id)
        outputs.extend([visual, comparison, l2_example, l3_example])
    return outputs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--layout-dir", type=Path, default=Path("backend/experiment_outputs/manuscript_revision/layout_banks"))
    parser.add_argument("--output-dir", type=Path, default=Path("backend/experiment_outputs/manuscript_revision/layout_visuals"))
    parser.add_argument("--trial-id", default="0001")
    args = parser.parse_args()
    for path in generate_visual_set(args.layout_dir, args.output_dir, args.trial_id):
        print(path)


if __name__ == "__main__":
    main()
