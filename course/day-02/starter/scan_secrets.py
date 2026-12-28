"""A tiny secret scanner. Exit code 1 means a possible leak was found.

Run from the course folder:  uv run day-02/starter/scan_secrets.py day-02/starter
"""

import re
import sys
from pathlib import Path

SUFFIXES = {".py", ".ipynb", ".md", ".toml"}

# TODO 1: add regex patterns for:
#   - "sk-" followed by 20 or more letters, digits, - or _
#   - AWS access key IDs: "AKIA" followed by 16 capital letters or digits
#   - api_key = "<a literal of 20+ characters>" (single or double quotes, = or :)
PATTERNS: list[re.Pattern] = []


def scan(root: Path) -> list[str]:
    findings = []
    # TODO 2: walk every file under root with a suffix in SUFFIXES (also files ending in .env.example)
    # TODO 3: for each line that matches a pattern, add "path:line_number  <first 6 chars>..."
    #         never print the whole secret
    return findings


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    findings = scan(root)
    for finding in findings:
        print(finding)
    # TODO 4: print a summary and exit with code 1 if anything was found


if __name__ == "__main__":
    main()
