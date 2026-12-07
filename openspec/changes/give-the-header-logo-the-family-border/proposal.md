# Proposal

## Why

The header logo is a dark rounded square (`#1c1e24`) on a header that is almost
the same colour (`#242424`), so its edge disappears and the mark reads as a
floating eye rather than an app icon. The sister CLIX site solved the same
problem by lifting every logo off the page with a thin light ring and a soft
shadow. Giving Glimpse's header logo the same treatment makes the mark legible
and makes the apps look like one family.

## What Changes

- The header logo gains a 1px light ring and a soft drop shadow, the same values
  the CLIX site uses: `0 0 0 1px rgba(255, 255, 255, .14), 0 6px 16px rgba(0, 0, 0, .35)`.
- The ring follows the logo's existing rounded corners, so it traces the square
  rather than drawing a box around it.
- It applies to whatever image the header shows: the Plex, Jellyfin and Emby
  logos, and a `logo.png` a user has mounted over the default.
- No other logo changes. Favicons and launcher icons are image files the browser
  and the phone draw, not styled elements, and are untouched.

This change does not touch the frozen `docker-compose.yml` surface. An existing
user's compose file keeps working unchanged, and a mounted `logo.png` still
replaces the header image exactly as before; it simply gains the ring.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `visual-design`: adds a requirement that the header logo is set off from the
  header by a light ring and a shadow, on every server theme and on a
  user-supplied logo.

## Impact

- `web/index.html`: the `.logo-icon img` rule gains one `box-shadow`
  declaration.
- `tests/`: a new source-level test pins the ring and shadow on that rule.
- No change to Python, the entrypoint, the image, nginx, or the compose file.
