"""
The `/purchase/edit` item grid fits its card (1 Dec 2026).

Measured in Chrome at 1920px: `.po-ed .line-row` is 989px wide and its tracks
asked for 1067px, so the move/remove buttons sat outside the card, and the HSN
header track (11ch of the header's font, 89px) was narrower than the HSN boxes
(min-width 10ch of the monospace input font, 120px rendered), so the header and
the rows did not line up.

What this file pins:

1. `.line-head` and `.line-row` take ONE track list — the same rule names both
   selectors — and the extra-parts `.xl-head` / `.xl-row` grid takes that same
   list, so the two sections line up column for column.
2. Every track is a fixed px width except the item, which is
   `minmax(<rem>,1fr)`; at its minimum the row plus its eight gaps fits the
   989px card with room to spare. `main` is capped at 1100px, so a 1366px
   screen gives the same 989px card as a 1920px one.
3. The HSN track holds eight monospace digits plus the box's padding and
   border.
"""
import re

import purchase

CARD_PX = 989.0          # .po-ed .line-row width measured at 1920px and 1366px
REM = 16.0
GAP_PX = 0.55 * REM      # .line-row / .xl-row gap
SPARE_PX = 24.0          # "room to spare"


def _rule(css: str, selector_re: str) -> str:
    m = re.search(selector_re + r"\s*\{([^}]*)\}", css)
    assert m, f"no rule for {selector_re!r} in EDIT_FORM_STYLES"
    return m.group(1)


def _tracks(body: str) -> str:
    m = re.search(r"grid-template-columns:\s*([^;]+);", body)
    assert m, "rule has no grid-template-columns"
    return " ".join(m.group(1).split())


def _desktop_css() -> str:
    # Everything before the mobile block.
    return purchase.EDIT_FORM_STYLES.split("@media")[0]


def test_line_head_and_line_row_share_one_track_list():
    css = _desktop_css()
    body = _rule(css, r"\.rp-hsn \.po-ed \.line-row,\s*\.rp-hsn \.po-ed \.line-head")
    assert _tracks(body) == " ".join(purchase.EDIT_GRID_TRACKS.split())
    # No second desktop rule gives either selector its own list.
    assert len(re.findall(r"\.po-ed \.line-(?:row|head)[^{]*\{[^}]*grid-template-columns",
                          css)) == 1


def test_extra_parts_grid_uses_the_same_track_list():
    css = _desktop_css()
    body = _rule(css, r"\.xl-head,\s*\.xl-row")
    assert _tracks(body) == " ".join(purchase.EDIT_GRID_TRACKS.split())


def _min_width(tracks: str) -> float:
    parts = re.findall(r"minmax\([^)]*\)|\S+", tracks)
    total = 0.0
    for p in parts:
        m = re.fullmatch(r"minmax\(([\d.]+)rem,\s*1fr\)", p)
        if m:
            total += float(m.group(1)) * REM
            continue
        m = re.fullmatch(r"([\d.]+)px", p)
        assert m, f"track {p!r} is neither a px width nor the item's minmax"
        total += float(m.group(1))
    return total + GAP_PX * (len(parts) - 1), len(parts)


def test_the_row_fits_the_card_with_room_to_spare():
    width, n = _min_width(purchase.EDIT_GRID_TRACKS)
    assert n == 9
    assert width + SPARE_PX <= CARD_PX, (width, CARD_PX)


def test_the_hsn_track_holds_eight_monospace_digits():
    parts = re.findall(r"minmax\([^)]*\)|\S+", purchase.EDIT_GRID_TRACKS)
    hsn = float(parts[2].removesuffix("px"))
    font = 0.88 * REM                 # quotation.py's input font-size
    digit = 0.61 * font               # widest advance of the mono fallbacks
    pad = 2 * 0.45 * REM + 2 * 1.5    # .po-ed's compact padding + 1.5px border
    assert hsn >= 8 * digit + pad, (hsn, 8 * digit + pad)
    css = purchase.EDIT_FORM_STYLES
    assert "min-width:10ch" not in css   # the box is the track, not wider


def test_the_mobile_rules_are_still_there():
    mobile = purchase.EDIT_FORM_STYLES.split("@media (max-width:640px)")[1]
    assert re.search(r"\.rp-hsn \.po-ed \.line-row,\s*\.rp-hsn \.po-ed \.line-head\s*\{\s*"
                     r"grid-template-columns:1fr 70px 110px;", mobile)
    assert re.search(r"\.xl-row\s*\{\s*grid-template-columns:1fr 70px 90px;", mobile)
