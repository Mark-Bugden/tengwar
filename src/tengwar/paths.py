"""Where the pipeline reads and writes, relative to the repository root."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

REFERENCE = ROOT / "reference"  # the hand-checked class lists and reading tables: committed
