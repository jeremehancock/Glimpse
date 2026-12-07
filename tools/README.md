# `tools/` — development only

Nothing here ships. The `Dockerfile` copies `scripts/`, `web/` and `config/`, and
this directory is in none of them. It is also not imported by anything under
`tests/`, so `make test` does not depend on it.

These are kept on purpose, not left behind. `make test` cannot check anything
these measure — CI has no browser and no library — so the guarantees they cover
exist only when someone runs them.

| File | What |
| --- | --- |
| `browser.py` | Drive a real Chromium over CDP and measure the rendered page |
| `seed_library.py` | Generate a fake library snapshot at any size |
| `grid_metrics.py` | Measure the media grid's cost — nodes, frame rate, invisible cards |
| `render_icons.py` | Draw every icon under `web/images/` (and `web/favicon.ico`) from the one logo drawing |

## Why these are committed rather than written per session

Both had been rebuilt from scratch more than once, from notes in old
transcripts, because neither lived anywhere. That is how a session ends up
verifying the wrong thing.

**`browser.py`** exists because the obvious approach does not work.
`chromium --headless --virtual-time-budget=… --dump-dom` never fires
`requestAnimationFrame`, and Alpine's transitions, the overlay scroll lock and
the focus manager all sequence on it. Every overlay sits frozen at
`overlay-shut overlay-opening`, so the run proves overlays render *shut* and
never opens one. Five bugs reached the user that way while both the suite and
the browser check reported everything fine.

**`seed_library.py`** defaults to **7000 movies** because that is the size at
which the grid used to fail. A 400-item fixture showed nothing wrong, which was
not evidence of health: at 7,000 the page rendered 63,248 nodes, sat at ~3fps
while idle, and left 6,611 cards at `opacity: 0`. **Seed thousands or measure
nothing.**

**`grid_metrics.py`** is the harness that found that and proves it stays fixed.
The grid renders a window near the viewport now, and the bound it guarantees
cannot be checked by `make test` — CI has no browser and no library.
`tests/test_grid_windowing.py` pins the source decisions; this produces the
numbers. Run it at both widths before and after any change to `displayMedia()`:

```bash
python3 tools/grid_metrics.py --label before
```

## Using them

```bash
# 1. A container with a library in it.
#
# The entrypoint fetches on every start, and a fetch that cannot reach a media
# server DELETES the snapshots. The mount is a BIND mount, so that deletion
# lands on the host — seed to a directory outside it and keep that copy
# pristine, or the restore below has nothing left to restore from.
python tools/seed_library.py --out /tmp/seed-src --posters 60
cp -r /tmp/seed-src /tmp/seed-mount

docker run -d --name glimpse-dev -p 18081:80 -v /tmp/seed-mount:/app/data \
  -e PLEX_URL=http://127.0.0.1:32400 -e PLEX_TOKEN=x glimpse:dev
sleep 8   # let the entrypoint finish its doomed fetch first

for s in plex jellyfin; do for k in movies tvshows; do
  docker cp /tmp/seed-src/$s/$k.json glimpse-dev:/app/data/$s/$k.json
done; done

# The container writes as root through the mount, so removing these later
# needs sudo. Use a fresh directory rather than fighting it.
```

```python
# 2. Drive it
from tools.browser import Browser, nginx_requests

browser = Browser()
try:
    browser.viewport(390, 844)  # then repeat at 1280 — they differ
    browser.goto('http://127.0.0.1:18081/')

    since = nginx_requests('glimpse-dev')
    browser.goto('http://127.0.0.1:18081/')
    log = since()
    print('poster requests:', sum(1 for line in log.splitlines() if '/posters/' in line))

    print(browser.measure('.sheet__head'))
finally:
    browser.close()
```

## Driving a touch drag

`Browser.drag()` dispatches a path and samples after every move. Touch emulation
has to be on, which `viewport()` does below 768px.

```python
samples = browser.drag(
    [(330, 400), (300, 400), (240, 400), (300, 400)],  # out, and back
    """(() => {
      const m = new DOMMatrixReadOnly(
        getComputedStyle(document.querySelector('#movies-content')).transform);
      return { x: m.m41 };
    })()""",
)
```

**Assert against the coordinates, not against "it moved".** A drag's proof is
that the transform corresponds to the finger. `transform !== 'none'` is
satisfied by a transition's start value — it has already produced a false pass
here — and a handler writing a constant offset on the first move passes any
single-point check ever written. Put a reversal in the path: a handler tracking
`abs(delta)` follows a finger perfectly in one direction and refuses to come
back.

**Never time frames from a harness that runs inside them.** Dispatching
synthetic `TouchEvent`s from the same rAF callback that records frame gaps
measured a 33.4ms median where the real CDP input path measured 16.7ms — the
cost of building and dispatching the events was inside the number.

**And always run a control.** Every `browser.touch()` is a blocking websocket
round-trip that perturbs the main thread. Dispatch the identical sequence at a
position where the gesture is *not* claimed: on this machine that control drops
53–67 frames per run on its own, which is the same as the drag. Without it, the
driver's cost reads as the feature's.

## Two traps these encode

- **Test at 1280px _and_ 390px.** The overlay system behaves differently at each
  by design, so one width proves nothing.
- **Never measure caching with `PerformanceResourceTiming.transferSize`.** It
  reads `0` for anything a service worker handled, cached or not, so a fetched
  resource is indistinguishable from a cached one. It once reported the library
  snapshots as cache hits when every one had been fetched. Use
  `nginx_requests()`, which reads the container's own access log.

Requires `chromium` on `PATH` and `websocket-client` installed.

## `render_icons.py`: the icons are outputs

Every icon file in `web/images/`, `web/images/jellyfin/` and `web/images/emby/`
(the `logo.svg`, every favicon, `logo.png`, the launcher icons) and
`web/favicon.ico` is written by this script from the single drawing at its top.
Never edit one by hand: the next run overwrites it, and
`tests/test_icon_set.py` fails if the three `logo.svg` files stop matching each
other. To change the logo, change the drawing (or a colour in `ACCENTS`) and run:

    python3 tools/render_icons.py

The rendered files are committed; nothing renders them at build or boot time.
It draws two shapes. Favicons, `logo.png` and `logo.svg` are the rounded square
as drawn. The launcher icons (`apple-touch-icon.png`, `android-chrome-*`,
`glimpse-icon.png`) are an opaque full square with the logo shrunk to fit the
circle Android crops them to, and the script stops with an error if any part of
the logo reaches outside it.

`web/images/icon/` and `web/images/icons/` are the media servers' own brand
icons. This script does not touch them.

Requires `rsvg-convert` (librsvg) on `PATH` and Pillow installed.
