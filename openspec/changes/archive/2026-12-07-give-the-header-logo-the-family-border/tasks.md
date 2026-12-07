# Tasks

## 1. Draw the ring

- [x] 1.1 Add `box-shadow: 0 0 0 1px rgba(255, 255, 255, .14), 0 6px 16px rgba(0, 0, 0, .35)` to the `.logo-icon img` rule in `web/index.html`, with a short comment saying why (the logo square is nearly the header colour) and where the values come from (the CLIX site); verify `make lint` passes
- [x] 1.2 Add `tests/test_logo_ring.py` asserting the `.logo-icon img` rule carries exactly that shadow and keeps its `border-radius`, and that no other rule in the page targets the header logo's `box-shadow`; verify it passes, and fails when the declaration is removed
- [x] 1.3 Update the README's `logo.png` line to say a mounted logo is shown with rounded corners and a light ring; verify `make lint` and `make test` pass

## 2. Check it in the browser

- [x] 2.1 Serve the web root locally and check the header logo shows the ring and shadow under the Plex, Jellyfin and Emby themes, at desktop width and at phone width, at the top of the page and after scrolling; verify the shadow is not cut off by the header (the header is a fixed 70px and does not shrink on scroll, so the two positions are the same)
- [x] 2.2 Replace `images/logo.png` with a different image (a stand-in for a mounted logo) in the local copy and check the header shows it with the same ring; verify the corners are traced, not boxed

## Workflow follow-up

- Run `/shipit` to commit, push and open the PR; validate the `:dev` image before archiving.
- Archive the change in the same PR as the code.
