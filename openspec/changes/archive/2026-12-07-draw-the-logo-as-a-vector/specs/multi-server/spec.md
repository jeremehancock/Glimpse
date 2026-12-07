# Spec Delta

## MODIFIED Requirements

### Requirement: Server-specific icons follow the active server

The application SHALL point its icon links at the active server's icon set,
`images/<server>/` for Jellyfin and Emby and `images/` for Plex, and SHALL use
that server's logo in the header. The icon links include the vector favicon
(`logo.svg`) alongside the raster ones, so a browser that prefers a vector
favicon shows the active server's.

The header logo SHALL be read from `logo.png` in the active server's folder.
For Plex that is `/images/logo.png`, the file the frozen compose surface lets a
user mount over, so the header never reads the vector logo in its place.

Icons are the one part of theming a custom property cannot express, a
`<link rel="icon">` requiring a real address.

#### Scenario: Icons for a non-default server

- **WHEN** the active server is Emby
- **THEN** the apple touch icon, both favicon links and the vector favicon link
  SHALL resolve under `images/emby/`

#### Scenario: Icons for the default server

- **WHEN** the active server is Plex
- **THEN** the icon links SHALL resolve directly under `images/`

#### Scenario: A user-supplied logo is honoured

- **WHEN** a file is mounted over `/app/web/images/logo.png` and the active
  server is Plex
- **THEN** the header SHALL display that file
