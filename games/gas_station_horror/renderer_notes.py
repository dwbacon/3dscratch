with sprite("GasStationPenRenderer", x=0, y=0):
    horizon_y = 18
    fog_amount = 2
    light_flicker = 0
    frame_tick = 0

    @custom_block("renderer line %n %n %n %n %s %n", warp=True)
    def renderer_line(x1, y1, x2, y2, color, size):
        pen_up()
        pen_set_color(color)
        pen_set_size(size)
        go_to_xy(x1, y1)
        pen_down()
        go_to_xy(x2, y2)
        pen_up()

    @custom_block("renderer fill rect %n %n %n %n %s %n", warp=True)
    def renderer_fill_rect(x1, y1, x2, y2, color, step):
        pen_set_color(color)
        pen_set_size(step + 1)
        scan_y = y1
        for scan_y in range(y1, y2, step):
            pen_up()
            go_to_xy(x1, scan_y)
            pen_down()
            go_to_xy(x2, scan_y)
            pen_up()

    @custom_block("draw horizon %n", warp=True)
    def draw_horizon(hy):
        renderer_fill_rect(-240, hy, 180, 180, "#07090d", 6)
        renderer_fill_rect(-240, -180, 240, hy, "#101010", 6)
        renderer_line(-240, hy, 240, hy, "#27313b", 3)
        renderer_line(-240, hy - 7, 240, hy - 4, "#090909", 2)

    @custom_block("draw asphalt %n", warp=True)
    def draw_asphalt(hy):
        renderer_fill_rect(-240, -180, 240, hy - 2, "#111111", 8)
        renderer_line(-92, -180, -24, hy - 6, "#1c1c1c", 4)
        renderer_line(102, -180, 28, hy - 6, "#1c1c1c", 4)
        renderer_line(-12, -180, -3, hy - 10, "#2b2920", 3)
        renderer_line(13, -180, 3, hy - 10, "#2b2920", 3)
        renderer_line(-10, -126, -4, -82, "#6b6242", 2)
        renderer_line(10, -128, 4, -84, "#6b6242", 2)
        renderer_line(-7, -60, -3, -37, "#4c4733", 1)
        renderer_line(7, -60, 3, -37, "#4c4733", 1)

    @custom_block("draw canopy %n %n", warp=True)
    def draw_canopy(cx, cy):
        renderer_fill_rect(cx - 168, cy - 16, cx + 168, cy + 20, "#20180f", 5)
        renderer_line(cx - 178, cy + 22, cx + 178, cy + 22, "#7f1919", 4)
        renderer_line(cx - 164, cy - 18, cx + 162, cy - 18, "#5c1111", 4)
        renderer_line(cx - 160, cy - 20, cx - 146, -126, "#151515", 6)
        renderer_line(cx + 150, cy - 20, cx + 138, -126, "#151515", 6)
        renderer_line(cx - 118, cy - 19, cx - 112, -84, "#1e1e1e", 3)
        renderer_line(cx + 108, cy - 19, cx + 102, -84, "#1e1e1e", 3)
        renderer_line(cx - 92, cy - 5, cx - 22, cy - 5, "#a48b54", 5)
        renderer_line(cx + 24, cy - 5, cx + 94, cy - 5, "#8d7544", 5)
        renderer_line(cx - 84, cy - 5, cx - 32, cy - 5, "#e7cf80", 2)
        renderer_line(cx + 34, cy - 5, cx + 84, cy - 5, "#d0ad63", 2)

    @custom_block("draw pump silhouette %n %n %n", warp=True)
    def draw_pump_silhouette(px, py, scale):
        half_w = 12 * scale
        height = 42 * scale
        renderer_fill_rect(px - half_w, py, px + half_w, py + height, "#111111", 4)
        renderer_line(px - half_w, py + height, px + half_w, py + height, "#2d2d2d", 3)
        renderer_fill_rect(px - half_w + 4, py + height - 14, px + half_w - 4, py + height - 5, "#282f31", 2)
        renderer_line(px + half_w, py + height - 12, px + half_w + 16 * scale, py + height - 22, "#050505", 2)
        renderer_line(px + half_w + 16 * scale, py + height - 22, px + half_w + 10 * scale, py + 8, "#050505", 2)
        renderer_line(px - half_w - 3, py - 1, px + half_w + 3, py - 1, "#060606", 3)

    @custom_block("draw shelves and counter %n %n", warp=True)
    def draw_shelves_and_counter(left_x, floor_y):
        renderer_fill_rect(left_x, floor_y + 18, left_x + 112, floor_y + 82, "#13100d", 5)
        renderer_line(left_x, floor_y + 38, left_x + 112, floor_y + 38, "#3d3023", 2)
        renderer_line(left_x, floor_y + 58, left_x + 112, floor_y + 58, "#3d3023", 2)
        renderer_line(left_x + 8, floor_y + 42, left_x + 34, floor_y + 42, "#6a2020", 6)
        renderer_line(left_x + 44, floor_y + 43, left_x + 70, floor_y + 43, "#a58028", 5)
        renderer_line(left_x + 80, floor_y + 42, left_x + 104, floor_y + 42, "#1b4f56", 5)
        renderer_line(left_x + 6, floor_y + 62, left_x + 32, floor_y + 62, "#263e24", 6)
        renderer_line(left_x + 42, floor_y + 63, left_x + 66, floor_y + 63, "#8a2b2b", 5)
        renderer_line(left_x + 78, floor_y + 62, left_x + 104, floor_y + 62, "#594f3a", 5)
        renderer_fill_rect(48, floor_y + 10, 226, floor_y + 48, "#17120f", 5)
        renderer_line(48, floor_y + 49, 226, floor_y + 49, "#423322", 3)
        renderer_line(84, floor_y + 50, 132, floor_y + 58, "#6a5a36", 3)
        renderer_line(160, floor_y + 50, 212, floor_y + 58, "#393128", 3)

    @custom_block("draw station glass %n %n", warp=True)
    def draw_station_glass(x, y):
        renderer_fill_rect(x, y, x + 164, y + 92, "#0d1216", 5)
        renderer_line(x, y + 92, x + 164, y + 92, "#3b2b20", 4)
        renderer_line(x, y, x + 164, y, "#060606", 4)
        renderer_line(x, y, x, y + 92, "#252525", 3)
        renderer_line(x + 164, y, x + 164, y + 92, "#252525", 3)
        renderer_line(x + 52, y + 2, x + 52, y + 90, "#1f2a31", 2)
        renderer_line(x + 106, y + 2, x + 106, y + 90, "#1f2a31", 2)
        renderer_line(x + 9, y + 72, x + 44, y + 72, "#f2d075", 3)
        renderer_line(x + 114, y + 62, x + 150, y + 62, "#a72520", 3)

    @custom_block("draw fog band %n %n %n", warp=True)
    def draw_fog_band(bottom_y, top_y, gap):
        fog_y = bottom_y
        for fog_y in range(bottom_y, top_y, gap):
            renderer_line(-240, fog_y, 240, fog_y + 3, "#252827", 1)
        renderer_line(-218, top_y - 4, -88, top_y + 2, "#313332", 2)
        renderer_line(66, top_y - 8, 216, top_y - 2, "#2b2e2d", 2)

    @custom_block("draw vignette", warp=True)
    def draw_vignette():
        renderer_line(-236, -180, -236, 180, "#000000", 10)
        renderer_line(236, -180, 236, 180, "#000000", 10)
        renderer_line(-240, 176, 240, 176, "#000000", 10)
        renderer_line(-240, -176, 240, -176, "#000000", 10)
        renderer_line(-224, -172, -224, 172, "#050505", 5)
        renderer_line(224, -172, 224, 172, "#050505", 5)
        renderer_line(-230, 162, 230, 162, "#050505", 5)
        renderer_line(-230, -162, 230, -162, "#050505", 5)

    @custom_block("draw flicker overlay %n", warp=True)
    def draw_flicker_overlay(tick):
        light_flicker = tick
        if light_flicker > 3:
            light_flicker = 0
        if light_flicker == 0:
            renderer_line(-94, 96, -24, 96, "#fff1a6", 2)
            renderer_line(32, 96, 91, 96, "#e5bf68", 2)
        if light_flicker == 2:
            renderer_line(-92, 94, -26, 94, "#6f5a31", 2)
            renderer_line(34, 94, 86, 94, "#5e4928", 2)

    @custom_block("render gas station frame %n", warp=True)
    def render_gas_station_frame(tick):
        pen_clear()
        draw_horizon(horizon_y)
        draw_asphalt(horizon_y)
        draw_station_glass(-218, -40)
        draw_shelves_and_counter(-214, -122)
        draw_canopy(0, 102)
        draw_pump_silhouette(-78, -128, 1)
        draw_pump_silhouette(64, -124, 1)
        draw_pump_silhouette(140, -104, 1)
        draw_fog_band(-82, 18, 10)
        draw_flicker_overlay(tick)
        draw_vignette()

    @when_flag_clicked
    def demo_frame():
        hide()
        pen_clear()
        frame_tick = 0
        while True:
            render_gas_station_frame(frame_tick)
            frame_tick += 1
            if frame_tick > 3:
                frame_tick = 0
            wait(0.08)
