with stage(costumes=["assets/backdrop_white.svg"]):
    @when_flag_clicked
    def stage_setup():
        switch_backdrop("backdrop_white")


with sprite("Scratch Unity Engine", costumes=["assets/sprite_default.svg"], x=0, y=0):
    # Modes: 0 title, 1 playable 3D, 2 project maker.
    mode = 0
    frame = 0
    input_lock = 0
    maker_dirty = 1
    flicker = 0
    horror = 0

    map_w = 14
    map_h = 12
    cell_size = 24
    map = []
    lights = []
    props_x = []
    props_z = []
    props_kind = []

    player_x = 7
    player_z = 9.4
    player_angle = 180
    player_pitch = 0
    spawn_x = 7
    spawn_z = 9.4

    cursor_x = 7
    cursor_z = 9
    brush = 1

    columns = 96
    col_step = 5
    fov = 66
    max_ray_steps = 95
    ray_step = 0.105
    horizon = 4

    tile_out = 0
    sample_x = 0
    sample_z = 0
    hit_tile = 0
    hit_dist = 0
    hit_side = 0
    hit_tex = 0

    proj_x = 0
    proj_y = 0
    proj_scale = 0
    proj_visible = 0

    tmp = 0
    tmp2 = 0

    @custom_block("stroke %n %n %n %n", warp=True)
    def stroke(x1, y1, x2, y2):
        go_to_xy(x1, y1)
        pen_down()
        go_to_xy(x2, y2)
        pen_up()

    @custom_block("box %n %n %n %n", warp=True)
    def box(x1, y1, x2, y2):
        stroke(x1, y1, x2, y1)
        stroke(x2, y1, x2, y2)
        stroke(x2, y2, x1, y2)
        stroke(x1, y2, x1, y1)

    @custom_block("filled rect %n %n %n %n %n", warp=True)
    def filled_rect(x1, y1, x2, y2, step):
        if x1 < -240:
            x1 = -240
        if x1 > 240:
            x1 = 240
        if x2 < -240:
            x2 = -240
        if x2 > 240:
            x2 = 240
        if y1 < -180:
            y1 = -180
        if y1 > 180:
            y1 = 180
        if y2 < -180:
            y2 = -180
        if y2 > 180:
            y2 = 180
        if y2 < y1:
            t = y1
            y1 = y2
            y2 = t
        pen_set_size(step + 1)
        for fy in range(math.floor(y1), math.floor(y2) + 1, step):
            stroke(x1, fy, x2, fy)

    @custom_block("set material %n %n %n", warp=True)
    def set_material(mat, stripe, shade):
        if mat == 0:
            pen_set_color("#05060a")
        if mat == 1:
            if shade == 0:
                pen_set_color("#0d1520")
            if shade == 1:
                pen_set_color("#1d2a36")
            if shade == 2:
                pen_set_color("#334155")
            if stripe == 1:
                pen_set_color("#475569")
        if mat == 2:
            if shade == 0:
                pen_set_color("#3b1f24")
            if shade == 1:
                pen_set_color("#7f1d1d")
            if shade == 2:
                pen_set_color("#f97316")
            if stripe == 1:
                pen_set_color("#fecaca")
        if mat == 3:
            if shade == 0:
                pen_set_color("#172554")
            if shade == 1:
                pen_set_color("#2563eb")
            if shade == 2:
                pen_set_color("#93c5fd")
            if stripe == 1:
                pen_set_color("#dbeafe")
        if mat == 4:
            if shade == 0:
                pen_set_color("#052e16")
            if shade == 1:
                pen_set_color("#16a34a")
            if shade == 2:
                pen_set_color("#86efac")
            if stripe == 1:
                pen_set_color("#dcfce7")
        if mat == 5:
            if shade == 0:
                pen_set_color("#292524")
            if shade == 1:
                pen_set_color("#a16207")
            if shade == 2:
                pen_set_color("#facc15")
            if stripe == 1:
                pen_set_color("#fef3c7")
        if mat == 6:
            if shade == 0:
                pen_set_color("#1e1b4b")
            if shade == 1:
                pen_set_color("#7c3aed")
            if shade == 2:
                pen_set_color("#c4b5fd")
            if stripe == 1:
                pen_set_color("#f5d0fe")

    @custom_block("set floor color %n %n", warp=True)
    def set_floor_color(row, kind):
        if kind == 0:
            if row % 2 == 0:
                pen_set_color("#070a10")
            else:
                pen_set_color("#0f172a")
        if kind == 1:
            if row % 2 == 0:
                pen_set_color("#121826")
            else:
                pen_set_color("#1f2937")
        if kind == 2:
            if row % 2 == 0:
                pen_set_color("#262626")
            else:
                pen_set_color("#3f3f46")

    @custom_block("tile at %n %n", warp=True)
    def tile_at(gx, gz):
        tile_out = 1
        if gx >= 0 and gx < map_w and gz >= 0 and gz < map_h:
            tile_out = map[math.floor(gz) * map_w + math.floor(gx)]

    @custom_block("set tile %n %n %n", warp=True)
    def set_tile(gx, gz, value):
        if gx >= 0 and gx < map_w and gz >= 0 and gz < map_h:
            map[math.floor(gz) * map_w + math.floor(gx)] = value

    @custom_block("load gas station demo", warp=True)
    def load_gas_station_demo():
        map.clear()
        lights.clear()
        props_x.clear()
        props_z.clear()
        props_kind.clear()
        for z in range(0, map_h):
            for x in range(0, map_w):
                v = 0
                if x == 0 or z == 0 or x == map_w - 1 or z == map_h - 1:
                    v = 1
                map.append(v)
        # Store shell.
        for x in range(3, 11):
            set_tile(x, 3, 1)
            set_tile(x, 8, 1)
        for z in range(3, 9):
            set_tile(3, z, 1)
            set_tile(10, z, 1)
        set_tile(6, 8, 4)
        set_tile(7, 8, 4)
        set_tile(9, 3, 4)
        set_tile(4, 3, 3)
        set_tile(5, 3, 3)
        # Shelves, counter, freezer, pumps, sign posts.
        set_tile(4, 5, 5)
        set_tile(5, 5, 5)
        set_tile(7, 5, 5)
        set_tile(8, 5, 5)
        set_tile(8, 7, 2)
        set_tile(9, 7, 2)
        set_tile(2, 9, 5)
        set_tile(11, 9, 5)
        set_tile(2, 10, 2)
        set_tile(11, 10, 2)
        set_tile(6, 2, 6)
        set_tile(7, 2, 6)
        lights.append(6)
        lights.append(4)
        lights.append(7)
        lights.append(9)
        lights.append(2)
        lights.append(10)
        props_x.append(2.5)
        props_z.append(9.5)
        props_kind.append(1)
        props_x.append(11.5)
        props_z.append(9.5)
        props_kind.append(1)
        props_x.append(6.5)
        props_z.append(2.5)
        props_kind.append(2)
        props_x.append(8.8)
        props_z.append(6.8)
        props_kind.append(3)
        spawn_x = 7
        spawn_z = 10.4
        player_x = spawn_x
        player_z = spawn_z
        player_angle = 180

    @custom_block("shade from distance %n", warp=True)
    def shade_from_distance(dist):
        tmp = 2
        if dist > 3.2:
            tmp = 1
        if dist > 6.2:
            tmp = 0

    @custom_block("cast ray %n", warp=True)
    def cast_ray(ray_angle):
        hit_tile = 0
        hit_dist = max_ray_steps * ray_step
        hit_side = 0
        hit_tex = 0
        ray_x = sind(ray_angle)
        ray_z = cosd(ray_angle)
        for step_i in range(1, max_ray_steps):
            if hit_tile == 0:
                dist = step_i * ray_step
                sample_x = player_x + ray_x * dist
                sample_z = player_z + ray_z * dist
                tile_at(math.floor(sample_x), math.floor(sample_z))
                if tile_out > 0:
                    open_ok = 0
                    if tile_out == 4:
                        if flicker > 42:
                            open_ok = 1
                    if open_ok == 0:
                        hit_tile = tile_out
                        hit_dist = dist * cosd(ray_angle - player_angle)
                        if abs(sample_x - math.floor(sample_x) - 0.5) > abs(sample_z - math.floor(sample_z) - 0.5):
                            hit_side = 1
                            hit_tex = math.floor(sample_z * 16) % 4
                        else:
                            hit_side = 0
                            hit_tex = math.floor(sample_x * 16) % 4

    @custom_block("draw wall slice %n %n %n %n", warp=True)
    def draw_wall_slice(screen_x, wall_top, wall_bottom, mat):
        if wall_top > 178:
            wall_top = 178
        if wall_bottom < -178:
            wall_bottom = -178
        if wall_top > wall_bottom:
            shade_from_distance(hit_dist)
            stripe = 0
            if hit_tex == 1 or hit_tex == 3:
                stripe = 1
            if hit_side == 1 and tmp > 0:
                tmp -= 1
            set_material(mat, stripe, tmp)
            pen_set_size(col_step + 1)
            stroke(screen_x, wall_bottom, screen_x, wall_top)
            # Thin dirt seams make the texture feel less flat.
            if hit_tex == 0:
                pen_set_color("#020617")
                pen_set_color_param("transparency", 35)
                pen_set_size(1)
                stroke(screen_x - col_step / 2, wall_bottom, screen_x - col_step / 2, wall_top)
                pen_set_color_param("transparency", 0)

    @custom_block("draw sky and floor", warp=True)
    def draw_sky_and_floor():
        pen_set_color("#020617")
        pen_set_size(14)
        for y in range(174, horizon, -14):
            stroke(-240, y, 240, y)
        pen_set_color("#101827")
        pen_set_size(8)
        for y2 in range(horizon, -181, -8):
            row = abs(y2) // 8
            if y2 > -42:
                set_floor_color(row, 1)
            else:
                set_floor_color(row, 2)
            stroke(-240, y2, 240, y2)
        pen_set_color("#172033")
        pen_set_size(3)
        stroke(-240, horizon, 240, horizon)
        if flicker < 22:
            pen_set_color("#fde68a")
            pen_set_color_param("transparency", 42)
            pen_set_size(9)
            stroke(-220, 86, 220, 86)
            pen_set_color_param("transparency", 0)

    @custom_block("project point %n %n", warp=True)
    def project_point(wx, wz):
        dx = wx - player_x
        dz = wz - player_z
        side = dx * cosd(player_angle) - dz * sind(player_angle)
        forward = dx * sind(player_angle) + dz * cosd(player_angle)
        proj_visible = 0
        if forward > 0.15:
            proj_visible = 1
            proj_x = side / forward * 180
            proj_scale = 115 / forward
            proj_y = horizon

    @custom_block("draw billboard %n %n %n", warp=True)
    def draw_billboard(wx, wz, kind):
        project_point(wx, wz)
        if proj_visible == 1:
            if proj_x > -260 and proj_x < 260:
                h = proj_scale
                if h > 180:
                    h = 180
                w = h / 3
                if kind == 1:
                    set_material(2, 0, 2)
                if kind == 2:
                    set_material(5, 1, 2)
                if kind == 3:
                    set_material(3, 1, 2)
                pen_set_size(4)
                for bx in range(math.floor(proj_x - w), math.floor(proj_x + w), 4):
                    stroke(bx, horizon - h / 2, bx, horizon + h / 2)
                pen_set_color("#020617")
                pen_set_size(1)
                box(proj_x - w, horizon - h / 2, proj_x + w, horizon + h / 2)

    @custom_block("draw props", warp=True)
    def draw_props():
        for i in range(0, len(props_x)):
            draw_billboard(props_x[i], props_z[i], props_kind[i])

    @custom_block("draw light fog", warp=True)
    def draw_light_fog():
        pen_set_color("#020617")
        pen_set_color_param("transparency", 32)
        pen_set_size(12)
        box(-238, -178, 238, 178)
        pen_set_color_param("transparency", 48)
        pen_set_size(24)
        box(-220, -160, 220, 160)
        pen_set_color_param("transparency", 0)
        if horror > 0:
            pen_set_color("#ef4444")
            pen_set_size(5)
            box(-230, -170, 230, 170)

    @custom_block("try move %n %n", warp=True)
    def try_move(dx, dz):
        nx = player_x + dx
        nz = player_z + dz
        tile_at(math.floor(nx), math.floor(player_z))
        if tile_out == 0 or tile_out == 4:
            player_x = nx
        tile_at(math.floor(player_x), math.floor(nz))
        if tile_out == 0 or tile_out == 4:
            player_z = nz

    @custom_block("update player", warp=True)
    def update_player():
        speed = 0.065
        if key_pressed("space"):
            speed = 0.105
        if key_pressed("left"):
            player_angle -= 3.2
        if key_pressed("right"):
            player_angle += 3.2
        if key_pressed("up"):
            player_pitch += 1.4
        if key_pressed("down"):
            player_pitch -= 1.4
        if player_pitch > 38:
            player_pitch = 38
        if player_pitch < -38:
            player_pitch = -38
        mx = 0
        mz = 0
        if key_pressed("w"):
            mx += sind(player_angle) * speed
            mz += cosd(player_angle) * speed
        if key_pressed("s"):
            mx -= sind(player_angle) * speed
            mz -= cosd(player_angle) * speed
        if key_pressed("a"):
            mx -= cosd(player_angle) * speed
            mz += sind(player_angle) * speed
        if key_pressed("d"):
            mx += cosd(player_angle) * speed
            mz -= sind(player_angle) * speed
        try_move(mx, mz)

    @custom_block("toggle modes", warp=True)
    def toggle_modes():
        if input_lock > 0:
            input_lock -= 1
        if input_lock == 0:
            if key_pressed("g"):
                if mode == 2:
                    mode = 1
                else:
                    mode = 2
                input_lock = 18
                maker_dirty = 1
            if key_pressed("r"):
                mode = 1
                player_x = spawn_x
                player_z = spawn_z
                player_angle = 180
                input_lock = 18
            if key_pressed("m"):
                load_gas_station_demo()
                mode = 2
                input_lock = 18
                maker_dirty = 1

    @custom_block("update maker", warp=True)
    def update_maker():
        if input_lock > 0:
            input_lock -= 1
        if input_lock == 0:
            if key_pressed("left") and cursor_x > 1:
                cursor_x -= 1
                input_lock = 7
                maker_dirty = 1
            if key_pressed("right") and cursor_x < map_w - 2:
                cursor_x += 1
                input_lock = 7
                maker_dirty = 1
            if key_pressed("up") and cursor_z > 1:
                cursor_z -= 1
                input_lock = 7
                maker_dirty = 1
            if key_pressed("down") and cursor_z < map_h - 2:
                cursor_z += 1
                input_lock = 7
                maker_dirty = 1
            if key_pressed("1"):
                brush = 1
                input_lock = 7
                maker_dirty = 1
            if key_pressed("2"):
                brush = 2
                input_lock = 7
                maker_dirty = 1
            if key_pressed("3"):
                brush = 3
                input_lock = 7
                maker_dirty = 1
            if key_pressed("4"):
                brush = 4
                input_lock = 7
                maker_dirty = 1
            if key_pressed("5"):
                brush = 5
                input_lock = 7
                maker_dirty = 1
            if key_pressed("6"):
                brush = 6
                input_lock = 7
                maker_dirty = 1
            if key_pressed("0"):
                brush = 0
                input_lock = 7
                maker_dirty = 1
            if key_pressed("space"):
                set_tile(cursor_x, cursor_z, brush)
                input_lock = 8
                maker_dirty = 1
            if key_pressed("p"):
                spawn_x = cursor_x + 0.5
                spawn_z = cursor_z + 0.5
                player_x = spawn_x
                player_z = spawn_z
                input_lock = 10
                maker_dirty = 1
            if key_pressed("o"):
                props_x.append(cursor_x + 0.5)
                props_z.append(cursor_z + 0.5)
                props_kind.append(brush)
                input_lock = 10
                maker_dirty = 1

    @custom_block("draw maker tile %n %n %n", warp=True)
    def draw_maker_tile(gx, gz, v):
        sx = -168 + gx * cell_size
        sy = 126 - gz * cell_size
        set_material(v, 0, 2)
        filled_rect(sx, sy - cell_size + 2, sx + cell_size - 2, sy - 2, 5)
        pen_set_color("#020617")
        pen_set_size(1)
        box(sx, sy - cell_size, sx + cell_size, sy)

    @custom_block("draw maker legend", warp=True)
    def draw_maker_legend():
        # Compact icon bar: material swatches plus controls.
        for i in range(0, 7):
            set_material(i, 0, 2)
            filled_rect(-222 + i * 28, -162, -202 + i * 28, -144, 4)
        pen_set_color("#ffffff")
        pen_set_size(1)
        stroke(-20, -152, 222, -152)
        stroke(-20, -162, 222, -162)

    @custom_block("draw maker", warp=True)
    def draw_maker():
        pen_clear()
        pen_set_color("#020617")
        filled_rect(-240, -180, 240, 180, 12)
        for z in range(0, map_h):
            for x in range(0, map_w):
                tile_at(x, z)
                draw_maker_tile(x, z, tile_out)
        sx = -168 + cursor_x * cell_size
        sy = 126 - cursor_z * cell_size
        pen_set_color("#ffffff")
        pen_set_size(3)
        box(sx - 2, sy - cell_size - 2, sx + cell_size + 2, sy + 2)
        pen_set_color("#86efac")
        pen_set_size(2)
        box(-232, -174, 232, -132)
        draw_maker_legend()
        maker_dirty = 0

    @custom_block("draw hud", warp=True)
    def draw_hud():
        pen_set_color("#e2e8f0")
        pen_set_size(1)
        stroke(-7, 0, 7, 0)
        stroke(0, -7, 0, 7)
        pen_set_color("#22c55e")
        pen_set_size(2)
        stroke(-230, -166, -188, -166)
        if mode == 1:
            pen_set_color("#64748b")
            pen_set_size(1)
            box(-236, -176, 236, 176)

    @custom_block("render raycaster", warp=True)
    def render_raycaster():
        pen_clear()
        draw_sky_and_floor()
        horizon = 2 + player_pitch
        for col in range(0, columns):
            sx = -238 + col * col_step
            ra = player_angle - fov / 2 + col * fov / columns
            cast_ray(ra)
            wall_h = 150 / (hit_dist + 0.08)
            if wall_h > 340:
                wall_h = 340
            top = horizon + wall_h / 2
            bottom = horizon - wall_h / 2
            draw_wall_slice(sx, top, bottom, hit_tile)
        draw_props()
        draw_light_fog()
        draw_hud()

    @custom_block("draw title", warp=True)
    def draw_title():
        pen_clear()
        pen_set_color("#030712")
        filled_rect(-240, -180, 240, 180, 10)
        pen_set_color("#ef4444")
        pen_set_size(5)
        box(-210, 42, 210, 112)
        pen_set_color("#f8fafc")
        pen_set_size(2)
        for x in range(-180, 181, 24):
            stroke(x, 96, x + 16, 58)
        pen_set_color("#22c55e")
        pen_set_size(3)
        box(-160, -72, 160, -28)
        pen_set_color("#93c5fd")
        pen_set_size(2)
        box(-160, -126, 160, -92)

    @custom_block("engine tick", warp=True)
    def engine_tick():
        frame += 1
        flicker = random.randint(0, 100)
        if horror > 0:
            horror -= 1
        toggle_modes()
        if mode == 0:
            draw_title()
            if key_pressed("space"):
                mode = 1
                input_lock = 18
            if key_pressed("g"):
                mode = 2
                input_lock = 18
        if mode == 1:
            update_player()
            render_raycaster()
        if mode == 2:
            update_maker()
            if maker_dirty == 1:
                draw_maker()

    @when_flag_clicked
    def run():
        hide()
        pen_up()
        pen_clear()
        load_gas_station_demo()
        mode = 0
        input_lock = 0
        while True:
            engine_tick()
            wait(0.02)
