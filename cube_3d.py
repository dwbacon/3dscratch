with sprite("Cube", x=0, y=0):
    size = 60
    distance = 240
    scale = 160
    floor_y = -size
    floor_thickness = 8
    face_thickness = 6
    sphere_thickness = 4
    grid_size = 240
    grid_step = floor_thickness
    near_clip = 20
    player_radius = 18
    body_radius = 16
    head_radius = 12
    foot_radius = 7
    gravity = -1.2
    jump_speed = 14
    cam_dist = 120
    cam_height = 40
    cam_eye = 18
    clip_left = -230
    clip_right = 230
    clip_bottom = -170
    clip_top = 170
    base_x = [-size, size, size, -size, -size, size, size, -size]
    base_y = [-size, -size, size, size, -size, -size, size, size]
    base_z = [-size, -size, -size, -size, size, size, size, size]
    cam_xs = [0, 0, 0, 0, 0, 0, 0, 0]
    cam_ys = [0, 0, 0, 0, 0, 0, 0, 0]
    cam_zs = [0, 0, 0, 0, 0, 0, 0, 0]
    proj_x = [0, 0, 0, 0, 0, 0, 0, 0]
    proj_y = [0, 0, 0, 0, 0, 0, 0, 0]
    proj_z = [0, 0, 0, 0, 0, 0, 0, 0]
    edge_a = [1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4]
    edge_b = [2, 3, 4, 1, 6, 7, 8, 5, 5, 6, 7, 8]
    out_x = 0
    out_y = 0
    out_z = 0
    out_cx = 0
    out_cy = 0
    out_cz = 0
    clip_x1 = 0
    clip_y1 = 0
    clip_x2 = 0
    clip_y2 = 0
    clip_ok = 0
    clip3_x1 = 0
    clip3_y1 = 0
    clip3_z1 = 0
    clip3_x2 = 0
    clip3_y2 = 0
    clip3_z2 = 0
    clip3_ok = 0
    cam_dir_x = 0
    cam_dir_z = 1
    cam_right_x = 1
    cam_right_z = 0
    move_yaw = 0
    body_yaw = 0
    prev_move = 0
    cam_goal_x = 0
    cam_goal_y = 0
    cam_goal_z = 0
    cam_hit = 0
    player_yaw = 0
    player_x = 0
    player_y = 0
    player_z = 0
    player_vy = 0
    on_ground = 0
    physics_on = 1
    third_person = 0
    walk_phase = 0

    @custom_block("clip line %n %n %n %n", warp=True)
    def clip_line(x1, y1, x2, y2):
        dx = x2 - x1
        dy = y2 - y1
        t0 = 0
        t1 = 1
        clip_ok = 1

        p = -dx
        q = x1 - clip_left
        if p == 0:
            if q < 0:
                clip_ok = 0
        else:
            r = q / p
            if p < 0:
                if r > t1:
                    clip_ok = 0
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    clip_ok = 0
                if r < t1:
                    t1 = r

        if clip_ok == 1:
            p = dx
            q = clip_right - x1
            if p == 0:
                if q < 0:
                    clip_ok = 0
            else:
                r = q / p
                if p < 0:
                    if r > t1:
                        clip_ok = 0
                    if r > t0:
                        t0 = r
                else:
                    if r < t0:
                        clip_ok = 0
                    if r < t1:
                        t1 = r

        if clip_ok == 1:
            p = -dy
            q = y1 - clip_bottom
            if p == 0:
                if q < 0:
                    clip_ok = 0
            else:
                r = q / p
                if p < 0:
                    if r > t1:
                        clip_ok = 0
                    if r > t0:
                        t0 = r
                else:
                    if r < t0:
                        clip_ok = 0
                    if r < t1:
                        t1 = r

        if clip_ok == 1:
            p = dy
            q = clip_top - y1
            if p == 0:
                if q < 0:
                    clip_ok = 0
            else:
                r = q / p
                if p < 0:
                    if r > t1:
                        clip_ok = 0
                    if r > t0:
                        t0 = r
                else:
                    if r < t0:
                        clip_ok = 0
                    if r < t1:
                        t1 = r

        if clip_ok == 1:
            clip_x1 = x1 + t0 * dx
            clip_y1 = y1 + t0 * dy
            clip_x2 = x1 + t1 * dx
            clip_y2 = y1 + t1 * dy

    @custom_block("clip near %n %n %n %n %n %n", warp=True)
    def clip_near(x1, y1, z1, x2, y2, z2):
        clip3_ok = 1
        z1n = z1 + distance
        z2n = z2 + distance
        if z1n <= near_clip and z2n <= near_clip:
            clip3_ok = 0
        else:
            if z1n <= near_clip or z2n <= near_clip:
                t = (near_clip - z1n) / (z2n - z1n)
                ix = x1 + (x2 - x1) * t
                iy = y1 + (y2 - y1) * t
                iz = z1 + (z2 - z1) * t
                if z1n <= near_clip:
                    x1 = ix
                    y1 = iy
                    z1 = iz
                else:
                    x2 = ix
                    y2 = iy
                    z2 = iz
            clip3_x1 = x1
            clip3_y1 = y1
            clip3_z1 = z1
            clip3_x2 = x2
            clip3_y2 = y2
            clip3_z2 = z2

    @custom_block("clip screen %n %n %n %n", warp=True)
    def clip_screen(x1, y1, x2, y2):
        code1 = 0
        if x1 < clip_left:
            code1 += 1
        if x1 > clip_right:
            code1 += 2
        if y1 < clip_bottom:
            code1 += 4
        if y1 > clip_top:
            code1 += 8

        code2 = 0
        if x2 < clip_left:
            code2 += 1
        if x2 > clip_right:
            code2 += 2
        if y2 < clip_bottom:
            code2 += 4
        if y2 > clip_top:
            code2 += 8

        clip_ok = 1
        done = 0
        i = 1
        for i in range(1, 6):
            if done == 0:
                if code1 == 0 and code2 == 0:
                    done = 1
                else:
                    shared = 0
                    if code1 % 2 == 1 and code2 % 2 == 1:
                        shared = 1
                    if (code1 // 2) % 2 == 1 and (code2 // 2) % 2 == 1:
                        shared = 1
                    if (code1 // 4) % 2 == 1 and (code2 // 4) % 2 == 1:
                        shared = 1
                    if (code1 // 8) % 2 == 1 and (code2 // 8) % 2 == 1:
                        shared = 1

                    if shared == 1:
                        clip_ok = 0
                        done = 1
                    else:
                        code_out = code1
                        if code_out == 0:
                            code_out = code2

                        if (code_out // 8) % 2 == 1:
                            if y2 == y1:
                                clip_ok = 0
                                done = 1
                            else:
                                x = x1 + (x2 - x1) * (clip_top - y1) / (y2 - y1)
                                y = clip_top
                                if code_out == code1:
                                    x1 = x
                                    y1 = y
                                    code1 = 0
                                    if x1 < clip_left:
                                        code1 += 1
                                    if x1 > clip_right:
                                        code1 += 2
                                    if y1 < clip_bottom:
                                        code1 += 4
                                    if y1 > clip_top:
                                        code1 += 8
                                else:
                                    x2 = x
                                    y2 = y
                                    code2 = 0
                                    if x2 < clip_left:
                                        code2 += 1
                                    if x2 > clip_right:
                                        code2 += 2
                                    if y2 < clip_bottom:
                                        code2 += 4
                                    if y2 > clip_top:
                                        code2 += 8
                        elif (code_out // 4) % 2 == 1:
                            if y2 == y1:
                                clip_ok = 0
                                done = 1
                            else:
                                x = x1 + (x2 - x1) * (clip_bottom - y1) / (y2 - y1)
                                y = clip_bottom
                                if code_out == code1:
                                    x1 = x
                                    y1 = y
                                    code1 = 0
                                    if x1 < clip_left:
                                        code1 += 1
                                    if x1 > clip_right:
                                        code1 += 2
                                    if y1 < clip_bottom:
                                        code1 += 4
                                    if y1 > clip_top:
                                        code1 += 8
                                else:
                                    x2 = x
                                    y2 = y
                                    code2 = 0
                                    if x2 < clip_left:
                                        code2 += 1
                                    if x2 > clip_right:
                                        code2 += 2
                                    if y2 < clip_bottom:
                                        code2 += 4
                                    if y2 > clip_top:
                                        code2 += 8
                        elif (code_out // 2) % 2 == 1:
                            if x2 == x1:
                                clip_ok = 0
                                done = 1
                            else:
                                y = y1 + (y2 - y1) * (clip_right - x1) / (x2 - x1)
                                x = clip_right
                                if code_out == code1:
                                    x1 = x
                                    y1 = y
                                    code1 = 0
                                    if x1 < clip_left:
                                        code1 += 1
                                    if x1 > clip_right:
                                        code1 += 2
                                    if y1 < clip_bottom:
                                        code1 += 4
                                    if y1 > clip_top:
                                        code1 += 8
                                else:
                                    x2 = x
                                    y2 = y
                                    code2 = 0
                                    if x2 < clip_left:
                                        code2 += 1
                                    if x2 > clip_right:
                                        code2 += 2
                                    if y2 < clip_bottom:
                                        code2 += 4
                                    if y2 > clip_top:
                                        code2 += 8
                        else:
                            if x2 == x1:
                                clip_ok = 0
                                done = 1
                            else:
                                y = y1 + (y2 - y1) * (clip_left - x1) / (x2 - x1)
                                x = clip_left
                                if code_out == code1:
                                    x1 = x
                                    y1 = y
                                    code1 = 0
                                    if x1 < clip_left:
                                        code1 += 1
                                    if x1 > clip_right:
                                        code1 += 2
                                    if y1 < clip_bottom:
                                        code1 += 4
                                    if y1 > clip_top:
                                        code1 += 8
                                else:
                                    x2 = x
                                    y2 = y
                                    code2 = 0
                                    if x2 < clip_left:
                                        code2 += 1
                                    if x2 > clip_right:
                                        code2 += 2
                                    if y2 < clip_bottom:
                                        code2 += 4
                                    if y2 > clip_top:
                                        code2 += 8

        if clip_ok == 1 and code1 == 0 and code2 == 0:
            clip_x1 = x1
            clip_y1 = y1
            clip_x2 = x2
            clip_y2 = y2
        else:
            clip_ok = 0

    @custom_block("draw circle %n %n %n", warp=True)
    def draw_circle(cx, cy, r):
        steps = int((6.28 * r) / (sphere_thickness * 1.2))
        if steps < 6:
            steps = 6
        px = cx + r
        py = cy
        i = 1
        for i in range(1, steps + 1):
            ang = i * 360 / steps
            x = cx + r * math.cos(ang)
            y = cy + r * math.sin(ang)
            clip_screen(px, py, x, y)
            if clip_ok == 1:
                go_to_xy(clip_x1, clip_y1)
                pen_down()
                go_to_xy(clip_x2, clip_y2)
                pen_up()
            px = x
            py = y

    @custom_block("update camera", warp=True)
    def update_camera():
        if third_person == 1:
            cam_goal_x = player_x - cam_dir_x * cam_dist
            cam_goal_z = player_z - cam_dir_z * cam_dist
            cam_goal_y = player_y + cam_height
        else:
            cam_goal_x = player_x
            cam_goal_z = player_z
            cam_goal_y = player_y + cam_eye

        cam_hit = 1
        if third_person == 1:
            eye_x = player_x
            eye_y = player_y + cam_eye
            eye_z = player_z
            dx = cam_goal_x - eye_x
            dy = cam_goal_y - eye_y
            dz = cam_goal_z - eye_z
            tmin = 0
            tmax = 1

            if dx == 0:
                if eye_x < -size or eye_x > size:
                    cam_hit = 0
            else:
                t1 = (-size - eye_x) / dx
                t2 = (size - eye_x) / dx
                if t1 > t2:
                    temp = t1
                    t1 = t2
                    t2 = temp
                if t1 > tmin:
                    tmin = t1
                if t2 < tmax:
                    tmax = t2
                if tmin > tmax:
                    cam_hit = 0

            if cam_hit == 1:
                if dy == 0:
                    if eye_y < -size or eye_y > size:
                        cam_hit = 0
                else:
                    t1 = (-size - eye_y) / dy
                    t2 = (size - eye_y) / dy
                    if t1 > t2:
                        temp = t1
                        t1 = t2
                        t2 = temp
                    if t1 > tmin:
                        tmin = t1
                    if t2 < tmax:
                        tmax = t2
                    if tmin > tmax:
                        cam_hit = 0

            if cam_hit == 1:
                if dz == 0:
                    if eye_z < -size or eye_z > size:
                        cam_hit = 0
                else:
                    t1 = (-size - eye_z) / dz
                    t2 = (size - eye_z) / dz
                    if t1 > t2:
                        temp = t1
                        t1 = t2
                        t2 = temp
                    if t1 > tmin:
                        tmin = t1
                    if t2 < tmax:
                        tmax = t2
                    if tmin > tmax:
                        cam_hit = 0

            if cam_hit == 1 and tmin >= 0 and tmin <= 1:
                cam_hit = 1
            else:
                cam_hit = 0

            if cam_hit == 1:
                buffer = 0.05
                cam_x = eye_x + dx * (tmin - buffer)
                cam_y = eye_y + dy * (tmin - buffer)
                cam_z = eye_z + dz * (tmin - buffer)
            else:
                cam_x = cam_goal_x
                cam_y = cam_goal_y
                cam_z = cam_goal_z
        else:
            cam_x = cam_goal_x
            cam_y = cam_goal_y
            cam_z = cam_goal_z

    @custom_block("update view", warp=True)
    def update_view():
        cam_dir_x = math.sin(cam_yaw)
        cam_dir_z = math.cos(cam_yaw)
        cam_right_x = cam_dir_z
        cam_right_z = -cam_dir_x

    @custom_block("draw face 3d %n %n %n %n %n %n %n %n %n %n %n %n", warp=True)
    def draw_face_3d(x1, y1, z1, x2, y2, z2, x3, y3, z3, x4, y4, z4):
        step_size = face_thickness * 0.9
        mid_z = (z1 + z2 + z3 + z4) / 4
        denom = mid_z + distance
        if denom < near_clip:
            denom = near_clip
        factor_mid = scale / denom
        len1 = math.sqrt((x2 - x1) * (x2 - x1) + (y2 - y1) * (y2 - y1)) * factor_mid
        len2 = math.sqrt((x3 - x4) * (x3 - x4) + (y3 - y4) * (y3 - y4)) * factor_mid
        span = len1
        if len2 > span:
            span = len2
        steps = int(span / step_size)
        if steps < 1:
            steps = 1
        t = 1
        for t in range(1, steps + 1):
            ax = x1 + (x2 - x1) * t / steps
            ay = y1 + (y2 - y1) * t / steps
            az = z1 + (z2 - z1) * t / steps
            bx = x4 + (x3 - x4) * t / steps
            by = y4 + (y3 - y4) * t / steps
            bz = z4 + (z3 - z4) * t / steps
            clip_near(ax, ay, az, bx, by, bz)
            if clip3_ok == 1:
                den1 = clip3_z1 + distance
                den2 = clip3_z2 + distance
                if den1 < near_clip:
                    den1 = near_clip
                if den2 < near_clip:
                    den2 = near_clip
                factor = scale / den1
                sx1 = clip3_x1 * factor
                sy1 = clip3_y1 * factor
                factor = scale / den2
                sx2 = clip3_x2 * factor
                sy2 = clip3_y2 * factor
                clip_screen(sx1, sy1, sx2, sy2)
                if clip_ok == 1:
                    go_to_xy(clip_x1, clip_y1)
                    pen_down()
                    go_to_xy(clip_x2, clip_y2)
                    pen_up()

    @custom_block("project point %n %n %n %n %n %n %n %n %n %n %n %n", warp=True)
    def project_point(wx, wy, wz, camx, camy, camz, sin_camy, cos_camy, sin_camx, cos_camx, scl, dist):
        x = wx - camx
        y = wy - camy
        z = wz - camz

        x1 = x * cos_camy + z * sin_camy
        z1 = -x * sin_camy + z * cos_camy
        y1 = y

        y2 = y1 * cos_camx - z1 * sin_camx
        z2 = y1 * sin_camx + z1 * cos_camx
        x2 = x1

        out_cx = x2
        out_cy = y2
        out_cz = z2

        factor = scl / (z2 + dist)
        out_x = x2 * factor
        out_y = y2 * factor
        out_z = z2

    @custom_block("render scene %n %n %n %n %n %n %n %n", warp=True)
    def render_scene(camx, camy, camz, cam_pitch, cam_yaw, angle_x, angle_y, angle_z):
        sin_x = math.sin(angle_x)
        cos_x = math.cos(angle_x)
        sin_y = math.sin(angle_y)
        cos_y = math.cos(angle_y)
        sin_z = math.sin(angle_z)
        cos_z = math.cos(angle_z)
        sin_cam_y = math.sin(cam_yaw)
        cos_cam_y = math.cos(cam_yaw)
        sin_cam_x = math.sin(cam_pitch)
        cos_cam_x = math.cos(cam_pitch)

        pen_clear()
        pen_set_size(floor_thickness)
        pen_set_color("#555555")
        pen_set_color_param("transparency", 60)
        g = -grid_size
        while g <= grid_size:
            project_point(
                -grid_size, floor_y, g,
                camx, camy, camz,
                sin_cam_y, cos_cam_y,
                sin_cam_x, cos_cam_x,
                scale, distance
            )
            line_cx1 = out_cx
            line_cy1 = out_cy
            line_cz1 = out_cz
            project_point(
                grid_size, floor_y, g,
                camx, camy, camz,
                sin_cam_y, cos_cam_y,
                sin_cam_x, cos_cam_x,
                scale, distance
            )
            line_cx2 = out_cx
            line_cy2 = out_cy
            line_cz2 = out_cz
            clip_near(line_cx1, line_cy1, line_cz1, line_cx2, line_cy2, line_cz2)
            if clip3_ok == 1:
                den1 = clip3_z1 + distance
                den2 = clip3_z2 + distance
                if den1 < near_clip:
                    den1 = near_clip
                if den2 < near_clip:
                    den2 = near_clip
                factor = scale / den1
                line_x1 = clip3_x1 * factor
                line_y1 = clip3_y1 * factor
                factor = scale / den2
                line_x2 = clip3_x2 * factor
                line_y2 = clip3_y2 * factor
                clip_screen(line_x1, line_y1, line_x2, line_y2)
                if clip_ok == 1:
                    go_to_xy(clip_x1, clip_y1)
                    pen_down()
                    go_to_xy(clip_x2, clip_y2)
                    pen_up()

            g = g + grid_step

        pen_set_size(1)
        pen_set_color_param("transparency", 40)
        for i in range(1, 9):
            x0 = base_x[i]
            y0 = base_y[i]
            z0 = base_z[i]

            y1 = y0 * cos_x - z0 * sin_x
            z1 = y0 * sin_x + z0 * cos_x
            x1 = x0

            x2 = x1 * cos_y + z1 * sin_y
            y2 = y1
            z2 = -x1 * sin_y + z1 * cos_y

            x3 = x2 * cos_z - y2 * sin_z
            y3 = x2 * sin_z + y2 * cos_z
            z3 = z2

            x4 = x3 - camx
            y4 = y3 - camy
            z4 = z3 - camz

            x5 = x4 * cos_cam_y + z4 * sin_cam_y
            z5 = -x4 * sin_cam_y + z4 * cos_cam_y
            y5 = y4

            y6 = y5 * cos_cam_x - z5 * sin_cam_x
            z6 = y5 * sin_cam_x + z5 * cos_cam_x
            x6 = x5

            factor = scale / (z6 + distance)
            cam_xs[i] = x6
            cam_ys[i] = y6
            cam_zs[i] = z6
            proj_x[i] = x6 * factor
            proj_y[i] = y6 * factor
            proj_z[i] = z6

        pen_set_size(face_thickness)
        pen_set_color("#00c8ff")
        pen_set_color_param("transparency", 40)
        draw_face_3d(
            cam_xs[3], cam_ys[3], cam_zs[3],
            cam_xs[4], cam_ys[4], cam_zs[4],
            cam_xs[8], cam_ys[8], cam_zs[8],
            cam_xs[7], cam_ys[7], cam_zs[7]
        )
        draw_face_3d(
            cam_xs[4], cam_ys[4], cam_zs[4],
            cam_xs[1], cam_ys[1], cam_zs[1],
            cam_xs[5], cam_ys[5], cam_zs[5],
            cam_xs[8], cam_ys[8], cam_zs[8]
        )
        draw_face_3d(
            cam_xs[2], cam_ys[2], cam_zs[2],
            cam_xs[3], cam_ys[3], cam_zs[3],
            cam_xs[7], cam_ys[7], cam_zs[7],
            cam_xs[6], cam_ys[6], cam_zs[6]
        )
        draw_face_3d(
            cam_xs[1], cam_ys[1], cam_zs[1],
            cam_xs[2], cam_ys[2], cam_zs[2],
            cam_xs[6], cam_ys[6], cam_zs[6],
            cam_xs[5], cam_ys[5], cam_zs[5]
        )
        draw_face_3d(
            cam_xs[1], cam_ys[1], cam_zs[1],
            cam_xs[4], cam_ys[4], cam_zs[4],
            cam_xs[3], cam_ys[3], cam_zs[3],
            cam_xs[2], cam_ys[2], cam_zs[2]
        )
        draw_face_3d(
            cam_xs[5], cam_ys[5], cam_zs[5],
            cam_xs[6], cam_ys[6], cam_zs[6],
            cam_xs[7], cam_ys[7], cam_zs[7],
            cam_xs[8], cam_ys[8], cam_zs[8]
        )

        pen_set_size(2)
        pen_set_color_param("transparency", 0)
        for e in range(1, 13):
            a = edge_a[e]
            b = edge_b[e]
            clip_near(cam_xs[a], cam_ys[a], cam_zs[a], cam_xs[b], cam_ys[b], cam_zs[b])
            if clip3_ok == 1:
                den1 = clip3_z1 + distance
                den2 = clip3_z2 + distance
                if den1 < near_clip:
                    den1 = near_clip
                if den2 < near_clip:
                    den2 = near_clip
                factor = scale / den1
                line_x1 = clip3_x1 * factor
                line_y1 = clip3_y1 * factor
                factor = scale / den2
                line_x2 = clip3_x2 * factor
                line_y2 = clip3_y2 * factor
                clip_screen(line_x1, line_y1, line_x2, line_y2)
                if clip_ok == 1:
                    go_to_xy(clip_x1, clip_y1)
                    pen_down()
                    go_to_xy(clip_x2, clip_y2)
                    pen_up()

        if third_person == 1:
            pen_set_size(sphere_thickness)
            pen_set_color("#ffcc88")
            pen_set_color_param("transparency", 0)
            dir_x = math.sin(cam_yaw)
            dir_z = math.cos(cam_yaw)
            right_x = dir_z
            right_z = -dir_x
            bob = math.sin(walk_phase) * 4
            swing = math.sin(walk_phase) * 6
            lift_l = (math.sin(walk_phase) + 1) * 3
            lift_r = (math.sin(walk_phase + 180) + 1) * 3

            project_point(player_x, player_y + 26 + bob * 0.5, player_z, camx, camy, camz, sin_cam_y, cos_cam_y, sin_cam_x, cos_cam_x, scale, distance)
            if (out_z + distance) > near_clip:
                r = head_radius * scale / (out_z + distance)
                draw_circle(out_x, out_y, r)

            project_point(player_x, player_y + 8 + bob * 0.3, player_z, camx, camy, camz, sin_cam_y, cos_cam_y, sin_cam_x, cos_cam_x, scale, distance)
            if (out_z + distance) > near_clip:
                r = body_radius * scale / (out_z + distance)
                draw_circle(out_x, out_y, r)

            lx = player_x - right_x * 10 + dir_x * swing
            lz = player_z - right_z * 10 + dir_z * swing
            ly = player_y - 14 + lift_l
            project_point(lx, ly, lz, camx, camy, camz, sin_cam_y, cos_cam_y, sin_cam_x, cos_cam_x, scale, distance)
            if (out_z + distance) > near_clip:
                r = foot_radius * scale / (out_z + distance)
                draw_circle(out_x, out_y, r)

            rx = player_x + right_x * 10 - dir_x * swing
            rz = player_z + right_z * 10 - dir_z * swing
            ry = player_y - 14 + lift_r
            project_point(rx, ry, rz, camx, camy, camz, sin_cam_y, cos_cam_y, sin_cam_x, cos_cam_x, scale, distance)
            if (out_z + distance) > near_clip:
                r = foot_radius * scale / (out_z + distance)
                draw_circle(out_x, out_y, r)

    @when_flag_clicked
    def main():
        cam_x = 0
        cam_y = 0
        cam_z = 0
        cam_pitch = 0
        cam_yaw = 0
        player_yaw = 0
        move_speed = 4
        turn_speed = 2
        angle_x = 0
        angle_y = 0
        angle_z = 0
        spin_x = 0
        spin_y = 0
        spin_z = 0
        prev_o = 0
        prev_p = 0

        player_x = 0
        player_y = floor_y + player_radius
        player_z = -200
        player_vy = 0
        physics_on = 1
        third_person = 0
        walk_phase = 0

        hide()
        set_rotation_style("don't rotate")
        pen_set_size(2)
        pen_set_color("#00c8ff")

        while True:
            if key_pressed("o"):
                if prev_o == 0:
                    if physics_on == 1:
                        physics_on = 0
                    else:
                        physics_on = 1
                prev_o = 1
            else:
                prev_o = 0

            if key_pressed("p"):
                if prev_p == 0:
                    if third_person == 1:
                        third_person = 0
                    else:
                        third_person = 1
                prev_p = 1
            else:
                prev_p = 0

            if key_pressed("right"):
                player_yaw += turn_speed
            if key_pressed("left"):
                player_yaw -= turn_speed
            if key_pressed("up"):
                cam_pitch += turn_speed
            if key_pressed("down"):
                cam_pitch -= turn_speed

            if cam_pitch > 80:
                cam_pitch = 80
            if cam_pitch < -80:
                cam_pitch = -80

            cam_yaw = player_yaw
            update_view()
            dir_x = cam_dir_x
            dir_z = cam_dir_z
            move_x = 0
            move_z = 0
            if key_pressed("w"):
                move_x += dir_x
                move_z += dir_z
            if key_pressed("s"):
                move_x -= dir_x
                move_z -= dir_z
            if key_pressed("a"):
                move_x -= cam_right_x
                move_z -= cam_right_z
            if key_pressed("d"):
                move_x += cam_right_x
                move_z += cam_right_z

            move_len = math.sqrt(move_x * move_x + move_z * move_z)
            if move_len > 0:
                move_x = move_x / move_len
                move_z = move_z / move_len
                player_x = player_x + move_x * move_speed
                player_z = player_z + move_z * move_speed
                walk_phase += 12

            on_ground = 0
            if physics_on == 1:
                player_vy += gravity
                player_y += player_vy

                if player_y < floor_y + player_radius:
                    player_y = floor_y + player_radius
                    player_vy = 0
                    on_ground = 1

                cube_min = -size
                cube_max = size
                if player_x > cube_min - player_radius and player_x < cube_max + player_radius and player_y > cube_min - player_radius and player_y < cube_max + player_radius and player_z > cube_min - player_radius and player_z < cube_max + player_radius:
                    pen_x1 = (cube_max + player_radius) - player_x
                    pen_x2 = player_x - (cube_min - player_radius)
                    pen_y1 = (cube_max + player_radius) - player_y
                    pen_y2 = player_y - (cube_min - player_radius)
                    pen_z1 = (cube_max + player_radius) - player_z
                    pen_z2 = player_z - (cube_min - player_radius)

                    min_pen = pen_x1
                    axis = 1
                    if pen_x2 < min_pen:
                        min_pen = pen_x2
                        axis = 2
                    if pen_y1 < min_pen:
                        min_pen = pen_y1
                        axis = 3
                    if pen_y2 < min_pen:
                        min_pen = pen_y2
                        axis = 4
                    if pen_z1 < min_pen:
                        min_pen = pen_z1
                        axis = 5
                    if pen_z2 < min_pen:
                        min_pen = pen_z2
                        axis = 6

                    if axis == 1:
                        player_x = cube_max + player_radius
                    if axis == 2:
                        player_x = cube_min - player_radius
                    if axis == 3:
                        player_y = cube_max + player_radius
                        if player_vy < 0:
                            player_vy = 0
                        on_ground = 1
                    if axis == 4:
                        player_y = cube_min - player_radius
                        if player_vy > 0:
                            player_vy = 0
                    if axis == 5:
                        player_z = cube_max + player_radius
                    if axis == 6:
                        player_z = cube_min - player_radius

                if key_pressed("space") and on_ground == 1:
                    player_vy = jump_speed

            update_camera()

            render_scene(cam_x, cam_y, cam_z, cam_pitch, cam_yaw, angle_x, angle_y, angle_z)

            angle_x += spin_x
            angle_y += spin_y
            angle_z += spin_z
            wait(0.02)
