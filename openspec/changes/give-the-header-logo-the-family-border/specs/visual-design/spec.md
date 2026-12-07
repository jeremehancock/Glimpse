# Spec Delta

## ADDED Requirements

### Requirement: The header logo is lifted off the header

The header logo SHALL be drawn with a 1px light ring and a soft drop shadow,
`0 0 0 1px rgba(255, 255, 255, .14), 0 6px 16px rgba(0, 0, 0, .35)`, the
treatment the family's sites share. The ring SHALL follow the logo's rounded
corners. It is styling on the header image, so it SHALL apply to every server's
logo and to a user-supplied `logo.png` alike.

#### Scenario: The ring is drawn on every server theme

- **WHEN** the active server is Plex, Jellyfin or Emby
- **THEN** the header logo SHALL show the light ring and the drop shadow

#### Scenario: A user-supplied logo gets the ring

- **WHEN** a file is mounted over `/app/web/images/logo.png` and the active
  server is Plex
- **THEN** the header SHALL display that file with the same ring and shadow

#### Scenario: The ring follows the rounded corners

- **WHEN** the header logo is drawn
- **THEN** the ring SHALL trace the logo's rounded corners rather than a
  square box around them
