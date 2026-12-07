# Design

## Context

Each server's icon set is a folder of hand-made PNGs (`images/`,
`images/jellyfin/`, `images/emby/`), plus `web/favicon.ico` at the root for the
browser's automatic `/favicon.ico` request. The page's `<link>` tags carry the
Plex addresses and `applyServerIcons()` repoints them for the active server; the
manifest's two icons come from `glimpse_config.py`. Both name files by a fixed
filename inside the server's folder, so redrawing the files in place changes
nothing about how they are found.

The approved drawing is a 64x64 viewBox: a `#1c1e24` square with `rx="12"`, an
eye outline (stroke 5) and a play triangle in the accent. A `#30333c` box
behind the play button was dropped after review: a second background inside the
eye read as a distraction rather than as a screen.
The drafts are in the session scratchpad; implementation copies them in.

`nothing in web/ is built or bundled` holds: rendering happens on a developer's
machine and the PNGs are committed, exactly like the hand-made ones they replace.

## Goals / Non-Goals

**Goals:**
- One drawing, three accents, every raster regenerated from it by one command.
- A test that fails when the page or manifest names an icon that is not there,
  or a size that is not the file's.

**Non-Goals:**
- Re-theming anything else. Manifest colours, `theme-color` and the CSS tokens
  are unchanged; the icons' background is the family's `#1c1e24`, not each
  server's manifest colour.
- `images/icon/` and `images/icons/` (the media-server brand icons). They are a
  different thing and are left alone.
- Busting the 7-day `/images/` cache. Old favicons age out on their own.

## Decisions

**The source of truth is a template in the render script, and it writes the
three `logo.svg` files too.** Three hand-maintained SVGs that differ only in one
colour drift the moment one is touched and the others are not. The alternative,
one committed SVG with a CSS variable for the accent, does not work for a
favicon or an `<img>`: neither inherits the page's custom properties. So
`tools/render_icons.py` holds the drawing with an accent placeholder and a table
of the three accents, and emits `logo.svg` plus every raster into each folder. A
test asserts the three `logo.svg` files are identical once their accent is
normalised, so a hand edit to one of them fails the build instead of silently
forking it.

**Two shapes from one drawing.** The *mark* is the drawing as is (favicons,
`favicon.ico`, `logo.png`, `logo.svg`). The *full-bleed* shape wraps the same
drawing in an opaque square of the same `#1c1e24` and scales it about the centre
so the eye's outer edge (28.5 units from centre at 1:1) lands inside the 80%
safe circle (25.6 units), with margin: a scale of about 0.82. Because the
rounded square is the same colour as the full-bleed background, its corners
vanish and nothing else needs redrawing. Used for `apple-touch-icon.png`,
`android-chrome-192x192.png`, `android-chrome-512x512.png` and
`glimpse-icon.png`. Alternative considered: one shape everywhere. A rounded
square inside a launcher's own mask shows a second set of corners on iOS and
loses the eye's tips to Android's circle.

**Rasterise with `rsvg-convert`; Pillow only for `favicon.ico` and the
safe-zone check.** `rsvg-convert` (librsvg) renders SVG faithfully at exact
pixel sizes, anti-aliased, and is one package on every Linux distribution and in
Homebrew. Pillow
packs the 16/32/48 renderings into the `.ico`. Both are development
dependencies; neither enters the image, CI or `make install`. The script
refuses to run with a clear message when either is missing.

**The safe-zone check lives in the render script; the test checks what it can
without an image library.** Verifying "nothing outside the 80% circle but
background" needs pixels. The suite deliberately has no image dependency, so the
script asserts it on every render and the test pins the cheaper facts a PNG
header carries: dimensions, and that the launcher icons have no alpha channel
(colour type 2), which is what "fully opaque" requires.

**The header keeps `logo.png`, rendered at 128px.** Switching the header to
`logo.svg` would ignore a user's mounted `logo.png`, which the frozen compose
surface promises to honour. 128px is above twice the 50px display size.

**The SVG favicon is added to the existing icon-link table**, both in the
markup and in `applyServerIcons()`, as `link[rel="icon"][type="image/svg+xml"]`.
That table is the one place icon addresses are repointed, so the new link
follows the active server for free.

**The 592 fix is two string edits**, the `<link>` and the table entry, and the
new test is what keeps it fixed: it resolves every reference against every
server folder.

## Risks / Trade-offs

- [A browser shows the old favicon for up to 7 days] → Accepted. That is the
  standing `/images/` cache policy, and the root `/favicon.ico` follows the
  extension rule with the same lifetime.
- [The SVG favicon wins over a user's mounted logo] → No change in kind: the
  favicons were always the Glimpse mark, never the mounted `logo.png`.
- [An installed PWA keeps its old launcher icon] → Platforms refresh installed
  icons on their own schedule; nothing in the app can force it. Accepted.
- [`logo.svg` is served by the `\.svg$` rule rather than the `/images/` rule] →
  Both carry the same 7-day policy, so the difference is invisible. No nginx
  change.
- [A future hand edit to one PNG] → The render script overwrites it on the next
  run; the docs say the PNGs are outputs.

## Migration Plan

None for users: same paths, same compose file. Rollback is reverting the commit,
which restores the old PNGs.
