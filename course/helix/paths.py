"""Paths to the course root and the shared Helix Medical Systems data."""

from pathlib import Path

COURSE_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = COURSE_ROOT / "data"
DB_PATH = DATA_DIR / "helix.db"
