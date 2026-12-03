"""Where the pipeline reads and writes, relative to the repository root."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

REFERENCE = ROOT / "reference"  # the hand-checked class lists, reading tables and guide lines: committed
STROKES = ROOT / "strokes"  # the stroke definitions traced from fonts: committed
FONTS = ROOT / "fonts"  # the downloaded fonts: ignored by git, made by `python -m tengwar.fonts`
SAMPLES = ROOT / "data" / "samples"  # sample sheets for checking by eye: ignored by git
PICTURES = ROOT / "data" / "pictures"  # the training pictures: ignored by git
MODELS = ROOT / "data" / "model"  # the trained networks, their scores and exported weights: ignored by git
COLLECT = ROOT / "data" / "collect"  # the collection page's prompts, with fonts' traces: ignored by git
DRAWINGS = ROOT / "drawings"  # Mark's hand-drawn set, which the collection page saves: committed
DEMO_MODELS = ROOT / "demo" / "public" / "model"  # the networks the demo runs: committed
