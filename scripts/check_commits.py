"""Fail if any commit subject in the given range is not a conventional commit."""

from __future__ import annotations

import re
import subprocess
import sys

PATTERN = re.compile(
    r"^(build|chore|ci|docs|feat|fix|perf|refactor|revert|style|test)(\([\w./-]+\))?!?: \S"
)


def main(revision_range: str) -> int:
    subjects = subprocess.run(
        ["git", "log", "--no-merges", "--format=%s", revision_range],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    bad = [s for s in subjects if not PATTERN.match(s)]
    for subject in bad:
        print(f"not a conventional commit: {subject}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
