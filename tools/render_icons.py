"""Render every Glimpse icon from the one drawing below.

Development tooling. Not shipped, and not run by the build or at boot: the PNGs
it writes are committed, so nothing under `web/` gains a build step.

    python3 tools/render_icons.py

Writes, for each server identity (Plex into `web/images/`, Jellyfin and Emby
into `web/images/<server>/`):

    logo.svg                     the drawing itself, in that server's accent
    favicon-16x16.png            the mark (rounded square), as drawn
    favicon-32x32.png
    favicon.ico                  16, 32 and 48 in one file
    logo.png                     128px: the header shows it at 50px, so it
                                 stays sharp at twice the pixel density
    apple-touch-icon.png         full-bleed: an opaque square with the mark
    android-chrome-192x192.png   scaled into the 80% circle a launcher keeps
    android-chrome-512x512.png
    glimpse-icon.png             1024px

plus the Plex `favicon.ico` again at `web/favicon.ico`, for the browser's
automatic request to the site root.

Every one of those files is an OUTPUT. Never edit one by hand: the next run
overwrites it, and `tests/test_icon_set.py` fails if the three `logo.svg` files
stop matching each other.

Requires `rsvg-convert` (librsvg) on PATH and Pillow.
"""

from __future__ import annotations

import io
import math
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / 'web'

BACKGROUND = '#1c1e24'
SCREEN = '#30333c'

# The server identities and their accents. The same three colourways the icon
# sets have always used; the folder is where the page and the manifest look.
ACCENTS: dict[str, str] = {
    'plex': '#e5a00d',
    'jellyfin': '#00a4dc',
    'emby': '#52b54b',
}

# The drawing, on a 64x64 viewBox centred on (32, 32). `{accent}` is the only
# thing that differs between servers.
DRAWING = """\
  <rect width="64" height="64" rx="12" fill="{background}"/>
  <!-- the eye: a glimpse of the library -->
  <path d="M6 32 C15 13 49 13 58 32 C49 51 15 51 6 32 Z"
        fill="none" stroke="{accent}" stroke-width="5" stroke-linejoin="round"/>
  <!-- the screen it is looking at, with the play button -->
  <rect x="20" y="22" width="24" height="20" rx="5" fill="{screen}"/>
  <path d="M28 26.5 L38.5 32 L28 37.5 Z"
        fill="{accent}" stroke="{accent}" stroke-width="2" stroke-linejoin="round"/>
"""

# The eye's outer edge is 28.5 units from the centre (26 to its tip plus half
# the stroke). A maskable icon is guaranteed only the circle of 40% of its
# width, 25.6 units here, so the full-bleed shape scales the drawing down.
FULL_BLEED_SCALE = 0.82
SAFE_RADIUS = 0.40

MARK_SIZES = {'favicon-16x16.png': 16, 'favicon-32x32.png': 32, 'logo.png': 128}
FULL_BLEED_SIZES = {
    'apple-touch-icon.png': 180,
    'android-chrome-192x192.png': 192,
    'android-chrome-512x512.png': 512,
    'glimpse-icon.png': 1024,
}
ICO_SIZES = (16, 32, 48)


def folder(server: str) -> Path:
    return WEB / 'images' if server == 'plex' else WEB / 'images' / server


def mark_svg(accent: str) -> str:
    body = DRAWING.format(accent=accent, background=BACKGROUND, screen=SCREEN)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
        f'role="img" aria-label="Glimpse">\n{body}</svg>\n'
    )


def full_bleed_svg(accent: str) -> str:
    # The rounded square is the same colour as the square behind it, so its
    # corners vanish and nothing else has to be redrawn for this shape.
    body = DRAWING.format(accent=accent, background=BACKGROUND, screen=SCREEN)
    s = FULL_BLEED_SCALE
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">\n'
        f'  <rect width="64" height="64" fill="{BACKGROUND}"/>\n'
        f'  <g transform="translate(32 32) scale({s}) translate(-32 -32)">\n'
        f'{body}  </g>\n</svg>\n'
    )


def rasterise(svg: str, size: int):  # -> PIL.Image.Image
    from PIL import Image

    png = subprocess.run(
        ['rsvg-convert', '--width', str(size), '--height', str(size), '--format', 'png'],
        input=svg.encode(),
        capture_output=True,
        check=True,
    ).stdout
    return Image.open(io.BytesIO(png)).convert('RGBA')


def assert_inside_safe_zone(image, name: str) -> None:
    """Every pixel outside the maskable circle must be plain background."""
    size = image.width
    bg = tuple(int(BACKGROUND[i : i + 2], 16) for i in (1, 3, 5))
    centre = (size - 1) / 2
    radius = SAFE_RADIUS * size
    pixels = image.load()
    for y in range(size):
        for x in range(size):
            if math.hypot(x - centre, y - centre) <= radius:
                continue
            if max(abs(a - b) for a, b in zip(pixels[x, y][:3], bg, strict=True)) > 2:
                raise SystemExit(
                    f'{name}: the mark reaches outside the safe circle at ({x}, {y}); '
                    'a launcher that crops to it would cut the logo'
                )


def write_ico(svg: str, path: Path) -> None:
    images = [rasterise(svg, n) for n in ICO_SIZES]
    images[-1].save(
        path,
        format='ICO',
        sizes=[(n, n) for n in ICO_SIZES],
        append_images=images[:-1],
    )


def render(server: str, accent: str) -> list[Path]:
    out = folder(server)
    out.mkdir(parents=True, exist_ok=True)
    written = []

    mark = mark_svg(accent)
    (out / 'logo.svg').write_text(mark)
    written.append(out / 'logo.svg')

    for name, size in MARK_SIZES.items():
        rasterise(mark, size).save(out / name, optimize=True)
        written.append(out / name)

    write_ico(mark, out / 'favicon.ico')
    written.append(out / 'favicon.ico')

    bleed = full_bleed_svg(accent)
    for name, size in FULL_BLEED_SIZES.items():
        image = rasterise(bleed, size)
        assert_inside_safe_zone(image, f'{server}/{name}')
        # Saved without an alpha channel: a launcher icon must be opaque, and
        # iOS paints transparent corners black.
        image.convert('RGB').save(out / name, optimize=True)
        written.append(out / name)

    if server == 'plex':
        write_ico(mark, WEB / 'favicon.ico')
        written.append(WEB / 'favicon.ico')

    return written


def main() -> int:
    missing = []
    if shutil.which('rsvg-convert') is None:
        missing.append('rsvg-convert (install librsvg: `librsvg2-bin` on Debian/Ubuntu)')
    try:
        import PIL  # noqa: F401
    except ImportError:
        missing.append('Pillow (`python3 -m pip install pillow`)')
    if missing:
        print('render_icons.py needs, and could not find:', file=sys.stderr)
        for item in missing:
            print(f'  - {item}', file=sys.stderr)
        return 1

    for server, accent in ACCENTS.items():
        for path in render(server, accent):
            print(path.relative_to(ROOT))
    return 0


if __name__ == '__main__':
    sys.exit(main())
