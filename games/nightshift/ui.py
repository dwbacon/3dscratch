"""UI: menus, settings, HUD, prompts, subtitles, overlays (agent D).

Everything is drawn with the pen (font.py); there are no speech bubbles and
no UI sprites. Menus use the stage backdrops declared in font.py
("title", "ending"); the pen layer sits above the backdrop.

Frame contract (game.py): ui_update() first, ui_draw() last.
  * menu / settings / ending: ui_draw clears the pen layer itself and draws
    over the backdrop, so render_world can be skipped in those states.
  * playing / paused: ui_draw draws over the 3D view (render_world first).

Public API
  ui_init(), ui_update(), ui_draw()
  ui_notify(text)                       toast (top center, ~3.5 s)
  ui_show_note(title, body) / ui_hide_note()      paper card, "\\n" = paragraph
  ui_show_checkout(items_text, total_text) / ui_hide_checkout()
  ui_fade(target, seconds)              black fade, target 0..100 (100 = black)
  ui_show_ending(title, body)           sets game_state = "ending"
  ui_new_game()                         resets HUD state (called by New Game)
Flags for the integrator (set to 1 by ui, cleared by whoever handles them):
  ui_new_game_requested   New Game chosen (game_state is now "playing")
  ui_retry_requested      "Retry from 1:00 AM" chosen on ending 3
  ui_quit_requested       "Quit to title" chosen in the pause menu
Read-only for others: ui_note_on, ui_checkout_on, ui_fade_a.
Write: ui_debug_text (small line, bottom left, when non-empty).
"""

from font import *

# prompt / HUD palette
UI_WHITE = 0xF2F2EA
UI_AMBER = 0xFFC060
UI_DIM = 0x9AA0AE
UI_RED = 0xE0323A

UI_MAIN_ITEMS = ["New Game", "Settings", "Controls", "Credits"]
UI_PAUSE_ITEMS = ["Resume", "Settings", "Controls", "Quit to title"]
UI_SET_LABELS = ["Look sensitivity", "Master volume", "Music volume", "Subtitles", "Quality", "Back"]
UI_QUALITY_NAMES = ["Low", "Medium", "High"]
UI_CONTROL_KEYS = ["W / S", "A / D", "Left / Right", "Up / Down", "Shift", "C", "Space",
                   "E", "Q", "Click / R", "F", "Esc / P"]
UI_CONTROL_ACTS = ["Walk", "Strafe", "Turn", "Look up / down", "Run (loud)", "Crouch", "Jump",
                   "Interact", "Drop / put away", "Use item / attack", "Flashlight", "Pause"]
UI_CREDITS = ["A night shift on Route 9.", "",
              "Written in Python and compiled to Scratch", "with scratchpy.", "",
              "Renderer  -  Art  -  Audio  -  UI", "NPCs  -  Tasks  -  Story  -  Integration", "",
              "Every pixel of text is drawn with the pen.", "",
              "Thanks for playing. Lock the back door."]


# Translucent pen colors must reach pen_set_color as variables: the compiler
# turns a literal 0xAARRGGBB argument into an opaque "#rrggbb" color
# (dev/compiler_issues/argb_literal.py). Colors passed as function arguments are fine.
with stage():
    declare(ui_col_clear=0x01000000, ui_col_rain=0x60A8B8D0, ui_col_lid=0xF0000000, ui_col_cross=0xB0F2F2EA,
            ui_new_game_requested=0, ui_retry_requested=0, ui_quit_requested=0, ui_debug_text="",
            ui_note_on=0, ui_checkout_on=0, ui_fade_a=0, subtitle_speaker="",
            ui_note_lines=[], ui_co_lines=[], ui_end_lines=[], ui_sub_lines=[], ui_obj_lines=[],
            ui_toast_text=[], ui_toast_age=[], ui_pseg_text=[], ui_pseg_key=[], ui_pseg_w=[])


# ---------------------------------------------------------------- drawing helpers

def ui_argb(alpha, rgb):
    """Pen color with transparency, alpha 0..1 (Scratch treats alpha byte 0 as opaque)."""
    ua_a = round(alpha * 255)
    if ua_a < 1:
        ua_a = 1
    if ua_a >= 255:
        return rgb
    return ua_a * 16777216 + rgb


def ui_bar(x0, x1, y, h, color):
    """Panel from x0 to x1 centred on y, h tall (see ui_panel)."""
    ui_panel(x0, y + h / 2, x1, y - h / 2, color)


def ui_panel(left, top, right, bottom, color):
    """Rectangle from ~4 px horizontal strips that touch without overlapping,
    caps inset by their radius: square-ish corners, even translucency.
    Each pen-down dot is made with an invisible color so it isn't blended twice."""
    up_n = max(1, round((top - bottom) / 4))
    up_s = (top - bottom) / up_n
    pen_set_size(up_s)
    up_y = top - up_s / 2
    for i in range(up_n):
        go_to_xy(left + up_s / 2, up_y)
        pen_set_color(ui_col_clear)
        pen_down()
        pen_set_color(color)
        set_x(right - up_s / 2)
        pen_up()
        up_y -= up_s


def ui_pill(x0, x1, y, h, color):
    """Round-ended bar (slider tracks)."""
    pen_set_size(h)
    go_to_xy(x0 + h / 2, y)
    pen_set_color(ui_col_clear)
    pen_down()
    pen_set_color(color)
    set_x(x1 - h / 2)
    pen_up()


def ui_rect(left, top, right, bottom, color):
    """Opaque filled rectangle (corner radius ~3 px)."""
    pen_set_color(color)
    ur_n = math.ceil((top - bottom) / 6)
    ur_s = (top - bottom) / ur_n
    pen_set_size(ur_s + 0.5)
    ur_y = top - ur_s / 2
    for i in range(ur_n):
        go_to_xy(left + ur_s / 2, ur_y)
        pen_down()
        set_x(right - ur_s / 2)
        pen_up()
        ur_y -= ur_s


def ui_overlay(color):
    """Whole-stage wash in one stroke (a 600 px dot covers 480 x 360)."""
    pen_set_color(color)
    pen_set_size(600)
    go_to_xy(0, 0)
    pen_down()
    pen_up()


def ui_frame(width, color):
    """Stroke along the stage edges; half of `width` falls on screen."""
    pen_set_size(width)
    go_to_xy(-240, 180)
    pen_set_color(ui_col_clear)
    pen_down()
    pen_set_color(color)
    set_x(240)
    set_y(-180)
    set_x(-240)
    set_y(180)
    pen_up()


def ui_vignette(amount, rgb):
    """Darken (or tint) the screen edges, amount 0..1."""
    if amount <= 0:
        return
    uv_c = ui_argb(amount * 0.12, rgb)
    for j in range(8):
        ui_frame(160 - j * 19, uv_c)


def ui_keycap(text, x, y, size):
    """Key-cap with `text`; (x, y) = top-left of the text line. Returns its width."""
    uk_pad = 3 * size
    uk_w = text_width(text, size) + 2 * uk_pad
    ui_rect(x, y, x + uk_w, y - 10 * size, 0x5A5A60)
    ui_rect(x, y + size, x + uk_w, y - 9 * size, 0xE4E2D8)
    draw_text(text, x + uk_pad, y, size, 0x1A1A20)
    return uk_w


def ui_keycap_width(text, size):
    return text_width(text, size) + 6 * size


def ui_rain():
    """Menu atmosphere: falling rain streaks."""
    pen_set_color(ui_col_rain)
    pen_set_size(1)
    for i in range(36):
        uira_x = (i * 97.31) % 500 - 250
        uira_y = 200 - (ui_time * (330 + (i % 5) * 40) + i * 53) % 420
        go_to_xy(uira_x, uira_y)
        pen_down()
        go_to_xy(uira_x - 3, uira_y - 14)
        pen_up()


def ui_set_backdrop(n):
    if backdrop_number() != n:
        switch_backdrop(n)


# ---------------------------------------------------------------- text helpers

def ui_clock_text():
    if an_clock_stuck == 1:          # round3 ANOMALY: every clock reads 2:14
        return "2:14 AM"
    uct_t = 1080 + math.floor(clock)
    uct_h = math.floor(uct_t / 60) % 24
    uct_m = uct_t % 60
    uct_suffix = " AM" if uct_h < 12 else " PM"
    uct_h12 = uct_h % 12
    if uct_h12 == 0:
        uct_h12 = 12
    return str(uct_h12) + (":0" if uct_m < 10 else ":") + str(uct_m) + uct_suffix


def ui_speaker_name(s):
    if s == "sam":
        return "Sam"
    if s == "marla":
        return "Marla (phone)"
    if s == "ray":
        return "Ray"
    if s == "gil":
        return "Gil"
    if s == "cop":
        return "Officer"
    if s == "radio":
        return "Radio"
    if s == "customer":
        return "Customer"
    if s == "karen" or s == "trucker" or s == "nurse" or s == "teen" or s == "kid" or s == "drunk":
        return "Customer"
    if s == "trooper":
        return "Trooper"
    if s == "caller" or s == "phone_robot" or s == "phone_kid" or s == "phone_man" or s == "phone_woman" or s == "phone_old":
        return "Phone"
    return s


def ui_speaker_color(s):
    if s == "sam":
        return 0x9CC8FF
    if s == "marla":
        return 0xFFC060
    if s == "ray":
        return 0xFF5A50
    if s == "gil":
        return 0x8EE08A
    if s == "cop":
        return 0x70A0FF
    if s == "radio":
        return 0xC8A0FF
    return 0xD0D0C8


def ui_copy_note_lines():
    """font_lines -> ui_note_lines (lists can't be passed as arguments)."""
    ui_note_lines.clear()
    for i in range(len(font_lines)):
        ui_note_lines.append(font_lines[i])


def ui_copy_co_lines():
    """font_lines -> ui_co_lines (lists can't be passed as arguments)."""
    ui_co_lines.clear()
    for i in range(len(font_lines)):
        ui_co_lines.append(font_lines[i])


def ui_copy_end_lines():
    """font_lines -> ui_end_lines (lists can't be passed as arguments)."""
    ui_end_lines.clear()
    for i in range(len(font_lines)):
        ui_end_lines.append(font_lines[i])


def ui_copy_obj_lines():
    """font_lines -> ui_obj_lines (lists can't be passed as arguments)."""
    ui_obj_lines.clear()
    for i in range(len(font_lines)):
        ui_obj_lines.append(font_lines[i])


def ui_copy_sub_lines():
    """font_lines -> ui_sub_lines (lists can't be passed as arguments)."""
    ui_sub_lines.clear()
    for i in range(len(font_lines)):
        ui_sub_lines.append(font_lines[i])


# ---------------------------------------------------------------- public API

def ui_init():
    global game_state, ui_sel, ui_page, ui_time, ui_settings_from, ui_last_health
    global ui_h_up, ui_h_down, ui_h_left, ui_h_right, ui_h_ok, ui_h_back, ui_h_pause, ui_h_mouse
    global ui_mx, ui_my, ui_rep_t, ui_menu_music
    game_state = "menu"
    ui_sel = 0
    ui_page = "main"
    ui_settings_from = "menu"
    ui_time = 0
    ui_rep_t = 0
    ui_h_up = 1
    ui_h_down = 1
    ui_h_left = 1
    ui_h_right = 1
    ui_h_ok = 1
    ui_h_back = 1
    ui_h_pause = 1
    ui_h_mouse = 1
    ui_mx = mouse_x()
    ui_my = mouse_y()
    ui_menu_music = 0
    ui_new_game()


def ui_new_game():
    """Reset all HUD/overlay state (fresh run)."""
    global ui_note_on, ui_checkout_on, ui_fade_a, ui_fade_target, ui_fade_rate, ui_dmg_t
    global ui_last_health, ui_sub_cache, ui_sub_who, ui_obj_cache, ui_prompt_cache, ui_prompt_w
    ui_note_on = 0
    ui_checkout_on = 0
    ui_fade_a = 0
    ui_fade_target = 0
    ui_fade_rate = 0
    ui_dmg_t = 0
    ui_last_health = health
    ui_sub_cache = ""
    ui_sub_who = ""
    ui_obj_cache = ""
    ui_prompt_cache = ""
    ui_prompt_w = 0
    ui_sub_lines.clear()
    ui_obj_lines.clear()
    ui_toast_text.clear()
    ui_toast_age.clear()
    ui_pseg_text.clear()
    ui_pseg_key.clear()
    ui_pseg_w.clear()


def ui_notify(text):
    if len(ui_toast_text) >= 4:
        ui_toast_text.pop(0)
        ui_toast_age.pop(0)
    ui_toast_text.append(text)
    ui_toast_age.append(0)


def ui_show_note(title, body):
    global ui_note_on, ui_note_title, ui_insp_art1
    ui_note_title = title
    ui_insp_art1 = 0
    wrap_text(body, 270, 1)
    ui_copy_note_lines()
    ui_note_on = 1
    sfx("ui_click")


def ui_hide_note():
    global ui_note_on
    ui_note_on = 0


# ---- STORY (round 3c): inspect close-up = the note panel + a pen-drawn picture of the thing
def ui_show_inspect(title, body, art_id):
    """art_id: 0 photo, 1 paper, 2 card/badge, 3 poster/flyer, 4 crayon drawing, 5 receipt, 6 box."""
    global ui_insp_art1
    ui_show_note(title, body)
    ui_insp_art1 = art_id + 1


def ui_ink_line(x0, y0, x1, y1, w, color):
    pen_set_color(color)
    pen_set_size(w)
    go_to_xy(x0, y0)
    pen_down()
    go_to_xy(x1, y1)
    pen_up()


def ui_draw_inspect_art():
    """Left of the note panel (x -234..-158): a small close-up of the item."""
    uia_a = ui_insp_art1 - 1
    ui_rect(-231, 54, -157, -50, 0x0C0C10)            # shadow
    if uia_a == 0 or uia_a == 4:
        ui_rect(-234, 58, -160, -46, 0xF2EFE6)        # print border / paper
        if uia_a == 0:
            ui_rect(-228, 52, -166, -20, 0x46505C)    # faded photo: rain-grey sky
            ui_rect(-228, -8, -166, -20, 0x5C5A54)    # asphalt
            ui_rect(-188, 30, -176, -12, 0x5A6A70)    # tall figure (coveralls)
            ui_rect(-186, 38, -178, 30, 0xD8A880)
            ui_rect(-207, 14, -195, -12, 0xF2C318)    # small figure: yellow raincoat
            ui_rect(-205, 20, -197, 13, 0xF2C318)     # hood up
            ui_rect(-219, 24, -213, -12, 0x2E8A4A)    # pump
            draw_text("1985", -228, -30, 1, 0x7A7468)
        else:
            ui_rect(-226, 30, -212, -14, 0x2EA84A)    # green pumps
            ui_rect(-206, 30, -192, -14, 0x2EA84A)
            ui_ink_line(-176, 44, -176, 44, 14, 0xF7D21E)   # sun
            ui_ink_line(-182, 6, -182, -18, 2, 0x303030)    # stick dad
            ui_ink_line(-182, -18, -186, -30, 2, 0x303030)
            ui_ink_line(-182, -18, -178, -30, 2, 0x303030)
            ui_ink_line(-170, -10, -170, -24, 3, 0xF2C318)  # kid in yellow
            ui_ink_line(-170, -24, -172, -32, 2, 0xF2C318)
            ui_ink_line(-176, -6, -172, -12, 2, 0x303030)   # holding hands
            draw_text("DANNY 7", -228, -34, 1, 0xD03020)
    elif uia_a == 1:
        ui_rect(-234, 58, -160, -46, 0xE6E0C8)
        uia_y = 48
        for i in range(9):
            ui_ink_line(-226, uia_y, -168 - (i % 3) * 8, uia_y, 1, 0x7A7468)
            uia_y -= 10
    elif uia_a == 2:
        ui_rect(-232, 34, -162, -22, 0xF4F0E0)
        ui_rect(-232, 34, -162, 22, 0xC0302A)
        ui_rect(-226, 14, -206, -14, 0x8A9098)        # little photo
        ui_ink_line(-200, 8, -168, 8, 1, 0x505050)
        ui_ink_line(-200, 0, -172, 0, 1, 0x505050)
        ui_ink_line(-200, -8, -176, -8, 1, 0x505050)
    elif uia_a == 3:
        ui_rect(-234, 58, -160, -46, 0xF6F6F0)
        ui_rect(-234, 58, -160, 38, 0xC0302A)
        draw_text("HELP", -214, 52, 1, 0xFFFFFF)
        ui_rect(-218, 30, -176, -4, 0x6A7078)
        uia_y = -12
        for i in range(4):
            ui_ink_line(-226, uia_y, -168, uia_y, 1, 0x404040)
            uia_y -= 8
    elif uia_a == 5:
        ui_rect(-214, 58, -180, -46, 0xF4F2EA)
        uia_y = 48
        for i in range(8):
            ui_ink_line(-210, uia_y, -186, uia_y, 1, 0x8A8A84)
            uia_y -= 8
        draw_text("02:14", -212, -16, 1, 0x202020)
        ui_ink_line(-197, 66, -197, 30, 2, 0x606060)  # the spike
    else:
        ui_rect(-234, 30, -160, -46, 0x9A7448)        # box
        ui_rect(-234, 40, -160, 30, 0x7A5A36)         # open flaps
        ui_rect(-218, 44, -204, 30, 0xF2C318)         # (something yellow was here)
        draw_text("DANNY", -222, 8, 1, 0x2A1E12)


def ui_show_checkout(items_text, total_text):
    global ui_checkout_on, ui_co_total
    wrap_text(items_text, 118, 1)
    ui_copy_co_lines()
    ui_co_total = total_text
    ui_checkout_on = 1


def ui_hide_checkout():
    global ui_checkout_on
    ui_checkout_on = 0


def ui_fade(target, seconds):
    """Fade the screen to `target` blackness (0..100) over `seconds`."""
    global ui_fade_target, ui_fade_rate, ui_fade_a
    ui_fade_target = max(0, min(100, target))
    if seconds <= 0:
        ui_fade_a = ui_fade_target
        ui_fade_rate = 0
    else:
        ui_fade_rate = abs(ui_fade_target - ui_fade_a) / seconds


def ui_show_ending(title, body):
    global game_state, ui_end_title, ui_end_size, ui_end_t, ui_sel, ui_note_on, ui_checkout_on
    ui_end_title = title
    ui_end_size = 2
    if wrap_text(body, 440, 2) > 8:
        ui_end_size = 1
        wrap_text(body, 420, 1)
    ui_copy_end_lines()
    ui_end_t = 0
    ui_sel = 0
    ui_note_on = 0
    ui_checkout_on = 0
    game_state = "ending"
    ui_fade(0, 0)


# ---------------------------------------------------------------- input

def ui_read_keys():
    """Edge-detect menu keys into ui_p_* (1 on the frame the key goes down;
    up/down/left/right auto-repeat while held)."""
    global ui_p_up, ui_p_down, ui_p_left, ui_p_right, ui_p_ok, ui_p_back, ui_p_pause, ui_p_click
    global ui_h_up, ui_h_down, ui_h_left, ui_h_right, ui_h_ok, ui_h_back, ui_h_pause, ui_h_mouse
    global ui_rep_t, ui_mouse_moved, ui_mx, ui_my
    urk_k_up = 1 if key_pressed("up arrow") or key_pressed("w") else 0
    urk_k_down = 1 if key_pressed("down arrow") or key_pressed("s") else 0
    urk_k_left = 1 if key_pressed("left arrow") or key_pressed("a") else 0
    urk_k_right = 1 if key_pressed("right arrow") or key_pressed("d") else 0
    urk_k_ok = 1 if key_pressed("enter") or key_pressed("space") else 0
    urk_k_back = 1 if key_pressed("escape") or key_pressed("backspace") else 0
    urk_k_pause = 1 if key_pressed("escape") or key_pressed("p") else 0
    urk_k_mouse = 1 if mouse_down() else 0
    ui_p_up = 1 if urk_k_up == 1 and ui_h_up == 0 else 0
    ui_p_down = 1 if urk_k_down == 1 and ui_h_down == 0 else 0
    ui_p_left = 1 if urk_k_left == 1 and ui_h_left == 0 else 0
    ui_p_right = 1 if urk_k_right == 1 and ui_h_right == 0 else 0
    ui_p_ok = 1 if urk_k_ok == 1 and ui_h_ok == 0 else 0
    ui_p_back = 1 if urk_k_back == 1 and ui_h_back == 0 else 0
    ui_p_pause = 1 if urk_k_pause == 1 and ui_h_pause == 0 else 0
    ui_p_click = 1 if urk_k_mouse == 1 and ui_h_mouse == 0 else 0
    # auto-repeat
    if urk_k_up + urk_k_down + urk_k_left + urk_k_right > 0:
        ui_rep_t += dt
        if ui_rep_t > 0.4:
            ui_rep_t = 0.33
            ui_p_up = urk_k_up
            ui_p_down = urk_k_down
            ui_p_left = urk_k_left
            ui_p_right = urk_k_right
    else:
        ui_rep_t = 0
    ui_h_up = urk_k_up
    ui_h_down = urk_k_down
    ui_h_left = urk_k_left
    ui_h_right = urk_k_right
    ui_h_ok = urk_k_ok
    ui_h_back = urk_k_back
    ui_h_pause = urk_k_pause
    ui_h_mouse = urk_k_mouse
    urk_mx = mouse_x()
    urk_my = mouse_y()
    ui_mouse_moved = 1 if abs(urk_mx - ui_mx) + abs(urk_my - ui_my) > 0.5 else 0
    ui_mx = urk_mx
    ui_my = urk_my


UI_MAIN_CX = -128                # main menu column: the dark left band of title.png


def ui_menu_input(n, y0, dy, half_w):
    """Vertical menu of n items; item i is centred on (ui_menu_cx, y0 - i*dy).
    Updates ui_sel; returns the chosen index or -1."""
    global ui_sel
    umi_old = ui_sel
    if ui_p_up:
        ui_sel = (ui_sel - 1 + n) % n
    if ui_p_down:
        ui_sel = (ui_sel + 1) % n
    umi_hit = -1
    if abs(ui_mx - ui_menu_cx) < half_w:
        umi_k = math.floor((y0 + dy / 2 - ui_my) / dy)
        if umi_k >= 0 and umi_k < n:
            umi_hit = umi_k
    if umi_hit >= 0 and ui_mouse_moved:
        ui_sel = umi_hit
    if ui_sel != umi_old:
        sfx("ui_hover")
    if ui_p_ok or (ui_p_click and umi_hit >= 0 and umi_hit == ui_sel):
        sfx("ui_click")
        return ui_sel
    return -1


def ui_update():
    global game_state, ui_time, ui_fade_a, ui_dmg_t, ui_last_health, ui_page, ui_sel
    global ui_settings_from, ui_new_game_requested, ui_quit_requested, ui_retry_requested
    global ui_end_t, ui_menu_music
    ui_time += dt
    ui_read_keys()
    # fade
    if ui_fade_a < ui_fade_target:
        ui_fade_a = min(ui_fade_target, ui_fade_a + ui_fade_rate * dt)
    elif ui_fade_a > ui_fade_target:
        ui_fade_a = max(ui_fade_target, ui_fade_a - ui_fade_rate * dt)
    if game_state == "menu" or game_state == "settings":
        if ui_menu_music == 0:
            ui_menu_music = 1
            set_music("menu")
    else:
        ui_menu_music = 0

    if game_state == "playing":
        # toasts age, damage flash
        for i in range(len(ui_toast_age)):
            ui_toast_age[i] += dt
        while len(ui_toast_age) > 0 and ui_toast_age[0] > 3.5:
            ui_toast_age.pop(0)
            ui_toast_text.pop(0)
        if health < ui_last_health - 0.5:
            ui_dmg_t = 0.5
        ui_last_health = health
        if ui_dmg_t > 0:
            ui_dmg_t -= dt
        if ui_p_pause:
            if ui_note_on:
                ui_hide_note()
            else:
                game_state = "paused"
                ui_page = "main"
                ui_sel = 0
                sfx("ui_click")
        elif ui_note_on and ui_p_ok:
            ui_hide_note()
    elif game_state == "paused":
        if ui_page == "controls":
            if ui_p_back or ui_p_ok or ui_p_click:
                ui_page = "main"
                sfx("ui_click")
        elif ui_p_pause:
            game_state = "playing"
            sfx("ui_click")
        else:
            uu_c = ui_menu_input(4, 30, 30, 120)
            if uu_c == 0:
                game_state = "playing"
            elif uu_c == 1:
                ui_settings_from = "paused"
                game_state = "settings"
                ui_sel = 0
            elif uu_c == 2:
                ui_page = "controls"
            elif uu_c == 3:
                game_state = "menu"
                ui_page = "main"
                ui_sel = 0
                ui_quit_requested = 1
    elif game_state == "menu":
        if ui_page == "main":
            global ui_menu_cx
            ui_menu_cx = UI_MAIN_CX
            uu_c = ui_menu_input(4, 10, 30, 100)
            ui_menu_cx = 0
            if uu_c == 0:
                ui_new_game()
                ui_new_game_requested = 1
                game_state = "playing"
            elif uu_c == 1:
                ui_settings_from = "menu"
                game_state = "settings"
                ui_sel = 0
            elif uu_c == 2:
                ui_page = "controls"
            elif uu_c == 3:
                ui_page = "credits"
        elif ui_p_back or ui_p_ok or ui_p_click:
            ui_page = "main"
            sfx("ui_click")
    elif game_state == "settings":
        ui_settings_input()
    elif game_state == "ending":
        ui_end_t += dt
        if ui_end_t > 1 + len(ui_end_lines) * 0.6:
            if ending_id == 3 or ending_id == 5:
                uu_c = ui_menu_input(2, -110, 26, 140)
                if uu_c == 0:
                    ui_new_game()
                    ui_retry_requested = 1
                    game_state = "playing"
                elif uu_c == 1:
                    game_state = "menu"
                    ui_page = "main"
                    ui_sel = 0
            elif ui_p_ok or ui_p_click:
                sfx("ui_click")
                game_state = "menu"
                ui_page = "main"
                ui_sel = 0
        elif ui_p_ok or ui_p_click:
            ui_end_t = 1 + len(ui_end_lines) * 0.6     # skip the reveal


def ui_settings_input():
    global game_state, ui_sel, set_sens, set_volume, set_music, set_subs, set_quality, ui_page
    if ui_p_back:
        sfx("ui_click")
        game_state = ui_settings_from
        ui_page = "main"
        ui_sel = 1
        return
    usi_c = ui_menu_input(6, 80, 32, 230)
    usi_d = ui_p_right - ui_p_left
    # mouse on the value column
    if ui_p_click and ui_mx > 10 and ui_sel < 5 and abs(ui_my - (80 - ui_sel * 32)) < 16:
        if ui_sel < 3:
            usi_v = max(0, min(100, round((ui_mx - 30) / 140 * 20) * 5))
            if ui_sel == 0:
                set_sens = usi_v
            elif ui_sel == 1:
                set_volume = usi_v
            else:
                set_music = usi_v
            sfx("ui_hover")
            return
        usi_d = 1
        usi_c = -1
    if usi_c == 5:
        game_state = ui_settings_from
        ui_page = "main"
        ui_sel = 1
        return
    if usi_c == 3 or usi_c == 4:
        usi_d = 1
    if usi_d != 0:
        if ui_sel == 0:
            set_sens = max(0, min(100, set_sens + usi_d * 5))
        elif ui_sel == 1:
            set_volume = max(0, min(100, set_volume + usi_d * 10))
        elif ui_sel == 2:
            set_music = max(0, min(100, set_music + usi_d * 10))
        elif ui_sel == 3:
            set_subs = 1 - set_subs
        elif ui_sel == 4:
            set_quality = (set_quality + usi_d + 3) % 3
        if ui_sel < 5:
            sfx("ui_hover")


# ---------------------------------------------------------------- screens

def ui_draw():
    if game_state == "playing":
        ui_set_backdrop(1)
        ui_draw_hud()
    elif game_state == "paused":
        ui_set_backdrop(1)
        ui_draw_pause()
    elif game_state == "ending":
        ui_set_backdrop(3)
        ui_draw_ending()
    elif game_state == "settings":
        ui_set_backdrop(2)
        ui_draw_settings()
    else:
        ui_set_backdrop(2)
        ui_draw_menu()
    if ui_fade_a > 0.5:
        ui_overlay(ui_argb(ui_fade_a / 100, 0))
    if ui_debug_text != "":
        ud_w = text_width(ui_debug_text, 1)
        ui_bar(-250, -232 + ud_w, -174, 14, 0xA0000000)
        draw_text(ui_debug_text, -236, -170, 1, 0xA8B0C0)


def ui_draw_items(which, n, y0, dy):
    """which: 0 = main menu items (left column), 1 = pause menu items (centred)."""
    udi_cx = UI_MAIN_CX if which == 0 else 0
    for i in range(n):
        udi_y = y0 - i * dy
        udi_text = UI_MAIN_ITEMS[i] if which == 0 else UI_PAUSE_ITEMS[i]
        if i == ui_sel:
            ui_bar(udi_cx - 96, udi_cx + 96, udi_y, 24, 0x38FFB040)
            draw_text_center(udi_text, udi_cx, udi_y + 8, 2, UI_AMBER)
            draw_text(">", udi_cx - 88 + math.floor(sind(ui_time * 360) * 2 + 2), udi_y + 8, 2, UI_AMBER)
            draw_text("<", udi_cx + 76 - math.floor(sind(ui_time * 360) * 2 + 2), udi_y + 8, 2, UI_AMBER)
        else:
            draw_text_center(udi_text, udi_cx, udi_y + 8, 2, 0xB0B8C8)


def ui_draw_title(text, y, size):
    draw_text_outline(text, -text_width(text, size) / 2, y, size, 0xE8E4D8, 0x101018)


def ui_draw_menu():
    pen_clear()
    ui_rain()
    if ui_page == "controls":
        ui_draw_controls()
        return
    if ui_page == "credits":
        ui_draw_title("CREDITS", 160, 4)
        for i in range(len(UI_CREDITS)):
            draw_text_center(UI_CREDITS[i], 0, 100 - i * 16, 1, 0xC8CCD8 if i > 0 else UI_AMBER)
        draw_text_center("Enter / Esc  back", 0, -160, 1, UI_DIM)
        return
    # neon sign with a flicker
    udm_color = UI_RED
    udm_f = (ui_time * 7) % 23
    if udm_f < 0.5 or (udm_f > 1.2 and udm_f < 1.5):
        udm_color = 0x4A1216
    # title in the dark left band, clear of the painted pole sign
    draw_text_outline("LAST", UI_MAIN_CX - text_width("LAST", 5) / 2, 150, 5, udm_color, 0x0C0608)
    draw_text_outline("STOP", UI_MAIN_CX - text_width("STOP", 5) / 2, 104, 5, udm_color, 0x0C0608)
    draw_text_center("a night shift on Route 9", UI_MAIN_CX, 56, 1, UI_DIM)
    ui_draw_items(0, 4, 10, 30)
    draw_text_center("Arrows + Enter  -  mouse works too", UI_MAIN_CX, -150, 1, 0x707888)


def ui_draw_controls():
    ui_draw_title("CONTROLS", 166, 3)
    for i in range(len(UI_CONTROL_KEYS)):
        udc_y = 130 - i * 22
        udc_w = ui_keycap_width(UI_CONTROL_KEYS[i], 1)
        ui_keycap(UI_CONTROL_KEYS[i], -12 - udc_w, udc_y, 1)
        draw_text(UI_CONTROL_ACTS[i], 6, udc_y + 2, 1, 0xD8DCE6)
    draw_text_center("No mouse look: turn with the arrow keys.", 0, -138, 1, UI_AMBER)
    draw_text_center("Enter / Esc  back", 0, -160, 1, UI_DIM)


def ui_draw_settings():
    pen_clear()
    ui_rain()
    ui_draw_title("SETTINGS", 160, 4)
    for i in range(6):
        uds_y = 80 - i * 32
        uds_col = 0xB0B8C8
        if i == ui_sel:
            ui_bar(-215, 215, uds_y, 26, 0x38FFB040)
            uds_col = UI_AMBER
        if i == 5:
            draw_text_center(UI_SET_LABELS[i], 0, uds_y + 8, 2, uds_col)
        else:
            draw_text(UI_SET_LABELS[i], -205, uds_y + 8, 2, uds_col)
        if i < 3:
            uds_v = set_sens
            if i == 1:
                uds_v = set_volume
            elif i == 2:
                uds_v = set_music
            ui_pill(30, 170, uds_y, 6, 0x40485A)
            if uds_v > 0:
                ui_pill(30, 36 + 134 * uds_v / 100, uds_y, 6, uds_col)
            pen_set_color(0xF2F2EA)
            pen_set_size(12)
            go_to_xy(33 + 134 * uds_v / 100, uds_y)
            pen_down()
            pen_up()
            draw_text(str(uds_v), 180, uds_y + 8, 2, uds_col)
        elif i == 3:
            draw_text_center("< On >" if set_subs == 1 else "< Off >", 100, uds_y + 8, 2, uds_col)
        elif i == 4:
            draw_text_center("< " + UI_QUALITY_NAMES[set_quality] + " >", 100, uds_y + 8, 2, uds_col)
    draw_text_center("Up/Down select   Left/Right change   Esc back", 0, -150, 1, UI_DIM)


def ui_draw_pause():
    if ui_page == "controls":
        ui_overlay(0xE0080A10)
        ui_draw_controls()
        return
    ui_overlay(0xA0000000)
    ui_draw_title("PAUSED", 120, 5)
    ui_draw_items(1, 4, 30, 30)
    draw_text_center(ui_clock_text() + "  -  " + objective, 0, -110, 1, UI_DIM)


def ui_draw_ending():
    pen_clear()
    ude_t = ui_end_t
    if ude_t > 0.3:
        ui_draw_title(ui_end_title, 130, 5)
    ude_s = ui_end_size
    ude_y = 60
    for i in range(len(ui_end_lines)):
        if ude_t > 1 + i * 0.6:
            draw_text_center(ui_end_lines[i], 0, ude_y, ude_s, 0xD8D4CC)
        ude_y -= FONT_LINE * ude_s
    if ude_t > 1 + len(ui_end_lines) * 0.6:
        if ending_id == 3 or ending_id == 5:
            ui_draw_choice("Retry from 1:00 AM", 0, -110)
            ui_draw_choice("Quit to title", 1, -136)
        elif (ui_time * 2) % 2 < 1.4:
            draw_text_center("Press Enter", 0, -150, 1, UI_DIM)


def ui_draw_choice(text, i, y):
    if i == ui_sel:
        ui_bar(-140, 140, y, 22, 0x38FFB040)
        draw_text_center(text, 0, y + 7, 2, UI_AMBER)
    else:
        draw_text_center(text, 0, y + 7, 2, 0xB0B8C8)


# ---------------------------------------------------------------- HUD

def ui_draw_hud():
    # round3 CUSTOMERS: full-screen checkout POV (customers.py) under the HUD, choice panel on it
    if cust_pov_on == 1:
        cust_draw_pov()
    if ui_choice_on == 1:
        ui_draw_choice_panel()
    # screen effects first, text on top
    if tiredness > 25:
        ui_draw_tired()
    if health < 50:
        ui_vignette((50 - health) / 50 * (0.75 + 0.25 * sind(ui_time * 400)), 0x8A0000)
    if ui_dmg_t > 0:
        ui_overlay(ui_argb(ui_dmg_t * 0.7, 0xB00000))
    if ui_note_on == 0:
        ui_draw_crosshair()
        if prompt != "":
            ui_draw_prompt()
    ui_draw_objective()
    udh_clock = ui_clock_text()
    udh_w = text_width(udh_clock, 2)
    ui_bar(224 - udh_w, 260, 166, 24, 0x70000000)
    draw_text_shadow(udh_clock, 232 - udh_w, 174, 2, UI_WHITE, 0x101014)
    if len(ui_toast_text) > 0:
        ui_draw_toasts()
    if ui_checkout_on:
        ui_draw_checkout()
    if ui_note_on:
        ui_draw_note()
    if set_subs == 1 and subtitle != "" and subtitle_t > 0:
        ui_draw_subtitle()


def ui_draw_tired():
    udt_k = (tiredness - 25) / 75
    ui_vignette(udt_k * 0.9, 0)
    if tiredness > 60:
        # heavy eyelids: a slow blink every few seconds
        udt_phase = (ui_time * 0.3) % 1
        udt_lid = 0
        if udt_phase > 0.8:
            udt_lid = sind((udt_phase - 0.8) / 0.2 * 180) * (tiredness - 60) / 40 * 150
        udt_lid += (tiredness - 60) / 40 * 18
        pen_set_color(ui_col_lid)
        pen_set_size(udt_lid * 2)
        go_to_xy(-240 - udt_lid, 180)
        pen_down()
        set_x(240 + udt_lid)
        pen_up()
        go_to_xy(-240 - udt_lid, -180)
        pen_down()
        set_x(240 + udt_lid)
        pen_up()


def ui_draw_crosshair():
    if prompt == "":
        pen_set_color(ui_col_cross)
        pen_set_size(3)
        go_to_xy(0, 0)
        pen_down()
        pen_up()
    else:
        pen_set_color(UI_AMBER)
        pen_set_size(2)
        for i in range(4):
            uidrcr_dx = 7 if i % 2 == 0 else 0
            uidrcr_dy = 0 if i % 2 == 0 else 7
            if i >= 2:
                uidrcr_dx = -uidrcr_dx
                uidrcr_dy = -uidrcr_dy
            go_to_xy(uidrcr_dx, uidrcr_dy)
            pen_down()
            go_to_xy(uidrcr_dx * 1.6, uidrcr_dy * 1.6)
            pen_up()
        go_to_xy(0, 0)
        pen_down()
        pen_up()


def ui_layout_prompt():
    """Split `prompt` into text and [key] segments (cached until it changes)."""
    global ui_prompt_cache, ui_prompt_w
    ui_prompt_cache = prompt
    ui_pseg_text.clear()
    ui_pseg_key.clear()
    ui_pseg_w.clear()
    ulp_seg = ""
    for ch in prompt:
        if ch == "[":
            if ulp_seg != "":
                ui_pseg_text.append(ulp_seg)
                ui_pseg_key.append(0)
            ulp_seg = ""
        elif ch == "]":
            ui_pseg_text.append(ulp_seg)
            ui_pseg_key.append(1)
            ulp_seg = ""
        else:
            ulp_seg = ulp_seg + ch
    if ulp_seg != "":
        ui_pseg_text.append(ulp_seg)
        ui_pseg_key.append(0)
    ui_prompt_w = 0
    for i in range(len(ui_pseg_text)):
        if ui_pseg_key[i]:
            ulp_w = ui_keycap_width(ui_pseg_text[i], 2) + 6
        else:
            ulp_w = text_width(ui_pseg_text[i], 2) + 8
        ui_pseg_w.append(ulp_w)
        ui_prompt_w += ulp_w


def ui_draw_prompt():
    if prompt != ui_prompt_cache:
        ui_layout_prompt()
    udp_y = -86
    udp_x = -ui_prompt_w / 2
    ui_bar(udp_x - 12, udp_x + ui_prompt_w + 6, udp_y - 8, 30, 0x90000000)
    for i in range(len(ui_pseg_text)):
        if ui_pseg_key[i]:
            ui_keycap(ui_pseg_text[i], udp_x, udp_y, 2)
        else:
            draw_text(ui_pseg_text[i], udp_x + 2, udp_y - 2, 2, 0x101014)
            draw_text(ui_pseg_text[i], udp_x, udp_y, 2, UI_WHITE)
        udp_x += ui_pseg_w[i]


def ui_draw_objective():
    global ui_obj_cache
    if objective == "":
        return
    if objective != ui_obj_cache:
        ui_obj_cache = objective
        wrap_text(objective, 190, 1)
        ui_copy_obj_lines()
    udo_n = len(ui_obj_lines)
    ui_bar(-238, -30, 166 - udo_n * 6, 30 + udo_n * 12, 0x60000000)
    draw_text("OBJECTIVE", -228, 174, 1, UI_AMBER)
    udo_y = 160
    for i in range(udo_n):
        draw_text_shadow(ui_obj_lines[i], -228, udo_y, 1, UI_WHITE, 0x000000)
        udo_y -= 12


def ui_draw_subtitle():
    global ui_sub_cache, ui_sub_name, ui_sub_color
    if subtitle != ui_sub_cache or subtitle_speaker != ui_sub_who:
        ui_layout_subtitle()
    uidrsu_n = len(ui_sub_lines)
    uidrsu_y = -128 + (uidrsu_n - 1) * 24
    if prompt != "" and ui_note_on == 0:
        uidrsu_y -= 10
    for i in range(uidrsu_n):
        uidrsu_w = text_width(ui_sub_lines[i], 2)
        ui_bar(-uidrsu_w / 2 - 8, uidrsu_w / 2 + 8, uidrsu_y - 8, 24, 0xA0000000)
        draw_text(ui_sub_lines[i], -uidrsu_w / 2, uidrsu_y, 2, UI_WHITE)
        if i == 0 and ui_sub_name != "":
            draw_text(ui_sub_name, -uidrsu_w / 2, uidrsu_y, 2, ui_sub_color)
        uidrsu_y -= 24


def ui_layout_subtitle():
    """Wrap `subtitle` with the speaker's name in front (cached)."""
    global ui_sub_cache, ui_sub_who, ui_sub_name, ui_sub_color
    ui_sub_cache = subtitle
    ui_sub_who = subtitle_speaker
    ui_sub_name = ""
    if subtitle_speaker != "":
        ui_sub_name = ui_speaker_name(subtitle_speaker) + ":"
        ui_sub_color = ui_speaker_color(subtitle_speaker)
        wrap_text(ui_sub_name + " " + subtitle, 440, 2)
    else:
        wrap_text(subtitle, 440, 2)
    ui_copy_sub_lines()


def ui_draw_toasts():
    uidrto_y = 128
    for i in range(len(ui_toast_text)):
        uidrto_w = text_width(ui_toast_text[i], 1)
        ui_bar(-uidrto_w / 2 - 10, uidrto_w / 2 + 10, uidrto_y - 5, 18, 0xB0101418)
        draw_text(ui_toast_text[i], -uidrto_w / 2, uidrto_y, 1, 0xE8E8E0)
        uidrto_y -= 20


def ui_draw_note():
    udn_n = len(ui_note_lines)
    udn_h = 64 + udn_n * 13
    udn_top = udn_h / 2 + 8
    ui_overlay(0x80000000)
    ui_rect(-146, udn_top - 4, 158, udn_top - udn_h - 4, 0x101010)
    ui_rect(-152, udn_top, 152, udn_top - udn_h, 0xEDE6D0)
    # ruled paper
    pen_set_color(0xB8C8E0)
    pen_set_size(1)
    udn_y = udn_top - 40
    for i in range(udn_n):
        go_to_xy(-140, udn_y - 11.5)
        pen_down()
        set_x(140)
        pen_up()
        udn_y -= 13
    draw_text(ui_note_title, -136, udn_top - 12, 2, 0x2A2420)
    udn_y = udn_top - 40
    for i in range(udn_n):
        draw_text(ui_note_lines[i], -136, udn_y, 1, 0x2C2A38)
        udn_y -= 13
    draw_text_right("[Esc] close", 140, udn_top - udn_h + 14, 1, 0x8A8070)
    if ui_insp_art1 > 0:
        ui_draw_inspect_art()                          # STORY: inspect close-up


def ui_draw_checkout():
    uidrch_n = len(ui_co_lines)
    uidrch_top = 112
    uidrch_bottom = uidrch_top - 64 - uidrch_n * 12
    ui_rect(100, uidrch_top, 236, uidrch_bottom, 0x1C2620)
    ui_rect(104, uidrch_top - 4, 232, uidrch_bottom + 4, 0x0A1A10)
    draw_text("REGISTER 01", 112, uidrch_top - 10, 1, 0x4CC070)
    uidrch_y = uidrch_top - 26
    for i in range(uidrch_n):
        draw_text(ui_co_lines[i], 112, uidrch_y, 1, 0x8CF0A8)
        uidrch_y -= 12
    pen_set_color(0x2E6A40)
    pen_set_size(1)
    go_to_xy(110, uidrch_y - 1.5)
    pen_down()
    set_x(226)
    pen_up()
    draw_text("TOTAL", 112, uidrch_y - 8, 1, 0x4CC070)
    draw_text_right(ui_co_total, 226, uidrch_y - 6, 2, 0xB8FFC8)


# ---------------------------------------------------------------- round3 CUSTOMERS (additive)

def cust_draw_pov():
    """Fallback stub: customers.py (imported later) defines the real checkout POV drawing."""
    pass


def ui_show_choice(title, opt_e, opt_q, opt_r):
    """Pen-drawn dialogue choice panel: [1/E] opt_e, [2/Q] opt_q, [3/R] opt_r ("" = no third option).
    The caller reads the keys (customers.py: cust_input) and calls ui_hide_choice()."""
    global ui_choice_on, ui_choice_title, ui_choice_e, ui_choice_q, ui_choice_r
    ui_choice_title = title
    ui_choice_e = opt_e
    ui_choice_q = opt_q
    ui_choice_r = opt_r
    ui_choice_on = 1
    sfx("ui_click")


def ui_hide_choice():
    global ui_choice_on
    ui_choice_on = 0


def ui_draw_choice_panel():
    uchp_n = 3 if ui_choice_r != "" else 2
    uchp_top = -8
    uchp_bot = uchp_top - 30 - uchp_n * 24
    ui_rect(-206, uchp_top + 2, 210, uchp_bot - 2, 0x0A0A0E)
    ui_rect(-208, uchp_top, 208, uchp_bot, 0x24242C)
    draw_text(ui_choice_title, -198, uchp_top - 8, 1, UI_AMBER)
    uchp_y = uchp_top - 26
    for i in range(uchp_n):
        uchp_t = ui_choice_e
        uchp_k = "1/E"
        if i == 1:
            uchp_t = ui_choice_q
            uchp_k = "2/Q"
        elif i == 2:
            uchp_t = ui_choice_r
            uchp_k = "3/R"
        ui_keycap(uchp_k, -198, uchp_y, 1)
        draw_text(uchp_t, -168, uchp_y - 1, 1, UI_WHITE)
        uchp_y -= 24
