# Spec Delta

## ADDED Requirements

### Requirement: Each server's icon set is drawn from one vector source

Each server's icon folder (`images/` for Plex, `images/jellyfin/`,
`images/emby/`) SHALL hold a `logo.svg` in the family style: an eye with a play
button on a dark rounded square, no text, in that server's accent (`#e5a00d`
Plex, `#00a4dc` Jellyfin, `#52b54b` Emby). Every raster icon in the folder SHALL
be a rendering of that file, never a separately drawn image.

#### Scenario: Every folder has its vector logo

- **WHEN** the shipped web root is inspected
- **THEN** `images/logo.svg`, `images/jellyfin/logo.svg` and
  `images/emby/logo.svg` SHALL each exist, be valid SVG, and contain no text
  element

#### Scenario: The logo carries its server's accent

- **WHEN** `images/jellyfin/logo.svg` is read
- **THEN** its marks SHALL be drawn in `#00a4dc`, and in no other server's
  accent

### Requirement: Launcher icons are full-bleed with the mark inside the safe zone

The apple touch icon, both android-chrome icons and the 1024px source icon SHALL
be opaque and fill their whole square with the background, with the mark scaled
to sit inside the central 80% circle a maskable icon is guaranteed to keep.
Favicons and the header logo SHALL use the rounded-square mark as drawn.

#### Scenario: The maskable icon survives a circular crop

- **WHEN** `android-chrome-192x192.png` is cropped to the circle of 80% of its
  width centred on the image
- **THEN** no part of the eye or the play button SHALL be removed

#### Scenario: A launcher icon has no transparent corners

- **WHEN** `apple-touch-icon.png` in any server's folder is read
- **THEN** every pixel SHALL be fully opaque

### Requirement: Every referenced icon exists in every server's folder

Every icon file named by `index.html` (in its markup and in the addresses it
points icon links at for the active server) or by the generated manifest SHALL
exist in each server's icon folder, at the pixel size the reference declares.
A missing icon is answered by nginx with the application shell, which is not an
image and fails without an error anyone sees.

#### Scenario: The 512px icon link names a real file

- **WHEN** the page's 512px icon link is resolved for any server
- **THEN** it SHALL name `android-chrome-512x512.png`, and that file SHALL exist
  in that server's folder and be 512 by 512 pixels

#### Scenario: A declared size matches the file

- **WHEN** an icon is referenced with `sizes="WxH"`
- **THEN** the file in every server's folder SHALL be exactly W by H pixels

#### Scenario: The header logo is sharp on a high-density screen

- **WHEN** `logo.png` in any server's folder is read
- **THEN** it SHALL be at least 128 by 128 pixels, so its 50px display size is
  not upscaled at twice the pixel density
