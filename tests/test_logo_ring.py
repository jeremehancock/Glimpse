"""The header logo is lifted off the header by a light ring and a soft shadow.

The logo's square (#1c1e24) is nearly the header's colour (#242424), so without
the ring its edge disappears. The values are the CLIX site's, so the family's
apps match; a change to them here is a change to the family look, not a tweak.

This pins the source. What it renders as (that the shadow is not clipped by the
header, that the ring traces the rounded corners) was checked in a browser in
all three server themes; CI has no browser.

The ring is styling on the <img>, never on a particular file, which is what
gives a user's mounted `logo.png` the ring too. So the test also refuses any
other rule that sets the header logo's `box-shadow`: a second one, in a media
query or a per-server rule, would take the ring off some widths or themes and
nothing would fail.
"""

import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INDEX = REPO_ROOT / 'web' / 'index.html'

RING = '0 0 0 1px rgba(255, 255, 255, 0.14), 0 6px 16px rgba(0, 0, 0, 0.35)'


def stylesheet() -> str:
    source = INDEX.read_text()
    css = ''.join(re.findall(r'<style[^>]*>(.*?)</style>', source, flags=re.S))
    return re.sub(r'/\*.*?\*/', '', css, flags=re.S)


def rules_for(css: str, selector: str) -> list[str]:
    """The body of every rule whose selector list names `selector`."""
    bodies = []
    for match in re.finditer(r'([^{}]+)\{([^{}]*)\}', css):
        selectors = [s.strip() for s in match.group(1).split(',')]
        if selector in selectors:
            bodies.append(match.group(2))
    return bodies


def declaration(body: str, prop: str) -> str | None:
    match = re.search(rf'(?:^|;|\s){re.escape(prop)}\s*:\s*([^;]+)', body)
    return re.sub(r'\s+', ' ', match.group(1)).strip() if match else None


def test_the_header_logo_wears_the_family_ring():
    rules = rules_for(stylesheet(), '.logo-icon img')
    shadows = [declaration(body, 'box-shadow') for body in rules]
    assert RING in shadows


def test_the_ring_follows_the_rounded_corners():
    rules = rules_for(stylesheet(), '.logo-icon img')
    radii = [declaration(body, 'border-radius') for body in rules]
    assert '20%' in radii


def test_no_other_rule_sets_the_logo_shadow():
    css = stylesheet()
    setters = []
    for match in re.finditer(r'([^{}]+)\{([^{}]*)\}', css):
        if 'logo' in match.group(1) and declaration(match.group(2), 'box-shadow'):
            setters.append(re.sub(r'\s+', ' ', match.group(1)).strip())
    assert setters == ['.logo-icon img']
