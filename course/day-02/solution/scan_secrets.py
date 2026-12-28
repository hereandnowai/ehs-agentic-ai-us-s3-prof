"""A tiny secret scanner. Exit code 1 means a possible leak was found.

Run from the course folder:  uv run day-02/solution/scan_secrets.py day-02/starter
"""

import re
import sys
from pathlib import Path

SUFFIXES = {".py", ".ipynb", ".md", ".toml"}

PATTERNS = [
    re.compile(r"sk-[A-Za-z0-9_-]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"""api_key["']?\s*[:=]\s*["']([^"'\s]{20,})["']""", re.IGNORECASE),
]


def scan(root: Path) -> list[str]:
    findings = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix not in SUFFIXES and not path.name.endswith(".env.example"):
            continue
        for number, line in enumerate(path.read_text(errors="ignore").splitlines(), start=1):
            for pattern in PATTERNS:
                match = pattern.search(line)
                if match:
                    secret = match.group(match.lastindex or 0)
                    findings.append(f"{path}:{number}  {secret[:6]}...")
                    break
    return findings


def main() -> None:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    findings = scan(root)
    for finding in findings:
        print(finding)
    if findings:
        print(f"🚨 {len(findings)} possible secret(s) found. Move them to .env.")
        sys.exit(1)
    print("✅ No secrets found.")


if __name__ == "__main__":
    main()
