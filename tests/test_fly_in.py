#  run the file with 'uv run python -m pytest -s -q' from the root

from source import colors as C
import fly_in

import pytest


def test_simple_fork_completes_in_four_turns(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with capsys.disabled():
        print(
            f"{C.ANSI_COLORS["yellow"]}==== Test simple fork turn validation "
            f"===={C.RESET}\n"
        )
    fly_in.fly_in("maps/easy/02_simple_fork.txt", threshold=None)
    print_result = capsys.readouterr().out
    lines = print_result.splitlines()
    assert len(lines) == 4

    goal_moves = sorted(
        move for move in print_result.split() if move.endswith("-goal")
    )
    assert goal_moves == ["D1-goal", "D2-goal", "D3-goal", "D4-goal"]
