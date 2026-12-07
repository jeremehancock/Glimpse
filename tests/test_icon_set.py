"""Every icon the page or the manifest names exists, in every server's folder.

A missing icon fails without anyone seeing it. nginx answers a missing file
under `/images/` with the application shell (`error_page 404 /index.html`), so
the browser receives HTML where it asked for a PNG and silently shows no icon.
The page pointed its 512px icon at `android-chrome-592x592.png`, a file that
never existed, and nothing anywhere said so.

The icons are rendered by `tools/render_icons.py` from one drawing. These tests
need no image library: the facts they pin (dimensions, whether a PNG has an
alpha channel) are in the PNG header. The check that the launcher icons keep
the logo inside the circle Android crops them to needs pixels, so the render
script makes it on every run instead.
"""

import re
import struct
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from glimpse_config import resolve

REPO_ROOT = Path(__file__).resolve().parent.parent
WEB = REPO_ROOT / 'web'
INDEX = WEB / 'index.html'

ACCENTS = {'plex': '#e5a00d', 'jellyfin': '#00a4dc', 'emby': '#52b54b'}
FOLDERS = {
    server: WEB / 'images' if server == 'plex' else WEB / 'images' / server for server in ACCENTS
}

CREDENTIALS = {
    'plex': {'PLEX_URL': 'http://plex:32400', 'PLEX_TOKEN': 'ptok'},
    'jellyfin': {'JELLYFIN_URL': 'http://jf:8096', 'JELLYFIN_TOKEN': 'jtok'},
    'emby': {'EMBY_URL': 'http://emby:8096', 'EMBY_TOKEN': 'etok'},
}

# Icons a launcher masks or rounds. They must be opaque: iOS paints a
# transparent corner black.
LAUNCHER_ICONS = (
    'apple-touch-icon.png',
    'android-chrome-192x192.png',
    'android-chrome-512x512.png',
    'glimpse-icon.png',
)

PNG_SIGNATURE = b'\x89PNG\r\n\x1a\n'
PNG_RGB = 2


def png_header(path: Path) -> tuple[int, int, int]:
    """Width, height and colour type, read from the IHDR chunk."""
    data = path.read_bytes()[:26]
    assert data[:8] == PNG_SIGNATURE, f'{path} is not a PNG'
    width, height = struct.unpack('>II', data[16:24])
    return width, height, data[25]


def markup_icon_links() -> list[tuple[str, str | None]]:
    """(filename, declared size) for every icon <link> in the page's markup."""
    head = INDEX.read_text().split('</head>', 1)[0]
    links = []
    for tag in re.findall(r'<link\b[^>]*>', head):
        rel = re.search(r'\brel="([^"]+)"', tag)
        if not rel or rel.group(1) not in ('icon', 'apple-touch-icon'):
            continue
        href = re.search(r'\bhref="([^"]+)"', tag).group(1)
        assert href.startswith('/images/'), (
            f'{tag}: the markup carries the Plex set, under /images/'
        )
        size = re.search(r'\bsizes="(\d+x\d+)"', tag)
        links.append((href.removeprefix('/images/'), size.group(1) if size else None))
    return links


def repointed_icon_links() -> list[tuple[str, str | None]]:
    """(filename, declared size) for every link `applyServerIcons()` repoints."""
    source = INDEX.read_text()
    body = source[source.index('function applyServerIcons') :]
    table = body[: body.index('for (const')]
    links = []
    for selector, file in re.findall(r"'(link\[[^']+)':\s*'/([^']+)'", table):
        size = re.search(r'sizes="(\d+x\d+)"', selector)
        links.append((file, size.group(1) if size else None))
    assert links, 'found no icon table in applyServerIcons()'
    return links


def manifest_icons() -> list[tuple[str, str]]:
    icons = []
    for server, creds in CREDENTIALS.items():
        manifest = resolve({**creds, 'PRIMARY_SERVER': server}).manifest_json()
        for icon in manifest['icons']:
            prefix = '/images/' if server == 'plex' else f'/images/{server}/'
            assert icon['src'].startswith(prefix)
            icons.append((icon['src'].removeprefix(prefix), icon['sizes']))
    return icons


def every_reference() -> list[tuple[str, str | None]]:
    return sorted(
        set(markup_icon_links())
        | set(repointed_icon_links())
        | set(manifest_icons())
        | {('logo.png', None)},
        key=lambda ref: (ref[0], ref[1] or ''),
    )


def test_markup_and_repointing_name_the_same_icons():
    # The markup is the Plex set and applyServerIcons() repoints it. A link the
    # table does not name stays on the Plex icon for every other server.
    # Compared by file: the table selects the apple touch icon without its size.
    assert sorted(name for name, _ in markup_icon_links()) == sorted(
        name for name, _ in repointed_icon_links()
    )


@pytest.mark.parametrize('server', ACCENTS)
@pytest.mark.parametrize(('name', 'size'), every_reference())
def test_every_referenced_icon_exists_at_its_declared_size(server, name, size):
    path = FOLDERS[server] / name
    assert path.is_file(), f'{path.relative_to(REPO_ROOT)} is referenced but does not exist'
    if size is not None and name.endswith('.png'):
        width, height, _ = png_header(path)
        assert f'{width}x{height}' == size, (
            f'{path.relative_to(REPO_ROOT)} is {width}x{height}, declared {size}'
        )


@pytest.mark.parametrize('server', ACCENTS)
def test_the_header_logo_is_sharp_at_twice_its_display_size(server):
    # Shown at 50px. 128px keeps it sharp on a 2x screen.
    width, height, _ = png_header(FOLDERS[server] / 'logo.png')
    assert width >= 128 and height >= 128


@pytest.mark.parametrize('server', ACCENTS)
@pytest.mark.parametrize('name', LAUNCHER_ICONS)
def test_launcher_icons_have_no_alpha_channel(server, name):
    _, _, colour_type = png_header(FOLDERS[server] / name)
    assert colour_type == PNG_RGB, (
        f'{server}/{name} has colour type {colour_type}; a launcher icon must be opaque RGB'
    )


@pytest.mark.parametrize('server', ACCENTS)
def test_the_vector_logo_is_valid_and_has_no_text(server):
    root = ET.parse(FOLDERS[server] / 'logo.svg').getroot()
    assert root.tag == '{http://www.w3.org/2000/svg}svg'
    assert not [el for el in root.iter() if el.tag.endswith('}text')]


@pytest.mark.parametrize('server', ACCENTS)
def test_the_vector_logo_carries_only_its_own_accent(server):
    svg = (FOLDERS[server] / 'logo.svg').read_text().lower()
    assert ACCENTS[server] in svg
    for other, accent in ACCENTS.items():
        if other != server:
            assert accent not in svg, f'{server}/logo.svg carries the {other} accent'


def test_the_three_vector_logos_are_one_drawing():
    # They are rendered from one template. A hand edit to one of them forks the
    # family silently, because each still looks fine on its own.
    normalised = {
        server: (FOLDERS[server] / 'logo.svg').read_text().lower().replace(accent, 'ACCENT')
        for server, accent in ACCENTS.items()
    }
    assert len(set(normalised.values())) == 1, 'the logo.svg files differ by more than their accent'
