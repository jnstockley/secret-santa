import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.fixture
def run_draw(tmp_path, write_participants):
    project_dir = Path(__file__).resolve().parents[1]

    def run(participants, households, *, absolute_csv_path=False):
        csv_path = write_participants(participants)

        return subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import runpy, sys; from unittest.mock import patch\n"
                    "with patch('socket.create_connection', "
                    "side_effect=AssertionError('Network connections are disabled in tests')):\n"
                    "    runpy.run_path(sys.argv[1], run_name='__main__')"
                ),
                str(project_dir / "src" / "main.py"),
            ],
            cwd=tmp_path,
            env={
                **os.environ,
                "PYTHONPATH": os.pathsep.join(
                    map(str, [project_dir, project_dir / "src"])
                ),
                "INTERACTIVE_MODE": "false",
                "DRY_RUN": "true",
                "PYTHON_DOTENV_DISABLED": "1",
                "FILE_PATH": str(csv_path) if absolute_csv_path else csv_path.name,
                "LOG_DIR": str(tmp_path),
                "LOG_LEVEL": "ERROR",
                "HOUSEHOLDS": households,
            },
            capture_output=True,
            check=False,
            text=True,
            timeout=5,
        )

    return run


def test_draw_excludes_household_members_but_allows_shared_surnames(run_draw, tmp_path):
    result = run_draw(
        [
            ("Alice", "Lee", "alice@example.com"),
            ("Bob", "Ray", "bob@example.com"),
            ("Carol", "Lee", "carol@example.com"),
            ("Dan", "Ray", "dan@example.com"),
        ],
        '[[" ALICE@EXAMPLE.COM ", "bob@example.com"], '
        '["carol@example.com", "dan@example.com"]]',
    )

    assert result.returncode == 0, result.stderr
    matches = json.loads((tmp_path / "secret-santa.json").read_text())
    assert len(matches) == 4
    giftee_by_gifter = {
        match["Gifter"]["Name"]: match["Giftee"]["Name"] for match in matches
    }
    assert {giftee_by_gifter[name] for name in ("Alice Lee", "Bob Ray")} == {
        "Carol Lee",
        "Dan Ray",
    }
    assert {giftee_by_gifter[name] for name in ("Carol Lee", "Dan Ray")} == {
        "Alice Lee",
        "Bob Ray",
    }


@pytest.mark.parametrize("absolute_csv_path", [False, True])
def test_people_with_same_surname_can_match_without_households(
    run_draw, tmp_path, absolute_csv_path
):
    result = run_draw(
        [("Alice", "Lee", "alice@example.com"), ("Bob", "Lee", "bob@example.com")],
        "",
        absolute_csv_path=absolute_csv_path,
    )

    assert result.returncode == 0, result.stderr
    matches = json.loads((tmp_path / "secret-santa.json").read_text())
    assert {match["Gifter"]["Name"]: match["Giftee"]["Name"] for match in matches} == {
        "Alice Lee": "Bob Lee",
        "Bob Lee": "Alice Lee",
    }


@pytest.mark.parametrize(
    ("households", "error"),
    [
        ('[[" ALICE@EXAMPLE.COM ", "bob@example.com"]]', "No valid Secret Santa draw"),
        ('[["alice@example.com"]', "HOUSEHOLDS must be a JSON list"),
        ('["alice@example.com"]', "HOUSEHOLDS must be a JSON list"),
        ('[["alice@example.com"], ["ALICE@example.com"]]', "more than one household"),
    ],
)
def test_draw_fails_before_writing_assignments(run_draw, tmp_path, households, error):
    result = run_draw(
        [
            ("Alice", "Lee", "alice@example.com"),
            ("Bob", "Ray", "bob@example.com"),
            ("Carol", "West", "carol@example.com"),
        ],
        households,
    )

    assert result.returncode != 0
    assert error in result.stderr
    assert not (tmp_path / "secret-santa.json").exists()
