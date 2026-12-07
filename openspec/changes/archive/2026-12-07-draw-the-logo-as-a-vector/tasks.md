# Tasks

## 1. The render script and the vector logos

- [x] 1.1 Add `tools/render_icons.py`: the approved 64x64 drawing as a template with an accent placeholder, the three accents (`plex` `#e5a00d` → `web/images/`, `jellyfin` `#00a4dc`, `emby` `#52b54b` → `web/images/<server>/`), and a clear refusal when `rsvg-convert` or Pillow is missing. Verify by running it with `PATH` stripped of `rsvg-convert` and seeing the message, not a traceback
- [x] 1.2 Have it write `logo.svg` into each folder, and render the mark shape to `favicon-16x16.png`, `favicon-32x32.png`, `logo.png` (128px) and `favicon.ico` (16/32/48), plus the Plex `favicon.ico` again at `web/favicon.ico`. Verify each output's dimensions with `file`
- [x] 1.3 Have it render the full-bleed shape (opaque `#1c1e24` square, drawing scaled about the centre to fit the 80% safe circle) to `apple-touch-icon.png` (180), `android-chrome-192x192.png`, `android-chrome-512x512.png` and `glimpse-icon.png` (1024), saved without an alpha channel, and assert after each render that every pixel outside the safe circle is the background. Verify the assertion fires by temporarily setting the scale to 1.0
- [x] 1.4 Run the script, delete `glimpse-icon-text.png` from all three folders, and look at the results: a contact sheet of every file in every folder at its real size and enlarged, checked by eye against the approved draft
- [x] 1.5 Add a row for `render_icons.py` to `tools/README.md` saying the PNGs and `logo.svg` files are its outputs and are never edited by hand, with the command to regenerate them and its two dependencies. Verify the documented command runs as written

## 2. The page's icon links

- [x] 2.1 In `web/index.html`, point the 512px `<link>` and its `applyServerIcons()` entry at `android-chrome-512x512.png`. Verify with `grep -n 592 web/index.html` returning nothing
- [x] 2.2 Add `<link rel="icon" type="image/svg+xml" href="/images/logo.svg">` to the markup and a matching entry to `applyServerIcons()`'s table. Verify in a browser with Jellyfin active that the link's `href` is `/images/jellyfin/logo.svg` and the tab shows the blue mark
- [x] 2.3 Verify the header still reads `logo.png` for each server, and that with a different file mounted over `/app/web/images/logo.png` in `make docker-smoke`'s container (or a local nginx with the same mount) the header shows that file

## 3. Tests

- [x] 3.1 Add `tests/test_icon_set.py` (stdlib only, PNG sizes read from the IHDR chunk): every icon `index.html` names, in its markup and in `applyServerIcons()`, and every icon the manifest generator names, exists in all three folders at the size its `sizes` declares; `logo.png` is at least 128px; launcher icons have no alpha channel. Verify it fails against the unmodified `592` reference (stash 2.1 and run it), then passes
- [x] 3.2 In the same file, assert each folder's `logo.svg` parses as XML, contains no `<text>`, carries its own accent and no other server's, and that the three are identical once the accent is normalised. Verify by hand-editing one file's stroke width and seeing the test fail
- [x] 3.3 `make lint` and `make test` both pass

## 4. Docs

- [x] 4.1 Update the `web/images/` tree in `README.md` (it lists an `icon.png` that does not exist, omits `logo.png` and `logo.svg`, and shows the per-server folders holding only three of their files) and check `docs/` for any other stale mention. Verify by comparing the tree against `ls -R web/images`
- [x] 4.2 Check the project `CLAUDE.md` for anything this makes stale; if nothing, say so in the PR

## 5. Glimpse-Site (separate repository)

- [x] 5.1 Copy the Plex `logo.svg` to `Glimpse-Site/assets/img/family/glimpse.svg`, and in the family sections of Marquee-Site, Episodarr-Site, CLIX-Site and `cinemetric/website` replace `glimpse.png` with it. These are separate repos and are committed there, not in this PR; list them in the PR so they ship together. Verify each page in a browser shows the new mark beside the others

## Workflow follow-up

- `/shipit` commits, pushes and opens the PR.
- Validate the `:dev` image in a browser (favicon, header logo, an installed PWA icon on a phone if available) before archiving.
- Archive the change in the same PR as the code.
