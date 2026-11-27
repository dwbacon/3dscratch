with stage(costumes=["assets/backdrop_white.svg"]):
    @when_flag_clicked
    def title_stage_setup():
        switch_backdrop("backdrop_white")


with sprite("TitleNotesUI", costumes=["assets/sprite_default.svg"], x=0, y=0):
    @custom_block("title line %n %n %n %n", warp=True)
    def title_line(x1, y1, x2, y2):
        go_to_xy(x1, y1)
        pen_down()
        go_to_xy(x2, y2)
        pen_up()

    @custom_block("title box %n %n %n %n", warp=True)
    def title_box(left, top, right, bottom):
        title_line(left, top, right, top)
        title_line(right, top, right, bottom)
        title_line(right, bottom, left, bottom)
        title_line(left, bottom, left, top)

    @custom_block("title glyph %s %n %n %n", warp=True)
    def title_glyph(letter, left, top, scale):
        right = left + 14 * scale
        mid = left + 7 * scale
        bottom = top - 22 * scale
        middle = top - 11 * scale

        if letter == "A":
            title_line(left, bottom, mid, top)
            title_line(mid, top, right, bottom)
            title_line(left + 3 * scale, middle, right - 3 * scale, middle)
        if letter == "B":
            title_line(left, top, left, bottom)
            title_line(left, top, right - 3 * scale, top)
            title_line(right - 3 * scale, top, right, middle + 4 * scale)
            title_line(right, middle + 4 * scale, right - 3 * scale, middle)
            title_line(left, middle, right - 3 * scale, middle)
            title_line(right - 3 * scale, middle, right, bottom + 4 * scale)
            title_line(right, bottom + 4 * scale, right - 3 * scale, bottom)
            title_line(right - 3 * scale, bottom, left, bottom)
        if letter == "C":
            title_line(right, top, left, top)
            title_line(left, top, left, bottom)
            title_line(left, bottom, right, bottom)
        if letter == "D":
            title_line(left, top, left, bottom)
            title_line(left, top, right - 4 * scale, top)
            title_line(right - 4 * scale, top, right, middle)
            title_line(right, middle, right - 4 * scale, bottom)
            title_line(right - 4 * scale, bottom, left, bottom)
        if letter == "E":
            title_line(right, top, left, top)
            title_line(left, top, left, bottom)
            title_line(left, middle, right - 2 * scale, middle)
            title_line(left, bottom, right, bottom)
        if letter == "F":
            title_line(left, top, left, bottom)
            title_line(left, top, right, top)
            title_line(left, middle, right - 2 * scale, middle)
        if letter == "G":
            title_line(right, top, left, top)
            title_line(left, top, left, bottom)
            title_line(left, bottom, right, bottom)
            title_line(right, bottom, right, middle)
            title_line(right, middle, mid, middle)
        if letter == "H":
            title_line(left, top, left, bottom)
            title_line(right, top, right, bottom)
            title_line(left, middle, right, middle)
        if letter == "I":
            title_line(left, top, right, top)
            title_line(mid, top, mid, bottom)
            title_line(left, bottom, right, bottom)
        if letter == "K":
            title_line(left, top, left, bottom)
            title_line(left, middle, right, top)
            title_line(left, middle, right, bottom)
        if letter == "L":
            title_line(left, top, left, bottom)
            title_line(left, bottom, right, bottom)
        if letter == "M":
            title_line(left, bottom, left, top)
            title_line(left, top, mid, middle)
            title_line(mid, middle, right, top)
            title_line(right, top, right, bottom)
        if letter == "N":
            title_line(left, bottom, left, top)
            title_line(left, top, right, bottom)
            title_line(right, bottom, right, top)
        if letter == "O":
            title_box(left, top, right, bottom)
        if letter == "P":
            title_line(left, bottom, left, top)
            title_line(left, top, right, top)
            title_line(right, top, right, middle)
            title_line(right, middle, left, middle)
        if letter == "R":
            title_line(left, bottom, left, top)
            title_line(left, top, right, top)
            title_line(right, top, right, middle)
            title_line(right, middle, left, middle)
            title_line(left, middle, right, bottom)
        if letter == "S":
            title_line(right, top, left, top)
            title_line(left, top, left, middle)
            title_line(left, middle, right, middle)
            title_line(right, middle, right, bottom)
            title_line(right, bottom, left, bottom)
        if letter == "T":
            title_line(left, top, right, top)
            title_line(mid, top, mid, bottom)
        if letter == "U":
            title_line(left, top, left, bottom)
            title_line(left, bottom, right, bottom)
            title_line(right, bottom, right, top)
        if letter == "V":
            title_line(left, top, mid, bottom)
            title_line(mid, bottom, right, top)
        if letter == "W":
            title_line(left, top, left + 3 * scale, bottom)
            title_line(left + 3 * scale, bottom, mid, middle)
            title_line(mid, middle, right - 3 * scale, bottom)
            title_line(right - 3 * scale, bottom, right, top)

    @custom_block("title word %s %n %n %n", warp=True)
    def title_word(word_id, x, y, scale):
        step = 18 * scale
        if word_id == "gas":
            title_glyph("G", x, y, scale)
            title_glyph("A", x + step, y, scale)
            title_glyph("S", x + step * 2, y, scale)
        if word_id == "station":
            title_glyph("S", x, y, scale)
            title_glyph("T", x + step, y, scale)
            title_glyph("A", x + step * 2, y, scale)
            title_glyph("T", x + step * 3, y, scale)
            title_glyph("I", x + step * 4, y, scale)
            title_glyph("O", x + step * 5, y, scale)
            title_glyph("N", x + step * 6, y, scale)
        if word_id == "horror":
            title_glyph("H", x, y, scale)
            title_glyph("O", x + step, y, scale)
            title_glyph("R", x + step * 2, y, scale)
            title_glyph("R", x + step * 3, y, scale)
            title_glyph("O", x + step * 4, y, scale)
            title_glyph("R", x + step * 5, y, scale)
        if word_id == "controls":
            title_glyph("C", x, y, scale)
            title_glyph("O", x + step, y, scale)
            title_glyph("N", x + step * 2, y, scale)
            title_glyph("T", x + step * 3, y, scale)
            title_glyph("R", x + step * 4, y, scale)
            title_glyph("O", x + step * 5, y, scale)
            title_glyph("L", x + step * 6, y, scale)
            title_glyph("S", x + step * 7, y, scale)
        if word_id == "wasd":
            title_glyph("W", x, y, scale)
            title_glyph("A", x + step, y, scale)
            title_glyph("S", x + step * 2, y, scale)
            title_glyph("D", x + step * 3, y, scale)
        if word_id == "move":
            title_glyph("M", x, y, scale)
            title_glyph("O", x + step, y, scale)
            title_glyph("V", x + step * 2, y, scale)
            title_glyph("E", x + step * 3, y, scale)
        if word_id == "interact":
            title_glyph("I", x, y, scale)
            title_glyph("N", x + step, y, scale)
            title_glyph("T", x + step * 2, y, scale)
            title_glyph("E", x + step * 3, y, scale)
            title_glyph("R", x + step * 4, y, scale)
            title_glyph("A", x + step * 5, y, scale)
            title_glyph("C", x + step * 6, y, scale)
            title_glyph("T", x + step * 7, y, scale)
        if word_id == "run":
            title_glyph("R", x, y, scale)
            title_glyph("U", x + step, y, scale)
            title_glyph("N", x + step * 2, y, scale)
        if word_id == "shift":
            title_glyph("S", x, y, scale)
            title_glyph("H", x + step, y, scale)
            title_glyph("I", x + step * 2, y, scale)
            title_glyph("F", x + step * 3, y, scale)
            title_glyph("T", x + step * 4, y, scale)
        if word_id == "start":
            title_glyph("S", x, y, scale)
            title_glyph("T", x + step, y, scale)
            title_glyph("A", x + step * 2, y, scale)
            title_glyph("R", x + step * 3, y, scale)
            title_glyph("T", x + step * 4, y, scale)
        if word_id == "back":
            title_glyph("B", x, y, scale)
            title_glyph("A", x + step, y, scale)
            title_glyph("C", x + step * 2, y, scale)
            title_glyph("K", x + step * 3, y, scale)
        if word_id == "press":
            title_glyph("P", x, y, scale)
            title_glyph("R", x + step, y, scale)
            title_glyph("E", x + step * 2, y, scale)
            title_glyph("S", x + step * 3, y, scale)
            title_glyph("S", x + step * 4, y, scale)
        if word_id == "space":
            title_glyph("S", x, y, scale)
            title_glyph("P", x + step, y, scale)
            title_glyph("A", x + step * 2, y, scale)
            title_glyph("C", x + step * 3, y, scale)
            title_glyph("E", x + step * 4, y, scale)

    @custom_block("title noise lines %n", warp=True)
    def title_noise_lines(amount):
        pen_set_size(1)
        pen_set_color("#16423c")
        pen_set_color_param("transparency", 45)
        for _ in range(amount):
            scan_y = random.randint(-170, 170)
            title_line(-235, scan_y, 235, scan_y + random.randint(-2, 2))
        pen_set_color_param("transparency", 0)

    @custom_block("draw title frame", warp=True)
    def draw_title_frame():
        pen_clear()
        pen_set_size(3)
        pen_set_color("#111111")
        title_box(-228, 155, 228, -155)
        title_box(-212, 138, 212, -138)

        pen_set_size(6)
        pen_set_color("#0b6b54")
        title_word("gas", -164, 105, 2)
        title_word("station", -156, 48, 1)
        pen_set_color("#7b1113")
        title_word("horror", -158, -18, 1)

        pen_set_size(2)
        pen_set_color("#0b6b54")
        title_word("press", -118, -88, 1)
        title_word("space", -18, -88, 1)
        title_glyph("C", -94, -122, 1)
        title_word("controls", -58, -122, 1)
        title_noise_lines(random.randint(3, 8))

    @custom_block("draw controls frame", warp=True)
    def draw_controls_frame():
        pen_clear()
        pen_set_size(3)
        pen_set_color("#111111")
        title_box(-228, 155, 228, -155)
        title_box(-198, 120, 198, -138)

        pen_set_size(4)
        pen_set_color("#0b6b54")
        title_word("controls", -136, 104, 1)

        pen_set_size(2)
        pen_set_color("#111111")
        title_word("wasd", -176, 44, 1)
        title_word("move", -48, 44, 1)
        title_glyph("E", -176, 8, 1)
        title_word("interact", -48, 8, 1)
        title_word("shift", -176, -28, 1)
        title_word("run", -48, -28, 1)
        title_word("space", -176, -66, 1)
        title_word("start", -48, -66, 1)
        title_glyph("B", -176, -104, 1)
        title_word("back", -48, -104, 1)

    @custom_block("title start transition", warp=True)
    def title_start_transition():
        for fade_step in range(9):
            pen_clear()
            pen_set_size(6)
            pen_set_color("#7b1113")
            pen_set_color_param("transparency", fade_step * 8)
            title_word("horror", -158 + random.randint(-3, 3), -18 + random.randint(-2, 2), 1)
            pen_set_size(3)
            pen_set_color("#111111")
            title_box(-228 + fade_step * 8, 155 - fade_step * 4, 228 - fade_step * 8, -155 + fade_step * 4)
            title_noise_lines(12 + fade_step)
            wait(0.06)
        pen_clear()
        pen_set_color_param("transparency", 0)
        broadcast("game_start_requested")

    @when_flag_clicked
    def boot_title_notes():
        ui_mode = 0
        title_locked = 0
        hide()
        set_size(5)
        pen_up()
        pen_clear()
        broadcast("show_title_page")

    @when_receive("show_title_page")
    def show_title_page():
        ui_mode = 0
        title_locked = 0
        while ui_mode == 0:
            draw_title_frame()
            wait(0.08)

    @when_receive("show_controls_page")
    def show_controls_page():
        ui_mode = 1
        while ui_mode == 1:
            draw_controls_frame()
            wait(0.12)

    @when_receive("title_begin_start")
    def begin_title_start():
        ui_mode = 2
        title_start_transition()

    @when_key_pressed("space")
    def title_space_start():
        if ui_mode == 0 and title_locked == 0:
            title_locked = 1
            broadcast("title_begin_start")

    @when_key_pressed("c")
    def title_open_controls():
        if ui_mode == 0:
            ui_mode = 1
            broadcast("show_controls_page")

    @when_key_pressed("b")
    def title_back_from_controls():
        if ui_mode == 1:
            ui_mode = 0
            broadcast("show_title_page")
