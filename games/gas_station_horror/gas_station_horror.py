with stage(costumes=["assets/backdrop_white.svg"]):
    @when_flag_clicked
    def stage_setup():
        switch_backdrop("backdrop_white")


with sprite("Midnight Gas", costumes=["assets/sprite_default.svg"], x=0, y=0):
    # Game state: 0 title, 1 walking sim.
    game_state = 0
    frame = 0
    flicker = 0
    threat = 0
    hint_timer = 0
    scare_flash = 0
    interact_cooldown = 0

    # Camera and projection.
    cam_x = 0
    cam_y = 74
    cam_z = -470
    cam_yaw = 0
    cam_pitch = -4
    focal = 260
    near_clip = 18
    far_clip = 980
    screen_left = -238
    screen_right = 238
    screen_bottom = -178
    screen_top = 178

    cam_right_x = 1
    cam_right_y = 0
    cam_right_z = 0
    cam_up_x = 0
    cam_up_y = 1
    cam_up_z = 0
    cam_forward_x = 0
    cam_forward_y = 0
    cam_forward_z = 1

    cam_tx = 0
    cam_ty = 0
    cam_tz = 0
    clip_ok = 0
    clip_x1 = 0
    clip_y1 = 0
    clip_z1 = 0
    clip_x2 = 0
    clip_y2 = 0
    clip_z2 = 0
    sx1 = 0
    sy1 = 0
    sx2 = 0
    sy2 = 0

    # Motion.
    step_x = 0
    step_z = 0
    next_x = 0
    next_z = 0
    blocked = 0
    door_hint = 0

    # Doors are world-space hit boxes with animated swing/open values.
    front_door_open = 0
    front_door_target = 0
    office_door_open = 0
    office_door_target = 0
    freezer_door_open = 0
    freezer_door_target = 0
    front_door_hit = 0
    office_door_hit = 0
    freezer_door_hit = 0

    # Scratch-list scratch space for repeated world geometry.
    wall_x1 = []
    wall_z1 = []
    wall_x2 = []
    wall_z2 = []
    wall_h = []
    wall_color = []

    @custom_block("update camera basis", warp=True)
    def update_basis():
        cy = math.cos(cam_yaw)
        sy = math.sin(cam_yaw)
        cp = math.cos(cam_pitch)
        sp = math.sin(cam_pitch)
        cam_forward_x = sy * cp
        cam_forward_y = sp
        cam_forward_z = cy * cp
        cam_right_x = cy
        cam_right_y = 0
        cam_right_z = 0 - sy
        cam_up_x = 0 - sy * sp
        cam_up_y = cp
        cam_up_z = 0 - cy * sp

    @custom_block("to camera %n %n %n", warp=True)
    def to_camera(wx, wy, wz):
        dx = wx - cam_x
        dy = wy - cam_y
        dz = wz - cam_z
        cam_tx = dx * cam_right_x + dy * cam_right_y + dz * cam_right_z
        cam_ty = dx * cam_up_x + dy * cam_up_y + dz * cam_up_z
        cam_tz = dx * cam_forward_x + dy * cam_forward_y + dz * cam_forward_z

    @custom_block("clip camera line %n %n %n %n %n %n", warp=True)
    def clip_camera_line(x1, y1, z1, x2, y2, z2):
        clip_ok = 1
        if z1 <= near_clip and z2 <= near_clip:
            clip_ok = 0
        if z1 >= far_clip and z2 >= far_clip:
            clip_ok = 0
        if clip_ok == 1:
            if z1 <= near_clip or z2 <= near_clip:
                t = (near_clip - z1) / (z2 - z1)
                ix = x1 + (x2 - x1) * t
                iy = y1 + (y2 - y1) * t
                iz = z1 + (z2 - z1) * t
                if z1 <= near_clip:
                    x1 = ix
                    y1 = iy
                    z1 = iz
                else:
                    x2 = ix
                    y2 = iy
                    z2 = iz
            if z1 >= far_clip or z2 >= far_clip:
                t2 = (far_clip - z1) / (z2 - z1)
                ix2 = x1 + (x2 - x1) * t2
                iy2 = y1 + (y2 - y1) * t2
                iz2 = z1 + (z2 - z1) * t2
                if z1 >= far_clip:
                    x1 = ix2
                    y1 = iy2
                    z1 = iz2
                else:
                    x2 = ix2
                    y2 = iy2
                    z2 = iz2
            clip_x1 = x1
            clip_y1 = y1
            clip_z1 = z1
            clip_x2 = x2
            clip_y2 = y2
            clip_z2 = z2

    @custom_block("draw projected line %n %n %n %n %n %n", warp=True)
    def draw_projected_line(x1, y1, z1, x2, y2, z2):
        to_camera(x1, y1, z1)
        ax = cam_tx
        ay = cam_ty
        az = cam_tz
        to_camera(x2, y2, z2)
        bx = cam_tx
        by = cam_ty
        bz = cam_tz
        clip_camera_line(ax, ay, az, bx, by, bz)
        if clip_ok == 1:
            sx1 = clip_x1 / clip_z1 * focal
            sy1 = clip_y1 / clip_z1 * focal
            sx2 = clip_x2 / clip_z2 * focal
            sy2 = clip_y2 / clip_z2 * focal
            if sx1 < screen_left and sx2 < screen_left:
                clip_ok = 0
            if sx1 > screen_right and sx2 > screen_right:
                clip_ok = 0
            if sy1 < screen_bottom and sy2 < screen_bottom:
                clip_ok = 0
            if sy1 > screen_top and sy2 > screen_top:
                clip_ok = 0
            if clip_ok == 1:
                if sx1 < screen_left:
                    sx1 = screen_left
                if sx1 > screen_right:
                    sx1 = screen_right
                if sx2 < screen_left:
                    sx2 = screen_left
                if sx2 > screen_right:
                    sx2 = screen_right
                if sy1 < screen_bottom:
                    sy1 = screen_bottom
                if sy1 > screen_top:
                    sy1 = screen_top
                if sy2 < screen_bottom:
                    sy2 = screen_bottom
                if sy2 > screen_top:
                    sy2 = screen_top
                go_to_xy(sx1, sy1)
                pen_down()
                go_to_xy(sx2, sy2)
                pen_up()

    @custom_block("stroke screen %n %n %n %n", warp=True)
    def stroke_screen(x1, y1, x2, y2):
        go_to_xy(x1, y1)
        pen_down()
        go_to_xy(x2, y2)
        pen_up()

    @custom_block("draw screen box %n %n %n %n", warp=True)
    def draw_screen_box(x1, y1, x2, y2):
        stroke_screen(x1, y1, x2, y1)
        stroke_screen(x2, y1, x2, y2)
        stroke_screen(x2, y2, x1, y2)
        stroke_screen(x1, y2, x1, y1)

    @custom_block("draw world box %n %n %n %n %n %n", warp=True)
    def draw_world_box(cx, by, cz, sx, sy, sz):
        x1 = cx - sx / 2
        x2 = cx + sx / 2
        y1 = by
        y2 = by + sy
        z1 = cz - sz / 2
        z2 = cz + sz / 2
        draw_projected_line(x1, y1, z1, x2, y1, z1)
        draw_projected_line(x2, y1, z1, x2, y1, z2)
        draw_projected_line(x2, y1, z2, x1, y1, z2)
        draw_projected_line(x1, y1, z2, x1, y1, z1)
        draw_projected_line(x1, y2, z1, x2, y2, z1)
        draw_projected_line(x2, y2, z1, x2, y2, z2)
        draw_projected_line(x2, y2, z2, x1, y2, z2)
        draw_projected_line(x1, y2, z2, x1, y2, z1)
        draw_projected_line(x1, y1, z1, x1, y2, z1)
        draw_projected_line(x2, y1, z1, x2, y2, z1)
        draw_projected_line(x2, y1, z2, x2, y2, z2)
        draw_projected_line(x1, y1, z2, x1, y2, z2)

    @custom_block("draw door slab %n %n %n %n %n", warp=True)
    def draw_door_slab(cx, cz, width, height, open_value):
        swing = open_value / 100
        x1 = cx - width / 2
        x2 = cx + width / 2
        z1 = cz
        z2 = cz + 8 + swing * 64
        x2 = x2 + swing * 28
        pen_set_color("#39ff88")
        pen_set_size(2)
        draw_projected_line(x1, 0, z1, x2, 0, z2)
        draw_projected_line(x2, 0, z2, x2, height, z2)
        draw_projected_line(x2, height, z2, x1, height, z1)
        draw_projected_line(x1, height, z1, x1, 0, z1)
        pen_set_color("#fef08a")
        draw_projected_line(x2 - 7, height / 2, z2, x2 - 5, height / 2, z2)

    @custom_block("set world color %n", warp=True)
    def set_world_color(kind):
        if kind == 1:
            pen_set_color("#7dd3fc")
        if kind == 2:
            pen_set_color("#fde047")
        if kind == 3:
            pen_set_color("#fb7185")
        if kind == 4:
            pen_set_color("#c4b5fd")
        if kind == 5:
            pen_set_color("#86efac")
        if kind == 6:
            pen_set_color("#e5e7eb")

    @custom_block("load world lines", warp=True)
    def load_world_lines():
        wall_x1.clear()
        wall_z1.clear()
        wall_x2.clear()
        wall_z2.clear()
        wall_h.clear()
        wall_color.clear()
        # Store outline.
        wall_x1.append(-160)
        wall_z1.append(-120)
        wall_x2.append(160)
        wall_z2.append(-120)
        wall_h.append(105)
        wall_color.append(1)
        wall_x1.append(-160)
        wall_z1.append(180)
        wall_x2.append(160)
        wall_z2.append(180)
        wall_h.append(105)
        wall_color.append(1)
        wall_x1.append(-160)
        wall_z1.append(-120)
        wall_x2.append(-160)
        wall_z2.append(180)
        wall_h.append(105)
        wall_color.append(1)
        wall_x1.append(160)
        wall_z1.append(-120)
        wall_x2.append(160)
        wall_z2.append(180)
        wall_h.append(105)
        wall_color.append(1)
        # Interior shelf aisles, counter, freezer.
        wall_x1.append(-130)
        wall_z1.append(20)
        wall_x2.append(-25)
        wall_z2.append(20)
        wall_h.append(48)
        wall_color.append(5)
        wall_x1.append(-130)
        wall_z1.append(75)
        wall_x2.append(-25)
        wall_z2.append(75)
        wall_h.append(48)
        wall_color.append(5)
        wall_x1.append(38)
        wall_z1.append(15)
        wall_x2.append(125)
        wall_z2.append(15)
        wall_h.append(52)
        wall_color.append(5)
        wall_x1.append(40)
        wall_z1.append(105)
        wall_x2.append(146)
        wall_z2.append(105)
        wall_h.append(50)
        wall_color.append(4)
        wall_x1.append(82)
        wall_z1.append(148)
        wall_x2.append(150)
        wall_z2.append(148)
        wall_h.append(80)
        wall_color.append(6)
        # Exterior pump islands and canopy markers.
        wall_x1.append(-210)
        wall_z1.append(-280)
        wall_x2.append(-155)
        wall_z2.append(-280)
        wall_h.append(65)
        wall_color.append(2)
        wall_x1.append(155)
        wall_z1.append(-280)
        wall_x2.append(210)
        wall_z2.append(-280)
        wall_h.append(65)
        wall_color.append(2)
        wall_x1.append(-220)
        wall_z1.append(-310)
        wall_x2.append(220)
        wall_z2.append(-310)
        wall_h.append(138)
        wall_color.append(3)

    @custom_block("draw world lines", warp=True)
    def draw_world_lines():
        for i in range(0, len(wall_x1)):
            set_world_color(wall_color[i])
            pen_set_size(2)
            draw_projected_line(wall_x1[i], 0, wall_z1[i], wall_x2[i], 0, wall_z2[i])
            draw_projected_line(wall_x1[i], wall_h[i], wall_z1[i], wall_x2[i], wall_h[i], wall_z2[i])
            draw_projected_line(wall_x1[i], 0, wall_z1[i], wall_x1[i], wall_h[i], wall_z1[i])
            draw_projected_line(wall_x2[i], 0, wall_z2[i], wall_x2[i], wall_h[i], wall_z2[i])

    @custom_block("draw ground grid", warp=True)
    def draw_ground_grid():
        pen_set_size(1)
        pen_set_color("#1f2937")
        for gx in range(-360, 361, 40):
            draw_projected_line(gx, 0, -560, gx, 0, 300)
        for gz in range(-560, 301, 40):
            draw_projected_line(-360, 0, gz, 360, 0, gz)
        pen_set_color("#64748b")
        draw_projected_line(-160, 0, -120, 160, 0, -120)
        draw_projected_line(-160, 0, 180, 160, 0, 180)

    @custom_block("draw gas station props", warp=True)
    def draw_gas_station_props():
        pen_set_size(2)
        pen_set_color("#facc15")
        draw_world_box(-183, 0, -275, 34, 58, 22)
        draw_world_box(183, 0, -275, 34, 58, 22)
        pen_set_color("#ef4444")
        draw_world_box(-185, 58, -275, 50, 12, 30)
        draw_world_box(185, 58, -275, 50, 12, 30)
        pen_set_color("#e2e8f0")
        draw_world_box(0, 120, -295, 470, 18, 140)
        pen_set_color("#94a3b8")
        draw_world_box(-206, 0, -300, 10, 132, 10)
        draw_world_box(206, 0, -300, 10, 132, 10)
        draw_world_box(-160, 0, 48, 18, 90, 18)
        draw_world_box(160, 0, 48, 18, 90, 18)
        pen_set_color("#a7f3d0")
        draw_world_box(-85, 0, 52, 72, 42, 22)
        draw_world_box(84, 0, 55, 80, 42, 22)
        pen_set_color("#fca5a5")
        draw_world_box(112, 0, 130, 70, 54, 22)
        pen_set_color("#bae6fd")
        draw_world_box(-72, 0, 174, 116, 72, 10)

    @custom_block("draw doors", warp=True)
    def draw_doors():
        draw_door_slab(0, -121, 62, 92, front_door_open)
        draw_door_slab(72, 178, 48, 86, office_door_open)
        draw_door_slab(-88, 178, 42, 76, freezer_door_open)

    @custom_block("draw fog and vignette", warp=True)
    def draw_fog_and_vignette():
        pen_set_size(6)
        pen_set_color("#020617")
        pen_set_color_param("transparency", 28)
        draw_screen_box(-238, -178, 238, 178)
        pen_set_color_param("transparency", 40)
        draw_screen_box(-226, -166, 226, 166)
        pen_set_color_param("transparency", 0)
        pen_set_size(1)

    @custom_block("draw world sign", warp=True)
    def draw_world_sign():
        pen_set_size(2)
        pen_set_color("#f43f5e")
        draw_projected_line(-72, 108, -126, 72, 108, -126)
        draw_projected_line(-72, 84, -126, 72, 84, -126)
        draw_projected_line(-72, 84, -126, -72, 108, -126)
        draw_projected_line(72, 84, -126, 72, 108, -126)

    @custom_block("glyph m %n %n %n", warp=True)
    def glyph_m(x, y, s):
        stroke_screen(x, y, x, y + s)
        stroke_screen(x, y + s, x + s / 2, y + s / 2)
        stroke_screen(x + s / 2, y + s / 2, x + s, y + s)
        stroke_screen(x + s, y + s, x + s, y)

    @custom_block("glyph i %n %n %n", warp=True)
    def glyph_i(x, y, s):
        stroke_screen(x, y + s, x + s, y + s)
        stroke_screen(x + s / 2, y + s, x + s / 2, y)
        stroke_screen(x, y, x + s, y)

    @custom_block("glyph d %n %n %n", warp=True)
    def glyph_d(x, y, s):
        stroke_screen(x, y, x, y + s)
        stroke_screen(x, y + s, x + s * 0.7, y + s * 0.8)
        stroke_screen(x + s * 0.7, y + s * 0.8, x + s * 0.7, y + s * 0.2)
        stroke_screen(x + s * 0.7, y + s * 0.2, x, y)

    @custom_block("glyph n %n %n %n", warp=True)
    def glyph_n(x, y, s):
        stroke_screen(x, y, x, y + s)
        stroke_screen(x, y + s, x + s, y)
        stroke_screen(x + s, y, x + s, y + s)

    @custom_block("glyph g %n %n %n", warp=True)
    def glyph_g(x, y, s):
        stroke_screen(x + s, y + s, x, y + s)
        stroke_screen(x, y + s, x, y)
        stroke_screen(x, y, x + s, y)
        stroke_screen(x + s, y, x + s, y + s * 0.45)
        stroke_screen(x + s, y + s * 0.45, x + s * 0.55, y + s * 0.45)

    @custom_block("glyph h %n %n %n", warp=True)
    def glyph_h(x, y, s):
        stroke_screen(x, y, x, y + s)
        stroke_screen(x + s, y, x + s, y + s)
        stroke_screen(x, y + s / 2, x + s, y + s / 2)

    @custom_block("glyph t %n %n %n", warp=True)
    def glyph_t(x, y, s):
        stroke_screen(x, y + s, x + s, y + s)
        stroke_screen(x + s / 2, y + s, x + s / 2, y)

    @custom_block("glyph a %n %n %n", warp=True)
    def glyph_a(x, y, s):
        stroke_screen(x, y, x + s / 2, y + s)
        stroke_screen(x + s / 2, y + s, x + s, y)
        stroke_screen(x + s * 0.22, y + s * 0.45, x + s * 0.78, y + s * 0.45)

    @custom_block("glyph s %n %n %n", warp=True)
    def glyph_s(x, y, s):
        stroke_screen(x + s, y + s, x, y + s)
        stroke_screen(x, y + s, x, y + s / 2)
        stroke_screen(x, y + s / 2, x + s, y + s / 2)
        stroke_screen(x + s, y + s / 2, x + s, y)
        stroke_screen(x + s, y, x, y)

    @custom_block("glyph p %n %n %n", warp=True)
    def glyph_p(x, y, s):
        stroke_screen(x, y, x, y + s)
        stroke_screen(x, y + s, x + s, y + s)
        stroke_screen(x + s, y + s, x + s, y + s / 2)
        stroke_screen(x + s, y + s / 2, x, y + s / 2)

    @custom_block("glyph c %n %n %n", warp=True)
    def glyph_c(x, y, s):
        stroke_screen(x + s, y + s, x, y + s)
        stroke_screen(x, y + s, x, y)
        stroke_screen(x, y, x + s, y)

    @custom_block("glyph e %n %n %n", warp=True)
    def glyph_e(x, y, s):
        stroke_screen(x, y, x, y + s)
        stroke_screen(x, y + s, x + s, y + s)
        stroke_screen(x, y + s / 2, x + s * 0.72, y + s / 2)
        stroke_screen(x, y, x + s, y)

    @custom_block("glyph o %n %n %n", warp=True)
    def glyph_o(x, y, s):
        draw_screen_box(x, y, x + s, y + s)

    @custom_block("glyph r %n %n %n", warp=True)
    def glyph_r(x, y, s):
        glyph_p(x, y, s)
        stroke_screen(x + s * 0.45, y + s / 2, x + s, y)

    @custom_block("glyph w %n %n %n", warp=True)
    def glyph_w(x, y, s):
        stroke_screen(x, y + s, x + s * 0.25, y)
        stroke_screen(x + s * 0.25, y, x + s * 0.5, y + s * 0.55)
        stroke_screen(x + s * 0.5, y + s * 0.55, x + s * 0.75, y)
        stroke_screen(x + s * 0.75, y, x + s, y + s)

    @custom_block("glyph v %n %n %n", warp=True)
    def glyph_v(x, y, s):
        stroke_screen(x, y + s, x + s / 2, y)
        stroke_screen(x + s / 2, y, x + s, y + s)

    @custom_block("glyph w controls", warp=True)
    def glyph_w_controls():
        glyph_w(-154, -104, 13)
        glyph_a(-132, -104, 13)
        glyph_s(-110, -104, 13)
        glyph_d(-88, -104, 13)
        glyph_t(-50, -104, 13)
        glyph_o(-30, -104, 13)
        glyph_m(8, -104, 13)
        glyph_o(30, -104, 13)
        glyph_v(52, -104, 13)
        glyph_e(74, -104, 13)
        glyph_e(118, -104, 13)
        glyph_d(140, -104, 13)
        glyph_o(162, -104, 13)
        glyph_o(184, -104, 13)
        glyph_r(206, -104, 13)

    @custom_block("draw title letters", warp=True)
    def draw_title_letters():
        pen_set_size(4)
        pen_set_color("#f8fafc")
        glyph_m(-190, 70, 28)
        glyph_i(-154, 70, 24)
        glyph_d(-122, 70, 28)
        glyph_n(-86, 70, 28)
        glyph_i(-50, 70, 24)
        glyph_g(-18, 70, 28)
        glyph_h(18, 70, 28)
        glyph_t(54, 70, 28)
        pen_set_color("#fb7185")
        glyph_g(-70, 28, 34)
        glyph_a(-28, 28, 34)
        glyph_s(14, 28, 34)

    @custom_block("draw start page", warp=True)
    def draw_start_page():
        pen_clear()
        pen_set_color("#020617")
        pen_set_size(18)
        draw_screen_box(-232, -172, 232, 172)
        pen_set_size(1)
        pen_set_color("#334155")
        for y in range(-140, 141, 28):
            stroke_screen(-210, y, 210, y + math.sin(frame + y) * 8)
        draw_title_letters()
        pen_set_color("#86efac")
        pen_set_size(2)
        glyph_p(-164, -54, 18)
        glyph_r(-138, -54, 18)
        glyph_e(-112, -54, 18)
        glyph_s(-86, -54, 18)
        glyph_s(-60, -54, 18)
        glyph_s(-14, -54, 18)
        glyph_p(12, -54, 18)
        glyph_a(38, -54, 18)
        glyph_c(64, -54, 18)
        glyph_e(90, -54, 18)
        pen_set_color("#cbd5e1")
        pen_set_size(1)
        glyph_w_controls()
        draw_screen_box(-218, -158, 218, 156)

    @custom_block("update doors", warp=True)
    def update_doors():
        if front_door_open < front_door_target:
            front_door_open += 8
        if front_door_open > front_door_target:
            front_door_open -= 8
        if office_door_open < office_door_target:
            office_door_open += 8
        if office_door_open > office_door_target:
            office_door_open -= 8
        if freezer_door_open < freezer_door_target:
            freezer_door_open += 8
        if freezer_door_open > freezer_door_target:
            freezer_door_open -= 8
        if interact_cooldown > 0:
            interact_cooldown -= 1

    @custom_block("update door hitboxes", warp=True)
    def update_door_hitboxes():
        front_door_hit = 0
        office_door_hit = 0
        freezer_door_hit = 0
        door_hint = 0
        if abs(cam_x - 0) < 76 and abs(cam_z - -121) < 80:
            front_door_hit = 1
            door_hint = 1
        if abs(cam_x - 72) < 60 and abs(cam_z - 178) < 70:
            office_door_hit = 1
            door_hint = 1
        if abs(cam_x - -88) < 55 and abs(cam_z - 178) < 70:
            freezer_door_hit = 1
            door_hint = 1

    @custom_block("interact doors", warp=True)
    def interact_doors():
        if interact_cooldown == 0:
            update_door_hitboxes()
            if front_door_hit == 1:
                if front_door_target == 0:
                    front_door_target = 100
                else:
                    front_door_target = 0
                interact_cooldown = 14
            if office_door_hit == 1:
                if office_door_target == 0:
                    office_door_target = 100
                else:
                    office_door_target = 0
                interact_cooldown = 14
            if freezer_door_hit == 1:
                if freezer_door_target == 0:
                    freezer_door_target = 100
                    scare_flash = 12
                    threat += 20
                else:
                    freezer_door_target = 0
                interact_cooldown = 14

    @custom_block("check collision %n %n", warp=True)
    def check_collision(nx, nz):
        blocked = 0
        # Building outer walls, with front doorway exempt while open.
        if nx < -152 or nx > 152:
            if nz > -120 and nz < 178:
                blocked = 1
        if nz > 172:
            if nx > -160 and nx < 160:
                blocked = 1
        if nz < -115:
            if nx > -160 and nx < 160:
                if abs(nx) < 42:
                    if front_door_open < 70:
                        blocked = 1
                else:
                    blocked = 1
        # Store interior furniture.
        if nx > -145 and nx < -20 and nz > 4 and nz < 86:
            blocked = 1
        if nx > 24 and nx < 142 and nz > 0 and nz < 28:
            blocked = 1
        if nx > 72 and nx < 152 and nz > 92 and nz < 152:
            blocked = 1
        # Gas pumps.
        if nx > -225 and nx < -140 and nz > -315 and nz < -250:
            blocked = 1
        if nx > 140 and nx < 225 and nz > -315 and nz < -250:
            blocked = 1

    @custom_block("update player", warp=True)
    def update_player():
        speed = 6
        if key_pressed("left"):
            cam_yaw -= 4
        if key_pressed("right"):
            cam_yaw += 4
        if key_pressed("up"):
            cam_pitch += 1
        if key_pressed("down"):
            cam_pitch -= 1
        if cam_pitch > 12:
            cam_pitch = 12
        if cam_pitch < -18:
            cam_pitch = -18
        step_x = 0
        step_z = 0
        if key_pressed("w"):
            step_x += math.sin(cam_yaw) * speed
            step_z += math.cos(cam_yaw) * speed
        if key_pressed("s"):
            step_x -= math.sin(cam_yaw) * speed * 0.75
            step_z -= math.cos(cam_yaw) * speed * 0.75
        if key_pressed("a"):
            step_x -= math.cos(cam_yaw) * speed * 0.75
            step_z += math.sin(cam_yaw) * speed * 0.75
        if key_pressed("d"):
            step_x += math.cos(cam_yaw) * speed * 0.75
            step_z -= math.sin(cam_yaw) * speed * 0.75
        next_x = cam_x + step_x
        next_z = cam_z + step_z
        check_collision(next_x, cam_z)
        if blocked == 0:
            cam_x = next_x
        check_collision(cam_x, next_z)
        if blocked == 0:
            cam_z = next_z
        if key_pressed("e"):
            interact_doors()
        update_door_hitboxes()

    @custom_block("draw hud", warp=True)
    def draw_hud():
        pen_set_color("#94a3b8")
        pen_set_size(1)
        stroke_screen(-8, 0, 8, 0)
        stroke_screen(0, -8, 0, 8)
        if door_hint == 1:
            pen_set_color("#86efac")
            pen_set_size(2)
            glyph_e(-28, -154, 16)
            glyph_o(-4, -154, 16)
            glyph_p(20, -154, 16)
            glyph_e(44, -154, 16)
            glyph_n(68, -154, 16)
        pen_set_color("#fb7185")
        if threat > 0:
            stroke_screen(-224, 164, -224 + threat * 2, 164)

    @custom_block("update ambience", warp=True)
    def update_ambience():
        frame += 1
        flicker = random.randint(0, 100)
        if threat > 0:
            threat -= 1
        if scare_flash > 0:
            scare_flash -= 1

    @custom_block("render game", warp=True)
    def render_game():
        pen_clear()
        update_basis()
        pen_set_color("#020617")
        pen_set_size(12)
        stroke_screen(-240, 178, 240, 178)
        pen_set_size(2)
        pen_set_color("#0f172a")
        stroke_screen(-240, -18, 240, -18)
        draw_ground_grid()
        draw_world_lines()
        draw_gas_station_props()
        draw_doors()
        draw_world_sign()
        if flicker < 18:
            pen_set_color("#fef3c7")
            pen_set_color_param("transparency", 35)
            pen_set_size(4)
            stroke_screen(-200, 132, 200, 132)
            pen_set_color_param("transparency", 0)
        if scare_flash > 0:
            pen_set_color("#ef4444")
            pen_set_size(14)
            draw_screen_box(-232, -172, 232, 172)
        draw_fog_and_vignette()
        draw_hud()

    @when_flag_clicked
    def run():
        hide()
        pen_up()
        pen_clear()
        load_world_lines()
        game_state = 0
        cam_x = 0
        cam_y = 74
        cam_z = -470
        cam_yaw = 0
        cam_pitch = -4
        front_door_open = 0
        front_door_target = 0
        office_door_open = 0
        office_door_target = 0
        freezer_door_open = 0
        freezer_door_target = 0
        while True:
            update_ambience()
            if game_state == 0:
                draw_start_page()
                if key_pressed("space"):
                    game_state = 1
                    pen_clear()
                    wait(0.12)
            else:
                update_player()
                update_doors()
                render_game()
            wait(0.03)
