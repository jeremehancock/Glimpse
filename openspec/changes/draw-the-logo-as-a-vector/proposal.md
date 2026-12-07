# Proposal

## Why

Glimpse's logo exists only as raster files cut by hand: the header logo is a
50x50 PNG with the word "glimpse" baked in, so it is soft on any high-density
screen, and nothing ties the dozen icon files in each server's folder to one
source, so they cannot be redrawn without redrawing each one. The other apps in
the family (Marquee, Episodarr, CLIX, Cinemetric) each have a 64x64 vector mark
on a dark rounded square with no text; Glimpse is the one that does not match
(GitHub issue #34).

While tracing where those files are used, one is referenced but does not exist:
the page's 512px icon link points at `android-chrome-592x592.png`, so every
browser that asks for the large icon gets the app shell back instead of an image.

## What Changes

- A vector logo per server identity, drawn in the family style: the eye with a
  play button on a dark screen, no text, legible at 16px. Gold `#e5a00d` for
  Plex, blue `#00a4dc` for Jellyfin, green `#52b54b` for Emby, the same three
  colourways the raster sets already use. Each lives beside its icon set as
  `logo.svg` (`images/`, `images/jellyfin/`, `images/emby/`).
- Every raster icon in those three folders is regenerated from its server's
  vector source by a development script in `tools/`, never by hand and never at
  build or boot time. The rendered PNGs are committed; nothing in `web/` gains a
  build step.
- Two shapes are rendered from one drawing: the rounded-square mark (favicons,
  the header logo, `logo.svg` itself) and a full-bleed square with the mark
  inside the maskable safe zone (apple touch icon, the android-chrome icons, the
  1024px source icon), because the launcher crops those and a rounded square
  inside a cropped square shows its own corners.
- The header logo is rendered at a resolution that stays sharp at its 50px
  display size on a high-density screen. Its path, `/images/logo.png`, is
  unchanged.
- The page gains an SVG favicon link that follows the active server like the
  existing icon links, so a browser that supports vector favicons shows a sharp
  one at every size.
- The 512px icon link is pointed at the file that exists, and a test asserts that
  every icon the page and the manifest reference exists in every server's folder.
- `glimpse-icon-text.png` (the logo with the wordmark) is removed: nothing in
  the repository references it, and the family marks carry no text.

**Frozen `docker-compose.yml` surface:** not changed. The optional
`./logo.png:/app/web/images/logo.png` override keeps working exactly as it does:
the header still reads `/images/logo.png` for Plex, so a mounted file still
replaces it. No variable, port, volume or image name moves. An existing user has
to do nothing.

Outside this repository, and not part of this change's spec: Glimpse-Site gains
`assets/img/family/glimpse.svg`, and the family sections of the sibling sites
that still show `glimpse.png` can switch to it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `pwa`: adds that every server's icon set is rendered from one vector source in
  two shapes (mark and full-bleed), and that every icon the page and the
  manifest reference exists in every server's folder.
- `multi-server`: "Server-specific icons follow the active server" extends to the
  new SVG favicon link, and states that the header logo for Plex is still read
  from `/images/logo.png` so a mounted override is honoured.

## Impact

- `web/images/`, `web/images/jellyfin/`, `web/images/emby/`: new `logo.svg` in
  each; every PNG and `favicon.ico` regenerated; `glimpse-icon-text.png` removed.
- `web/index.html`: the 512px link fixed (two places: the `<link>` and
  `applyServerIcons()`), an SVG favicon link added to both.
- `tools/`: a new icon-rendering script. Development only; it needs
  `rsvg-convert` and Pillow on the developer's machine, not in the image or CI.
- `tests/`: a new test that every referenced icon exists, at the size it claims.
- `docs/` / `README.md`: a note on how to regenerate the icons.
- No `Dockerfile`, `config/` or entrypoint change. `manifest.json` paths and
  `glimpse_config.py` are unchanged; the files they name are redrawn in place.
- Browsers hold `/images/` for 7 days (nginx), so an existing visitor may see the
  old favicon for up to a week. That is the documented policy for `/images/`
  and is accepted rather than worked around.
