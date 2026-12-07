# Design

## Context

The header logo is an `<img>` inside `.logo-icon`, styled by one rule in
`web/index.html` (`.logo-icon img`: 50px tall, `border-radius: 20%`). Its source
is swapped per server at runtime (`applyServerIcons()` points it at
`images/<server>/logo.png`), and for Plex it is the file a user may mount over.
See proposal.md for why.

## Goals / Non-Goals

**Goals:**
- One declaration on the existing rule, so every source the `<img>` shows gets
  the ring with no per-server or per-file work.

**Non-Goals:**
- Changing the logo artwork, its size, or its corner radius.
- Theming the ring per server. The CLIX ring is neutral white at low opacity,
  which reads the same against every theme's header.

## Decisions

- **`box-shadow` with a 0-blur 1px spread for the ring, not `border` or
  `outline`.** A border adds 2px to the image's box and would shift the header
  layout; an `outline` ignores `border-radius` in older Safari. A spread shadow
  takes no space and follows the radius everywhere. It is also exactly what CLIX
  uses, so the two stay identical.
- **Keep `border-radius: 20%`.** The drawn square's corner is 12/64 (18.75%), so
  a 20% clip sits just inside it and the ring traces the clipped edge cleanly
  with no dark sliver outside it. CLIX uses 22% for its own logo; matching that
  number is not the goal, matching the look is.
- **Values written in the rule, not as a token.** One element uses them. A token
  would be a second place to look for no shared reader.

## Risks / Trade-offs

- [A mounted logo that is round or transparent gets a rounded-square ring that
  does not match its shape] → The existing `border-radius: 20%` already clips
  any mounted logo to that shape today, so the ring follows the shape the header
  already imposes. Said in the README's `logo.png` line, so a user choosing a logo knows the header rounds it and rings it.
- [The 6px/16px shadow could be clipped by the header] → Checked in the browser
  in all three themes at desktop and phone
  widths.
