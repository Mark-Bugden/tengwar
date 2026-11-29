"""The fonts the generator draws from: where each comes from, its licence, and drawing its glyphs.

`uv run python -m tengwar.fonts` downloads them into fonts/, which git ignores, and checks each file
against the hash recorded here, so every machine draws from the same files. The README's "Fonts and
tools" lists them with their licences.
"""

import hashlib
import io
import sys
import urllib.request
import zipfile
from dataclasses import dataclass
from functools import cache

import numpy as np
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

from . import paths


@dataclass(frozen=True)
class Font:
    name: str
    file: str  # the file in fonts/
    url: str
    sha256: str  # of the download, which is the font itself or a zip holding it
    licence: str
    member: str | None = None  # the font's path inside the zip
    # Whether glyph outlines, and strokes traced from them, may ship with the demo. Only fonts under the
    # SIL Open Font License; the GPL fonts' exception may not cover a data file inside a program.
    outlines: bool = True

    @property
    def path(self):
        return paths.FONTS / self.file

    @property
    def tt(self):
        return open_font(self.path)

    @property
    def upm(self):
        return self.tt["head"].unitsPerEm

    def has(self, codepoint):
        return codepoint in self.tt.getBestCmap()

    def bounds(self, codepoint):
        """The ink's box in font units, (xmin, ymin, xmax, ymax) with y up, or None if the glyph is empty."""
        glyphs = self.tt.getGlyphSet()
        pen = BoundsPen(glyphs)
        glyphs[self.tt.getBestCmap()[codepoint]].draw(pen)
        return pen.bounds

    def mask(self, codepoint, scale, pad=8):
        """The glyph as a boolean image, at `scale` pixels per font unit.

        Returns the image and the pixel position of the glyph's origin, the point where its advance starts
        on the baseline, so a pixel (row, col) is at font units ((col - ox) / scale, (oy - row) / scale).
        """
        xmin, ymin, xmax, ymax = self.bounds(codepoint)
        ox = pad - int(np.floor(xmin * scale))
        oy = pad + int(np.ceil(ymax * scale))
        width = ox + int(np.ceil(xmax * scale)) + pad
        height = oy - int(np.floor(ymin * scale)) + pad
        image = Image.new("L", (width, height), 0)
        face = ImageFont.truetype(str(self.path), size=self.upm * scale, layout_engine=ImageFont.Layout.BASIC)
        ImageDraw.Draw(image).text((ox, oy), chr(codepoint), fill=255, font=face, anchor="ls")
        return np.asarray(image) >= 128, (ox, oy)


@cache
def open_font(path):
    return TTFont(path)


SOURCEFORGE = "https://downloads.sourceforge.net/project/freetengwar/TengwarFont"
OPEN_RELAY = (
    "https://raw.githubusercontent.com/kreativekorp/open-relay/3fd892de31bb7903e736ba53ee2b5c3e923b2882"
)

FONTS = {
    font.name: font
    for font in [
        Font(
            "Noto Sans Runic",
            "NotoSansRunic-Regular.ttf",
            "https://github.com/notofonts/runic/releases/download/NotoSansRunic-v2.002/NotoSansRunic-v2.002.zip",
            "08916d856e590a134d609631f47a3e8062d68d621f4866d5fcd735369da218bf",
            "SIL Open Font License 1.1",
            member="NotoSansRunic/unhinted/ttf/NotoSansRunic-Regular.ttf",
        ),
        Font(
            "BabelStone Runic",
            "BabelStoneRunic.ttf",
            "https://babelstone.co.uk/Fonts/Download/BabelStoneRunic.ttf",
            "ea2e72bb807388212c8abecb2f806aff5ea6a278b5a337d506b18b3134533561",
            "SIL Open Font License 1.1, Reserved Font Name BabelStone",
        ),
        Font(
            "Constructium",
            "Constructium.ttf",
            f"{OPEN_RELAY}/Constructium/Constructium.ttf",
            "ce37daf8e375f0cc0c685851621f3d139a6eb05467374cd0edbaa13644e82485",
            "SIL Open Font License 1.1",
        ),
        Font(
            "Alco Sans",
            "AlcoSans.ttf",
            f"{OPEN_RELAY}/AlcoSans/AlcoSans.ttf",
            "b3e8faae4249b340d9a4bd00addf94a74cdaea2f8f70c09a9f1c55050a349c25",
            "SIL Open Font License 1.1",
        ),
        Font(
            "Alcarin Tengwar",
            "AlcarinTengwar-Regular.ttf",
            "https://raw.githubusercontent.com/Tosche/Alcarin-Tengwar/a4530d430ea01871b0b0a54d1de218d2ffde0ea5/"
            "Fonts%20Static/AlcarinTengwar-Regular.ttf",
            "0ff2b1049661933f1122fa075ccf22bc03ff90f06bbdef6d29b36e2499106b34",
            "SIL Open Font License 1.1, Reserved Font Name Alcarin",
        ),
        Font(
            "Tengwar Formal CSUR",
            "TengwarFormalCSUR.ttf",
            f"{SOURCEFORGE}/TengwarFormalCSUR11.zip",
            "924c282f7f967ecf6ca81003d95d4355dcccda9cf3fb7afdc746cb9d8f8250c7",
            "SIL Open Font License 1.1, Reserved Font Name Tengwar Formal",
            member="TengwarFormalCSUR11/TengwarFormalCSUR.ttf",
        ),
        Font(
            "Tengwar Telcontar",
            "tengtelc.ttf",
            f"{SOURCEFORGE}/TengwarTelcontar.008.zip",
            "f88780510e5c14f66e252fabce5d58febc7bec962d5c17f21ac82002ce85b925",
            "GPL 3 or later, with a font exception",
            member="tengtelc.ttf",
            outlines=False,
        ),
        Font(
            "FreeMonoTengwar",
            "FreeMonoTengwar.ttf",
            f"{SOURCEFORGE}/FreeMonoTengwar.2013-07-21.zip",
            "11a33522a6a7aa43120f0e9f98862d922a89228ed762738809132e3b26784907",
            "GPL 3 or later, with a font exception",
            member="FreeMonoTengwar.2013-07-21/FreeMonoTengwar.ttf",
            outlines=False,
        ),
    ]
}


def download(font):
    request = urllib.request.Request(font.url, headers={"User-Agent": "tengwar-glyph-generator"})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != font.sha256:
        raise RuntimeError(f"{font.name}: {font.url} has changed (sha256 {digest}, expected {font.sha256})")
    if font.member:
        data = zipfile.ZipFile(io.BytesIO(data)).read(font.member)
    font.path.parent.mkdir(parents=True, exist_ok=True)
    font.path.write_bytes(data)


def main():
    for font in FONTS.values():
        if font.path.exists():
            print(f"have {font.name}")
            continue
        print(f"downloading {font.name} from {font.url}")
        download(font)
    return 0


if __name__ == "__main__":
    sys.exit(main())
