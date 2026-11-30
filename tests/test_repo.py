"""Checks on the repository: the slug agrees wherever the site reads it, the demo draws the generator's guide
lines, and git ignores what it should."""

import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"
SLUG = "tengwar"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


MANIFEST = read_json(DEMO / "public" / "manifest.json")
PACKAGE = read_json(DEMO / "package.json")


def test_the_slug_matches_everywhere_the_site_contract_lists():
    assert MANIFEST["slug"] == SLUG
    assert MANIFEST["writeup"] == f"/projects/{SLUG}/"
    assert PACKAGE["name"] == f"{SLUG}-demo"
    assert f'data-demo="{SLUG}"' in (DEMO / "index.html").read_text(encoding="utf-8")


def test_the_kit_is_pinned_to_a_tag_that_matches_the_manifest():
    pin = PACKAGE["dependencies"]["@mark-bugden/demo-kit"]
    match = re.fullmatch(r"github:Mark-Bugden/demo-kit#v(\d+\.\d+\.\d+)", pin)
    assert match, f"the kit must be pinned to a release tag, not {pin}"
    assert match[1] == MANIFEST["kitVersion"]


def test_the_board_draws_the_guide_lines_the_generator_uses():
    # The demo can't import from outside demo/, so it keeps a copy.
    assert read_json(DEMO / "src" / "guide_lines.json") == read_json(ROOT / "reference" / "guide_lines.json")


def ignored(relative):
    """Whether git would ignore `relative`, judged by the ignore rules alone (--no-index)."""
    result = subprocess.run(["git", "check-ignore", "-q", "--no-index", relative], cwd=ROOT)
    assert result.returncode in (0, 1), f"git check-ignore failed for {relative}"
    return result.returncode == 0


@pytest.mark.parametrize(
    "path",
    [
        ".env",
        ".venv/",
        "demo/node_modules/",
        "demo/dist/",
        "fonts/Constructium.ttf",
        "data/samples/x.png",
        "data/collect/test.json",
    ],
)
def test_secrets_build_output_fonts_and_generated_images_are_ignored(path):
    assert ignored(path)


# The demo's runtime files must be committed, since CI builds the demo without running the pipeline, and so
# must Mark's drawings, which can't be made again.
@pytest.mark.parametrize(
    "path",
    [
        "uv.lock",
        "demo/package-lock.json",
        "demo/public/manifest.json",
        "demo/public/model/weights.json",
        "demo/public/data/outlines.json",
        "reference/guide_lines.json",
        "strokes/runes.json",
        "strokes/tengwar.json",
        "drawings/test/runes.jsonl",
        "drawings/test/tengwar.jsonl",
        "drawings/finetune/tengwar.jsonl",
    ],
)
def test_lockfiles_the_demos_runtime_files_and_the_drawings_are_tracked(path):
    assert not ignored(path)
