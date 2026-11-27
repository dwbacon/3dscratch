"""Pen text from the pixel-font sprite sheet (agent D).

The sheet `assets/font.png` (made by make_font.py) is read at compile time:
every glyph becomes a short list of pen segments (horizontal runs, vertical
runs, or a mix: whichever needs the fewest strokes), so drawing a character
costs a handful of strokes and zero runtime image work.

Coordinates: `x, y` is the TOP-LEFT of the text box in stage coordinates
(y up). One font pixel = `size` stage pixels. A line is FONT_LINE * size
tall; capitals are 7 px, descenders reach 10 px below the top.

Scratch compares strings case-insensitively, so `"a" == "A"`. Lowercase is
told apart with the stage backdrops: costume lookup by name is the one
case-sensitive operation (backdrops "a".."z" are declared below).
"""

FONT_CW = 6
FONT_LINE = 12           # line height in font pixels (cell is 10 tall + 2 leading)

_PIX = texture("games/nightshift/assets/font.png")
# ink bits, index g * 60 + y * 6 + x  (g = ASCII - 32)
_B = [1 if _PIX[((g // 16) * 11 + y) * 96 + (g % 16) * 6 + x] == 16777215 else 0
      for g in range(95) for y in range(10) for x in range(6)]
FONT_ADV = [[x for x in range(6) if _PIX[((g // 16) * 11 + 10) * 96 + (g % 16) * 6 + x] == 16711680][0] + 1
            for g in range(95)]
# pixel is part of a vertical run of >= 3
_COV = [1 if _B[g * 60 + y * 6 + x] == 1 and (
            (y >= 2 and _B[g * 60 + (y - 1) * 6 + x] + _B[g * 60 + (y - 2) * 6 + x] == 2)
            or (y >= 1 and y <= 8 and _B[g * 60 + (y - 1) * 6 + x] + _B[g * 60 + (y + 1) * 6 + x] == 2)
            or (y <= 7 and _B[g * 60 + (y + 1) * 6 + x] + _B[g * 60 + (y + 2) * 6 + x] == 2)) else 0
        for g in range(95) for y in range(10) for x in range(6)]
# segments (g, x0, y0, x1, y1)
_SH = [(g, x, y, min([e for e in range(x, 6) if e == 5 or _B[g * 60 + y * 6 + e + 1] == 0]), y)
       for g in range(95) for y in range(10) for x in range(6)
       if _B[g * 60 + y * 6 + x] == 1 and (x == 0 or _B[g * 60 + y * 6 + x - 1] == 0)]
_SV = [(g, x, y, x, min([e for e in range(y, 10) if e == 9 or _B[g * 60 + (e + 1) * 6 + x] == 0]))
       for g in range(95) for x in range(6) for y in range(10)
       if _B[g * 60 + y * 6 + x] == 1 and (y == 0 or _B[g * 60 + (y - 1) * 6 + x] == 0)]
_SM = [s for s in _SV if s[4] - s[2] >= 2] + \
      [s for s in _SH if len([e for e in range(s[1], s[3] + 1) if _COV[s[0] * 60 + s[2] * 6 + e] == 0]) > 0]
_NH = [len([s for s in _SH if s[0] == g]) for g in range(95)]
_NV = [len([s for s in _SV if s[0] == g]) for g in range(95)]
_NM = [len([s for s in _SM if s[0] == g]) for g in range(95)]
_SEGS = [s for g in range(95) for s in (
    [t for t in _SM if t[0] == g] if _NM[g] <= min(_NH[g], _NV[g])
    else ([t for t in _SH if t[0] == g] if _NH[g] <= _NV[g] else [t for t in _SV if t[0] == g]))]
FONT_START = [len([s for s in _SEGS if s[0] < g]) for g in range(96)]
FONT_X0 = [s[1] + 0.5 for s in _SEGS]
FONT_Y0 = [-(s[2] + 0.5) for s in _SEGS]
FONT_X1 = [s[3] + 0.5 for s in _SEGS]
FONT_Y1 = [-(s[4] + 0.5) for s in _SEGS]
# the same segments as pixel rectangles (big sizes fill them with thin strokes)
FONT_L = [s[1] for s in _SEGS]
FONT_R = [s[3] + 1 for s in _SEGS]
FONT_T = [-s[2] for s in _SEGS]
FONT_BT = [-(s[4] + 1) for s in _SEGS]
FONT_VERT = [1 if s[4] > s[2] else 0 for s in _SEGS]
FONT_CHARS = [chr(32 + k) for k in range(95)]
FONT_LOWER_BASE = 4      # backdrop number of "a" (see the stage below)


# Backdrops: 1 black (gameplay), 2 title, 3 ending, 4.. "a".."z" (case test only,
# never shown: font_end() switches back before the frame is drawn).
with stage(backdrops=[
        ("black", "games/nightshift/assets/ui_black.svg"), ("title", "games/nightshift/assets/title.png"), ("ending", "games/nightshift/assets/ending_bg.png"),
        ("a", "games/nightshift/assets/ui_black.svg"), ("b", "games/nightshift/assets/ui_black.svg"), ("c", "games/nightshift/assets/ui_black.svg"),
        ("d", "games/nightshift/assets/ui_black.svg"), ("e", "games/nightshift/assets/ui_black.svg"), ("f", "games/nightshift/assets/ui_black.svg"),
        ("g", "games/nightshift/assets/ui_black.svg"), ("h", "games/nightshift/assets/ui_black.svg"), ("i", "games/nightshift/assets/ui_black.svg"),
        ("j", "games/nightshift/assets/ui_black.svg"), ("k", "games/nightshift/assets/ui_black.svg"), ("l", "games/nightshift/assets/ui_black.svg"),
        ("m", "games/nightshift/assets/ui_black.svg"), ("n", "games/nightshift/assets/ui_black.svg"), ("o", "games/nightshift/assets/ui_black.svg"),
        ("p", "games/nightshift/assets/ui_black.svg"), ("q", "games/nightshift/assets/ui_black.svg"), ("r", "games/nightshift/assets/ui_black.svg"),
        ("s", "games/nightshift/assets/ui_black.svg"), ("t", "games/nightshift/assets/ui_black.svg"), ("u", "games/nightshift/assets/ui_black.svg"),
        ("v", "games/nightshift/assets/ui_black.svg"), ("w", "games/nightshift/assets/ui_black.svg"), ("x", "games/nightshift/assets/ui_black.svg"),
        ("y", "games/nightshift/assets/ui_black.svg"), ("z", "games/nightshift/assets/ui_black.svg")]):
    declare(font_lines=[], font_bg=1, font_shown=-1)


def font_begin():
    global font_bg, font_shown
    font_bg = backdrop_number()
    font_shown = -1


def font_glyph(ch):
    """Glyph index (ASCII - 32) of one character, -1 if not in the font.
    Call between font_begin() and font_end()."""
    global font_shown
    fg_g = FONT_CHARS.index(ch)
    if fg_g >= 33 and fg_g <= 58:
        # a letter: index() matched the capital (case-insensitive); test the case
        if font_shown == fg_g:
            switch_backdrop(font_bg)
            font_shown = -1
        switch_backdrop(ch)
        if backdrop_number() == fg_g - 33 + FONT_LOWER_BASE:
            font_shown = fg_g
            return fg_g + 32
    return fg_g


def font_end():
    global font_shown
    if font_shown != -1:
        switch_backdrop(font_bg)
        font_shown = -1


def draw_text(text, x, y, size, color):
    """Draw `text` with its top-left at (x, y); `size` = stage pixels per font pixel.
    Position and size are snapped to whole stage pixels; each run is a stroke of
    width `size` between pixel centres, so nothing lands between pixels."""
    size = max(1, round(size))
    x = round(x)
    y = round(y)
    if size >= 3:
        draw_text_big(text, x, y, size, color)
        return
    pen_set_color(color)
    pen_set_size(size)
    font_begin()
    for ch in text:
        if ch == " ":
            x += 4 * size
        else:
            dt_g = font_glyph(ch)
            if dt_g >= 0:
                dt_i = FONT_START[dt_g]
                dt_end = FONT_START[dt_g + 1]
                while dt_i < dt_end:
                    go_to_xy(x + FONT_X0[dt_i] * size, y + FONT_Y0[dt_i] * size)
                    pen_down()
                    go_to_xy(x + FONT_X1[dt_i] * size, y + FONT_Y1[dt_i] * size)
                    pen_up()
                    dt_i += 1
                x += FONT_ADV[dt_g] * size
            else:
                x += 4 * size
    font_end()


def draw_text_big(text, x, y, size, color):
    """Large text (size >= 3, integer x/y/size): every pixel run is filled with
    2-px strokes on whole-pixel bands (the last band overlaps for odd sizes),
    so the round pen caps only soften the outer corners by 1 px."""
    dtb_k = math.ceil(size / 2)
    pen_set_color(color)
    pen_set_size(2)
    font_begin()
    for ch in text:
        if ch == " ":
            x += 4 * size
        else:
            dtb_g = font_glyph(ch)
            if dtb_g >= 0:
                dtb_i = FONT_START[dtb_g]
                dtb_end = FONT_START[dtb_g + 1]
                while dtb_i < dtb_end:
                    dtb_l = x + FONT_L[dtb_i] * size
                    dtb_r = x + FONT_R[dtb_i] * size
                    dtb_t = y + FONT_T[dtb_i] * size
                    dtb_b = y + FONT_BT[dtb_i] * size
                    if FONT_VERT[dtb_i]:
                        for j in range(dtb_k):
                            go_to_xy(dtb_l + min(2 * j, size - 2) + 1, dtb_t - 1)
                            pen_down()
                            set_y(dtb_b + 1)
                            pen_up()
                    else:
                        for j in range(dtb_k):
                            go_to_xy(dtb_l + 1, dtb_t - min(2 * j, size - 2) - 1)
                            pen_down()
                            set_x(dtb_r - 1)
                            pen_up()
                    dtb_i += 1
                x += FONT_ADV[dtb_g] * size
            else:
                x += 4 * size
    font_end()


def text_width(text, size):
    """Width in stage pixels of `text` drawn at `size`."""
    tw_w = 0
    font_begin()
    for ch in text:
        if ch == " ":
            tw_w += 4
        else:
            tw_g = font_glyph(ch)
            if tw_g >= 0:
                tw_w += FONT_ADV[tw_g]
            else:
                tw_w += 4
    font_end()
    return (tw_w - 1) * max(1, round(size))


def draw_text_center(text, cx, y, size, color):
    draw_text(text, cx - text_width(text, size) / 2, y, size, color)


def draw_text_right(text, rx, y, size, color):
    draw_text(text, rx - text_width(text, size), y, size, color)


def draw_text_shadow(text, x, y, size, color, shadow):
    """Text with a drop shadow one font pixel down-right (readable over the 3D view)."""
    draw_text(text, x + size, y - size, size, shadow)
    draw_text(text, x, y, size, color)


def draw_text_outline(text, x, y, size, color, outline):
    """Text with a thin 4-way outline plus a drop shadow (titles).
    The outline is thinner than the letter gap so big letters stay apart."""
    dto_o = max(1, math.floor(size / 2.5))
    draw_text(text, x + dto_o, y - 2 * dto_o, size, outline)
    draw_text(text, x - dto_o, y, size, outline)
    draw_text(text, x + dto_o, y, size, outline)
    draw_text(text, x, y + dto_o, size, outline)
    draw_text(text, x, y - dto_o, size, outline)
    draw_text(text, x, y, size, color)


def wrap_text(text, width, size):
    """Word-wrap into the list `font_lines`; returns the number of lines.
    A newline forces a break. `width` in stage pixels."""
    font_lines.clear()
    wt_maxw = (width / size) + 1
    wt_line = ""
    wt_word = ""
    wt_line_w = 0
    wt_word_w = 0
    font_begin()
    for ch in text + " ":
        if ch == " " or ch == "\n":
            if wt_line == "":
                wt_line = wt_word
                wt_line_w = wt_word_w
            elif wt_line_w + 4 + wt_word_w <= wt_maxw:
                wt_line = wt_line + " " + wt_word
                wt_line_w = wt_line_w + 4 + wt_word_w
            else:
                font_lines.append(wt_line)
                wt_line = wt_word
                wt_line_w = wt_word_w
            wt_word = ""
            wt_word_w = 0
            if ch == "\n":
                font_lines.append(wt_line)
                wt_line = ""
                wt_line_w = 0
        else:
            wt_word = wt_word + ch
            wt_g = font_glyph(ch)
            if wt_g >= 0:
                wt_word_w += FONT_ADV[wt_g]
            else:
                wt_word_w += 4
    font_end()
    if wt_line != "":
        font_lines.append(wt_line)
    return len(font_lines)


def draw_lines(x, y, size, color, center):
    """Draw `font_lines` (from wrap_text) top-down; center=1 centers each line on x.
    Returns the y below the last line."""
    for i in range(len(font_lines)):
        if center:
            draw_text_center(font_lines[i], x, y, size, color)
        else:
            draw_text(font_lines[i], x, y, size, color)
        y -= FONT_LINE * size
    return y


def draw_wrapped(text, x, y, width, size, color):
    """Word-wrapped text; returns the y below the last line.
    For long text drawn every frame, prefer wrap_text once + draw_lines."""
    wrap_text(text, width, size)
    return draw_lines(x, y, size, color, 0)
