with sprite("Editor", x=0, y=0):
    # Screen and render settings
    screen_left = -240
    screen_right = 240
    screen_bottom = -180
    screen_top = 180
    focal = 260
    near_clip = 20
    far_clip = 900
    grid_size = 240
    grid_step = 30
    line_thickness = 2
    fill_thickness = 5
    axis_handle = 12
    axis_pad = 40
    max_objects = 8
    floor_y = 0
    cam_floor_clearance = 80
    grid_center_x = 0
    grid_center_z = 0
    grid_base_x = 0
    grid_base_z = 0
    grid_span = 0
    grid_step_cur = 0
    horizon_sy = 0
    far_sy = 0
    floor_ok1 = 0
    floor_ok2 = 0
    floor_ok3 = 0
    floor_ok4 = 0
    floor_x1 = 0
    floor_z1 = 0
    floor_t1 = 0
    floor_x2 = 0
    floor_z2 = 0
    floor_t2 = 0
    floor_x3 = 0
    floor_z3 = 0
    floor_t3 = 0
    floor_x4 = 0
    floor_z4 = 0
    floor_t4 = 0
    clip_k_left = 0
    clip_k_right = 0
    clip_k_bottom = 0
    clip_k_top = 0

    # Camera
    cam_x = 0
    cam_y = 140
    cam_z = -240
    cam_yaw = 0
    cam_pitch = -12

    # Object lists (1-based)
    obj_type = []
    obj_x = []
    obj_y = []
    obj_z = []
    obj_sx = []
    obj_sy = []
    obj_sz = []
    obj_depth = []
    obj_screen_x = []
    obj_screen_y = []
    draw_order = []

    # Temp shape buffers
    shape_vx = []
    shape_vy = []
    shape_vz = []
    face_a = []
    face_b = []
    face_c = []
    cam_vx = []
    cam_vy = []
    cam_vz = []
    screen_vx = []
    screen_vy = []
    face_depth = []
    face_order = []

    # Selection + drag
    selected = 0
    tool_mode = 1  # 1 move, 2 scale
    drag_mode = 0  # 0 none, 1 axis, 2 floor
    drag_axis = 0
    drag_start_mx = 0
    drag_start_my = 0
    drag_start_x = 0
    drag_start_y = 0
    drag_start_z = 0
    drag_start_sx = 0
    drag_start_sy = 0
    drag_start_sz = 0
    mouse_prev = 0

    # Camera basis
    cam_right_x = 1
    cam_right_y = 0
    cam_right_z = 0
    cam_up_x = 0
    cam_up_y = 1
    cam_up_z = 0
    cam_forward_x = 0
    cam_forward_y = 0
    cam_forward_z = 1

    # Outputs for helpers
    cam_tx = 0
    cam_ty = 0
    cam_tz = 0
    near_ok = 0
    near_x1 = 0
    near_y1 = 0
    near_z1 = 0
    near_x2 = 0
    near_y2 = 0
    near_z2 = 0
    far_ok = 0
    far_x1 = 0
    far_y1 = 0
    far_z1 = 0
    far_x2 = 0
    far_y2 = 0
    far_z2 = 0
    cam_clip_ok = 0
    cam_clip_x1 = 0
    cam_clip_y1 = 0
    cam_clip_z1 = 0
    cam_clip_x2 = 0
    cam_clip_y2 = 0
    cam_clip_z2 = 0
    clip_ok = 0
    clip_x1 = 0
    clip_y1 = 0
    clip_x2 = 0
    clip_y2 = 0
    floor_ok = 0
    floor_x = 0
    floor_z = 0
    floor_t = 0

    axis_cx = 0
    axis_cy = 0
    axis_xx = 0
    axis_xy = 0
    axis_yx = 0
    axis_yy = 0
    axis_zx = 0
    axis_zy = 0

    @custom_block("update basis", warp=True)
    def update_basis():
        cy = cosd(cam_yaw)
        sy = sind(cam_yaw)
        cp = cosd(cam_pitch)
        sp = sind(cam_pitch)
        cam_forward_x = sy * cp
        cam_forward_y = sp
        cam_forward_z = cy * cp
        cam_right_x = cy
        cam_right_y = 0
        cam_right_z = -sy
        cam_up_x = -sy * sp
        cam_up_y = cp
        cam_up_z = -cy * sp

    @custom_block("to camera %n %n %n", warp=True)
    def to_camera(wx, wy, wz):
        dx = wx - cam_x
        dy = wy - cam_y
        dz = wz - cam_z
        cam_tx = dx * cam_right_x + dy * cam_right_y + dz * cam_right_z
        cam_ty = dx * cam_up_x + dy * cam_up_y + dz * cam_up_z
        cam_tz = dx * cam_forward_x + dy * cam_forward_y + dz * cam_forward_z

    @custom_block("clip near %n %n %n %n %n %n", warp=True)
    def clip_near(cx1, cy1, cz1, cx2, cy2, cz2):
        near_ok = 1
        if cz1 <= near_clip and cz2 <= near_clip:
            near_ok = 0
        else:
            if cz1 <= near_clip or cz2 <= near_clip:
                t = (near_clip - cz1) / (cz2 - cz1)
                ix = cx1 + (cx2 - cx1) * t
                iy = cy1 + (cy2 - cy1) * t
                iz = cz1 + (cz2 - cz1) * t
                if cz1 <= near_clip:
                    cx1 = ix
                    cy1 = iy
                    cz1 = iz
                else:
                    cx2 = ix
                    cy2 = iy
                    cz2 = iz
            near_x1 = cx1
            near_y1 = cy1
            near_z1 = cz1
            near_x2 = cx2
            near_y2 = cy2
            near_z2 = cz2

    @custom_block("clip far %n %n %n %n %n %n", warp=True)
    def clip_far(cx1, cy1, cz1, cx2, cy2, cz2):
        far_ok = 1
        if cz1 >= far_clip and cz2 >= far_clip:
            far_ok = 0
        else:
            if cz1 >= far_clip or cz2 >= far_clip:
                t = (far_clip - cz1) / (cz2 - cz1)
                ix = cx1 + (cx2 - cx1) * t
                iy = cy1 + (cy2 - cy1) * t
                iz = cz1 + (cz2 - cz1) * t
                if cz1 >= far_clip:
                    cx1 = ix
                    cy1 = iy
                    cz1 = iz
                else:
                    cx2 = ix
                    cy2 = iy
                    cz2 = iz
            far_x1 = cx1
            far_y1 = cy1
            far_z1 = cz1
            far_x2 = cx2
            far_y2 = cy2
            far_z2 = cz2

    @custom_block("clip screen %n %n %n %n", warp=True)
    def clip_screen(x1, y1, x2, y2):
        code1 = 0
        if x1 < screen_left:
            code1 += 1
        if x1 > screen_right:
            code1 += 2
        if y1 < screen_bottom:
            code1 += 4
        if y1 > screen_top:
            code1 += 8

        code2 = 0
        if x2 < screen_left:
            code2 += 1
        if x2 > screen_right:
            code2 += 2
        if y2 < screen_bottom:
            code2 += 4
        if y2 > screen_top:
            code2 += 8

        clip_ok = 1
        done = 0
        i = 0
        for i in range(1, 8):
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
                                x = x1 + (x2 - x1) * (screen_top - y1) / (y2 - y1)
                                y = screen_top
                                if code_out == code1:
                                    x1 = x
                                    y1 = y
                                    code1 = 0
                                    if x1 < screen_left:
                                        code1 += 1
                                    if x1 > screen_right:
                                        code1 += 2
                                    if y1 < screen_bottom:
                                        code1 += 4
                                    if y1 > screen_top:
                                        code1 += 8
                                else:
                                    x2 = x
                                    y2 = y
                                    code2 = 0
                                    if x2 < screen_left:
                                        code2 += 1
                                    if x2 > screen_right:
                                        code2 += 2
                                    if y2 < screen_bottom:
                                        code2 += 4
                                    if y2 > screen_top:
                                        code2 += 8
                        elif (code_out // 4) % 2 == 1:
                            if y2 == y1:
                                clip_ok = 0
                                done = 1
                            else:
                                x = x1 + (x2 - x1) * (screen_bottom - y1) / (y2 - y1)
                                y = screen_bottom
                                if code_out == code1:
                                    x1 = x
                                    y1 = y
                                    code1 = 0
                                    if x1 < screen_left:
                                        code1 += 1
                                    if x1 > screen_right:
                                        code1 += 2
                                    if y1 < screen_bottom:
                                        code1 += 4
                                    if y1 > screen_top:
                                        code1 += 8
                                else:
                                    x2 = x
                                    y2 = y
                                    code2 = 0
                                    if x2 < screen_left:
                                        code2 += 1
                                    if x2 > screen_right:
                                        code2 += 2
                                    if y2 < screen_bottom:
                                        code2 += 4
                                    if y2 > screen_top:
                                        code2 += 8
                        elif (code_out // 2) % 2 == 1:
                            if x2 == x1:
                                clip_ok = 0
                                done = 1
                            else:
                                y = y1 + (y2 - y1) * (screen_right - x1) / (x2 - x1)
                                x = screen_right
                                if code_out == code1:
                                    x1 = x
                                    y1 = y
                                    code1 = 0
                                    if x1 < screen_left:
                                        code1 += 1
                                    if x1 > screen_right:
                                        code1 += 2
                                    if y1 < screen_bottom:
                                        code1 += 4
                                    if y1 > screen_top:
                                        code1 += 8
                                else:
                                    x2 = x
                                    y2 = y
                                    code2 = 0
                                    if x2 < screen_left:
                                        code2 += 1
                                    if x2 > screen_right:
                                        code2 += 2
                                    if y2 < screen_bottom:
                                        code2 += 4
                                    if y2 > screen_top:
                                        code2 += 8
                        else:
                            if x2 == x1:
                                clip_ok = 0
                                done = 1
                            else:
                                y = y1 + (y2 - y1) * (screen_left - x1) / (x2 - x1)
                                x = screen_left
                                if code_out == code1:
                                    x1 = x
                                    y1 = y
                                    code1 = 0
                                    if x1 < screen_left:
                                        code1 += 1
                                    if x1 > screen_right:
                                        code1 += 2
                                    if y1 < screen_bottom:
                                        code1 += 4
                                    if y1 > screen_top:
                                        code1 += 8
                                else:
                                    x2 = x
                                    y2 = y
                                    code2 = 0
                                    if x2 < screen_left:
                                        code2 += 1
                                    if x2 > screen_right:
                                        code2 += 2
                                    if y2 < screen_bottom:
                                        code2 += 4
                                    if y2 > screen_top:
                                        code2 += 8
        if clip_ok == 1:
            clip_x1 = x1
            clip_y1 = y1
            clip_x2 = x2
            clip_y2 = y2

    @custom_block("clip cam %n %n %n %n %n %n", warp=True)
    def clip_cam(x1, y1, z1, x2, y2, z2):
        cam_clip_ok = 1
        done = 0
        i = 0
        for i in range(1, 9):
            if done == 0:
                code1 = 0
                if z1 < near_clip:
                    code1 += 1
                if z1 > far_clip:
                    code1 += 2
                if x1 < z1 * clip_k_left:
                    code1 += 4
                if x1 > z1 * clip_k_right:
                    code1 += 8
                if y1 < z1 * clip_k_bottom:
                    code1 += 16
                if y1 > z1 * clip_k_top:
                    code1 += 32

                code2 = 0
                if z2 < near_clip:
                    code2 += 1
                if z2 > far_clip:
                    code2 += 2
                if x2 < z2 * clip_k_left:
                    code2 += 4
                if x2 > z2 * clip_k_right:
                    code2 += 8
                if y2 < z2 * clip_k_bottom:
                    code2 += 16
                if y2 > z2 * clip_k_top:
                    code2 += 32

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
                    if (code1 // 16) % 2 == 1 and (code2 // 16) % 2 == 1:
                        shared = 1
                    if (code1 // 32) % 2 == 1 and (code2 // 32) % 2 == 1:
                        shared = 1

                    if shared == 1:
                        cam_clip_ok = 0
                        done = 1
                    else:
                        code_out = code1
                        if code_out == 0:
                            code_out = code2
                        dx = x2 - x1
                        dy = y2 - y1
                        dz = z2 - z1
                        if code_out % 2 == 1:
                            if dz == 0:
                                cam_clip_ok = 0
                                done = 1
                            else:
                                t = (near_clip - z1) / dz
                                x = x1 + dx * t
                                y = y1 + dy * t
                                z = near_clip
                        elif (code_out // 2) % 2 == 1:
                            if dz == 0:
                                cam_clip_ok = 0
                                done = 1
                            else:
                                t = (far_clip - z1) / dz
                                x = x1 + dx * t
                                y = y1 + dy * t
                                z = far_clip
                        elif (code_out // 4) % 2 == 1:
                            denom = dx - dz * clip_k_left
                            if denom == 0:
                                cam_clip_ok = 0
                                done = 1
                            else:
                                t = (clip_k_left * z1 - x1) / denom
                                x = x1 + dx * t
                                y = y1 + dy * t
                                z = z1 + dz * t
                        elif (code_out // 8) % 2 == 1:
                            denom = dx - dz * clip_k_right
                            if denom == 0:
                                cam_clip_ok = 0
                                done = 1
                            else:
                                t = (clip_k_right * z1 - x1) / denom
                                x = x1 + dx * t
                                y = y1 + dy * t
                                z = z1 + dz * t
                        elif (code_out // 16) % 2 == 1:
                            denom = dy - dz * clip_k_bottom
                            if denom == 0:
                                cam_clip_ok = 0
                                done = 1
                            else:
                                t = (clip_k_bottom * z1 - y1) / denom
                                x = x1 + dx * t
                                y = y1 + dy * t
                                z = z1 + dz * t
                        else:
                            denom = dy - dz * clip_k_top
                            if denom == 0:
                                cam_clip_ok = 0
                                done = 1
                            else:
                                t = (clip_k_top * z1 - y1) / denom
                                x = x1 + dx * t
                                y = y1 + dy * t
                                z = z1 + dz * t

                        if done == 0:
                            if code_out == code1:
                                x1 = x
                                y1 = y
                                z1 = z
                            else:
                                x2 = x
                                y2 = y
                                z2 = z

        if cam_clip_ok == 1:
            cam_clip_x1 = x1
            cam_clip_y1 = y1
            cam_clip_z1 = z1
            cam_clip_x2 = x2
            cam_clip_y2 = y2
            cam_clip_z2 = z2

    @custom_block("line cam %n %n %n %n %n %n", warp=True)
    def draw_line_cam(x1, y1, z1, x2, y2, z2):
        clip_cam(x1, y1, z1, x2, y2, z2)
        if cam_clip_ok == 1:
            sx1 = cam_clip_x1 / cam_clip_z1 * focal
            sy1 = cam_clip_y1 / cam_clip_z1 * focal
            sx2 = cam_clip_x2 / cam_clip_z2 * focal
            sy2 = cam_clip_y2 / cam_clip_z2 * focal
            clip_screen(sx1, sy1, sx2, sy2)
            if clip_ok == 1:
                go_to_xy(clip_x1, clip_y1)
                pen_down()
                go_to_xy(clip_x2, clip_y2)
                pen_up()

    @custom_block("line world %n %n %n %n %n %n", warp=True)
    def draw_line_world(x1, y1, z1, x2, y2, z2):
        to_camera(x1, y1, z1)
        cx1 = cam_tx
        cy1 = cam_ty
        cz1 = cam_tz
        to_camera(x2, y2, z2)
        cx2 = cam_tx
        cy2 = cam_ty
        cz2 = cam_tz
        draw_line_cam(cx1, cy1, cz1, cx2, cy2, cz2)

    @custom_block("fill tri %n %n %n %n %n %n", warp=True)
    def fill_triangle(x1, y1, x2, y2, x3, y3):
        minx = x1
        maxx = x1
        miny = y1
        maxy = y1
        if x2 < minx:
            minx = x2
        if x3 < minx:
            minx = x3
        if x2 > maxx:
            maxx = x2
        if x3 > maxx:
            maxx = x3
        if y2 < miny:
            miny = y2
        if y3 < miny:
            miny = y3
        if y2 > maxy:
            maxy = y2
        if y3 > maxy:
            maxy = y3
        skip = 0
        if maxx < screen_left or minx > screen_right or maxy < screen_bottom or miny > screen_top:
            skip = 1

        if skip == 0:
            step = fill_thickness
            if step < 2:
                step = 2
            y = math.floor(miny)
            y_end = math.floor(maxy) + 1
            for y in range(math.floor(miny), y_end, step):
                count = 0
                ix1 = 0
                ix2 = 0
                if (y1 <= y and y2 >= y) or (y2 <= y and y1 >= y):
                    if y2 != y1:
                        ix = x1 + (x2 - x1) * (y - y1) / (y2 - y1)
                        count += 1
                        ix1 = ix
                if (y2 <= y and y3 >= y) or (y3 <= y and y2 >= y):
                    if y3 != y2:
                        ix = x2 + (x3 - x2) * (y - y2) / (y3 - y2)
                        if count == 0:
                            ix1 = ix
                        else:
                            ix2 = ix
                        count += 1
                if (y3 <= y and y1 >= y) or (y1 <= y and y3 >= y):
                    if y1 != y3:
                        ix = x3 + (x1 - x3) * (y - y3) / (y1 - y3)
                        if count == 0:
                            ix1 = ix
                        else:
                            ix2 = ix
                        count += 1

                if count >= 2:
                    x_start = ix1
                    x_end = ix2
                    if x_start > x_end:
                        x_tmp = x_start
                        x_start = x_end
                        x_end = x_tmp
                    clip_screen(x_start, y, x_end, y)
                    if clip_ok == 1:
                        go_to_xy(clip_x1, clip_y1)
                        pen_down()
                        go_to_xy(clip_x2, clip_y2)
                        pen_up()

    @custom_block("load shape %n", warp=True)
    def load_shape(shape_type):
        shape_vx.clear()
        shape_vy.clear()
        shape_vz.clear()
        face_a.clear()
        face_b.clear()
        face_c.clear()
        if shape_type == 1:
            # Cube
            shape_vx.append(-1)
            shape_vy.append(-1)
            shape_vz.append(-1)
            shape_vx.append(1)
            shape_vy.append(-1)
            shape_vz.append(-1)
            shape_vx.append(1)
            shape_vy.append(1)
            shape_vz.append(-1)
            shape_vx.append(-1)
            shape_vy.append(1)
            shape_vz.append(-1)
            shape_vx.append(-1)
            shape_vy.append(-1)
            shape_vz.append(1)
            shape_vx.append(1)
            shape_vy.append(-1)
            shape_vz.append(1)
            shape_vx.append(1)
            shape_vy.append(1)
            shape_vz.append(1)
            shape_vx.append(-1)
            shape_vy.append(1)
            shape_vz.append(1)
            # 12 triangles
            face_a.append(1)
            face_b.append(2)
            face_c.append(3)
            face_a.append(1)
            face_b.append(3)
            face_c.append(4)
            face_a.append(5)
            face_b.append(6)
            face_c.append(7)
            face_a.append(5)
            face_b.append(7)
            face_c.append(8)
            face_a.append(1)
            face_b.append(5)
            face_c.append(6)
            face_a.append(1)
            face_b.append(6)
            face_c.append(2)
            face_a.append(2)
            face_b.append(6)
            face_c.append(7)
            face_a.append(2)
            face_b.append(7)
            face_c.append(3)
            face_a.append(3)
            face_b.append(7)
            face_c.append(8)
            face_a.append(3)
            face_b.append(8)
            face_c.append(4)
            face_a.append(4)
            face_b.append(8)
            face_c.append(5)
            face_a.append(4)
            face_b.append(5)
            face_c.append(1)
        elif shape_type == 2:
            # Pyramid
            shape_vx.append(-1)
            shape_vy.append(-1)
            shape_vz.append(-1)
            shape_vx.append(1)
            shape_vy.append(-1)
            shape_vz.append(-1)
            shape_vx.append(1)
            shape_vy.append(-1)
            shape_vz.append(1)
            shape_vx.append(-1)
            shape_vy.append(-1)
            shape_vz.append(1)
            shape_vx.append(0)
            shape_vy.append(1)
            shape_vz.append(0)
            face_a.append(1)
            face_b.append(2)
            face_c.append(3)
            face_a.append(1)
            face_b.append(3)
            face_c.append(4)
            face_a.append(1)
            face_b.append(2)
            face_c.append(5)
            face_a.append(2)
            face_b.append(3)
            face_c.append(5)
            face_a.append(3)
            face_b.append(4)
            face_c.append(5)
            face_a.append(4)
            face_b.append(1)
            face_c.append(5)
        else:
            # Triangular prism
            shape_vx.append(-1)
            shape_vy.append(-1)
            shape_vz.append(-1)
            shape_vx.append(1)
            shape_vy.append(-1)
            shape_vz.append(-1)
            shape_vx.append(0)
            shape_vy.append(-1)
            shape_vz.append(1)
            shape_vx.append(-1)
            shape_vy.append(1)
            shape_vz.append(-1)
            shape_vx.append(1)
            shape_vy.append(1)
            shape_vz.append(-1)
            shape_vx.append(0)
            shape_vy.append(1)
            shape_vz.append(1)
            face_a.append(1)
            face_b.append(2)
            face_c.append(3)
            face_a.append(4)
            face_b.append(6)
            face_c.append(5)
            face_a.append(1)
            face_b.append(4)
            face_c.append(5)
            face_a.append(1)
            face_b.append(5)
            face_c.append(2)
            face_a.append(2)
            face_b.append(5)
            face_c.append(6)
            face_a.append(2)
            face_b.append(6)
            face_c.append(3)
            face_a.append(3)
            face_b.append(6)
            face_c.append(4)
            face_a.append(3)
            face_b.append(4)
            face_c.append(1)

    @custom_block("add shape %n", warp=True)
    def add_shape(shape_type):
        if len(obj_type) < max_objects:
            obj_type.append(shape_type)
            obj_x.append(0)
            obj_y.append(40)
            obj_z.append(60)
            obj_sx.append(35)
            obj_sy.append(35)
            obj_sz.append(35)

    @custom_block("prepare objects", warp=True)
    def prepare_objects():
        obj_depth.clear()
        obj_screen_x.clear()
        obj_screen_y.clear()
        draw_order.clear()
        i = 1
        for i in range(1, len(obj_type) + 1):
            to_camera(obj_x[i], obj_y[i], obj_z[i])
            obj_depth.append(cam_tz)
            if cam_tz > near_clip:
                obj_screen_x.append(cam_tx / cam_tz * focal)
                obj_screen_y.append(cam_ty / cam_tz * focal)
            else:
                obj_screen_x.append(9999)
                obj_screen_y.append(9999)
            draw_order.append(i)

    @custom_block("sort objects", warp=True)
    def sort_objects():
        a = 1
        for a in range(1, len(draw_order) + 1):
            b = 1
            for b in range(1, len(draw_order)):
                ia = draw_order[b]
                ib = draw_order[b + 1]
                if obj_depth[ia] < obj_depth[ib]:
                    temp = draw_order[b]
                    draw_order[b] = draw_order[b + 1]
                    draw_order[b + 1] = temp

    @custom_block("draw object %n", warp=True)
    def draw_object(idx):
        load_shape(obj_type[idx])
        cam_vx.clear()
        cam_vy.clear()
        cam_vz.clear()
        screen_vx.clear()
        screen_vy.clear()
        v = 1
        for v in range(1, len(shape_vx) + 1):
            wx = shape_vx[v] * obj_sx[idx] + obj_x[idx]
            wy = shape_vy[v] * obj_sy[idx] + obj_y[idx]
            wz = shape_vz[v] * obj_sz[idx] + obj_z[idx]
            to_camera(wx, wy, wz)
            cam_vx.append(cam_tx)
            cam_vy.append(cam_ty)
            cam_vz.append(cam_tz)
            if cam_tz > near_clip:
                screen_vx.append(cam_tx / cam_tz * focal)
                screen_vy.append(cam_ty / cam_tz * focal)
            else:
                screen_vx.append(9999)
                screen_vy.append(9999)

        face_depth.clear()
        face_order.clear()
        f = 1
        for f in range(1, len(face_a) + 1):
            i1 = face_a[f]
            i2 = face_b[f]
            i3 = face_c[f]
            depth = (cam_vz[i1] + cam_vz[i2] + cam_vz[i3]) / 3
            face_depth.append(depth)
            face_order.append(f)

        # sort faces far to near
        a = 1
        for a in range(1, len(face_order) + 1):
            b = 1
            for b in range(1, len(face_order)):
                fa = face_order[b]
                fb = face_order[b + 1]
                if face_depth[fa] < face_depth[fb]:
                    temp = face_order[b]
                    face_order[b] = face_order[b + 1]
                    face_order[b + 1] = temp

        # colors per type
        if obj_type[idx] == 1:
            fill_color = "#88c0ff"
            edge_color = "#2a4f8f"
        elif obj_type[idx] == 2:
            fill_color = "#ffd38a"
            edge_color = "#8f5a1f"
        else:
            fill_color = "#a5ffb0"
            edge_color = "#2d8f4d"
        if idx == selected:
            edge_color = "#ffffff"

        pen_set_size(fill_thickness)
        pen_set_color(fill_color)
        k = 1
        for k in range(1, len(face_order) + 1):
            f = face_order[k]
            i1 = face_a[f]
            i2 = face_b[f]
            i3 = face_c[f]
            if cam_vz[i1] > near_clip and cam_vz[i2] > near_clip and cam_vz[i3] > near_clip:
                fill_triangle(screen_vx[i1], screen_vy[i1], screen_vx[i2], screen_vy[i2], screen_vx[i3], screen_vy[i3])

        pen_set_size(line_thickness)
        pen_set_color(edge_color)
        k = 1
        for k in range(1, len(face_order) + 1):
            f = face_order[k]
            i1 = face_a[f]
            i2 = face_b[f]
            i3 = face_c[f]
            draw_line_cam(cam_vx[i1], cam_vy[i1], cam_vz[i1], cam_vx[i2], cam_vy[i2], cam_vz[i2])
            draw_line_cam(cam_vx[i2], cam_vy[i2], cam_vz[i2], cam_vx[i3], cam_vy[i3], cam_vz[i3])
            draw_line_cam(cam_vx[i3], cam_vy[i3], cam_vz[i3], cam_vx[i1], cam_vy[i1], cam_vz[i1])

    @custom_block("screen to floor %n %n", warp=True)
    def screen_to_floor(sx, sy):
        dx = sx / focal
        dy = sy / focal
        dir_x = cam_right_x * dx + cam_up_x * dy + cam_forward_x
        dir_y = cam_right_y * dx + cam_up_y * dy + cam_forward_y
        dir_z = cam_right_z * dx + cam_up_z * dy + cam_forward_z
        floor_ok = 0
        floor_t = 0
        if dir_y != 0:
            t = -cam_y / dir_y
            if t > 0:
                floor_ok = 1
                floor_t = t
                floor_x = cam_x + dir_x * t
                floor_z = cam_z + dir_z * t

    @custom_block("draw grid", warp=True)
    def draw_grid():
        skip_grid = 0
        if cam_up_y == 0:
            horizon_sy = screen_top + 1
        else:
            horizon_sy = (-cam_forward_y / cam_up_y) * focal

        far_sy = horizon_sy - 1
        if far_sy > screen_top:
            far_sy = screen_top
        if far_sy <= screen_bottom:
            skip_grid = 1

        screen_to_floor(screen_left, screen_bottom)
        floor_ok1 = floor_ok
        floor_x1 = floor_x
        floor_z1 = floor_z
        floor_t1 = floor_t
        screen_to_floor(screen_right, screen_bottom)
        floor_ok2 = floor_ok
        floor_x2 = floor_x
        floor_z2 = floor_z
        floor_t2 = floor_t
        screen_to_floor(screen_left, far_sy)
        floor_ok3 = floor_ok
        floor_x3 = floor_x
        floor_z3 = floor_z
        floor_t3 = floor_t
        screen_to_floor(screen_right, far_sy)
        floor_ok4 = floor_ok
        floor_x4 = floor_x
        floor_z4 = floor_z
        floor_t4 = floor_t

        if floor_ok1 == 0 or floor_ok2 == 0 or floor_ok3 == 0 or floor_ok4 == 0:
            skip_grid = 1

        if skip_grid == 0:
            min_x = floor_x1
            max_x = floor_x1
            min_z = floor_z1
            max_z = floor_z1
            if floor_x2 < min_x:
                min_x = floor_x2
            if floor_x3 < min_x:
                min_x = floor_x3
            if floor_x4 < min_x:
                min_x = floor_x4
            if floor_x2 > max_x:
                max_x = floor_x2
            if floor_x3 > max_x:
                max_x = floor_x3
            if floor_x4 > max_x:
                max_x = floor_x4
            if floor_z2 < min_z:
                min_z = floor_z2
            if floor_z3 < min_z:
                min_z = floor_z3
            if floor_z4 < min_z:
                min_z = floor_z4
            if floor_z2 > max_z:
                max_z = floor_z2
            if floor_z3 > max_z:
                max_z = floor_z3
            if floor_z4 > max_z:
                max_z = floor_z4

            grid_step_cur = grid_step * (math.floor(cam_y / 200) + 1)
            x_start = math.floor(min_x / grid_step_cur) * grid_step_cur - grid_step_cur
            x_end = math.floor(max_x / grid_step_cur) * grid_step_cur + grid_step_cur
            z_start = math.floor(min_z / grid_step_cur) * grid_step_cur - grid_step_cur
            z_end = math.floor(max_z / grid_step_cur) * grid_step_cur + grid_step_cur

            pen_set_color("#303030")
            pen_set_size(1)

            x = x_start
            for x in range(x_start, x_end + 1, grid_step_cur):
                draw_line_world(x, 0, z_start, x, 0, z_end)
            z = z_start
            for z in range(z_start, z_end + 1, grid_step_cur):
                draw_line_world(x_start, 0, z, x_end, 0, z)

    @custom_block("start drag", warp=True)
    def start_drag():
        drag_start_mx = mouse_x()
        drag_start_my = mouse_y()
        if selected != 0:
            drag_start_x = obj_x[selected]
            drag_start_y = obj_y[selected]
            drag_start_z = obj_z[selected]
            drag_start_sx = obj_sx[selected]
            drag_start_sy = obj_sy[selected]
            drag_start_sz = obj_sz[selected]

    @custom_block("update drag", warp=True)
    def update_drag():
        if mouse_down() == 0:
            drag_mode = 0
            drag_axis = 0
            skip_drag = 1
        else:
            skip_drag = 0
        if selected == 0:
            skip_drag = 1
        mx = mouse_x()
        my = mouse_y()
        if skip_drag == 0 and drag_mode == 1:
            if drag_axis == 1:
                dirx = axis_xx - axis_cx
                diry = axis_xy - axis_cy
            elif drag_axis == 2:
                dirx = axis_yx - axis_cx
                diry = axis_yy - axis_cy
            else:
                dirx = axis_zx - axis_cx
                diry = axis_zy - axis_cy
            len2 = dirx * dirx + diry * diry
            if len2 >= 1:
                dot = (mx - drag_start_mx) * dirx + (my - drag_start_my) * diry
                world_delta = dot / len2
                world_delta = world_delta * (axis_pad + 60)
                if tool_mode == 1:
                    if drag_axis == 1:
                        obj_x[selected] = drag_start_x + world_delta
                    elif drag_axis == 2:
                        obj_y[selected] = drag_start_y + world_delta
                    else:
                        obj_z[selected] = drag_start_z + world_delta
                else:
                    if drag_axis == 1:
                        obj_sx[selected] = drag_start_sx + world_delta
                        if obj_sx[selected] < 10:
                            obj_sx[selected] = 10
                    elif drag_axis == 2:
                        obj_sy[selected] = drag_start_sy + world_delta
                        if obj_sy[selected] < 10:
                            obj_sy[selected] = 10
                    else:
                        obj_sz[selected] = drag_start_sz + world_delta
                        if obj_sz[selected] < 10:
                            obj_sz[selected] = 10
        elif skip_drag == 0 and drag_mode == 2:
            screen_to_floor(mx, my)
            if floor_ok == 1:
                obj_x[selected] = floor_x
                obj_z[selected] = floor_z
                obj_y[selected] = obj_sy[selected]

    @custom_block("draw axes", warp=True)
    def draw_axes():
        if selected == 0:
            skip_axes = 1
        else:
            skip_axes = 0
        axis_len_x = 0
        axis_len_y = 0
        axis_len_z = 0
        if skip_axes == 0:
            axis_len_x = obj_sx[selected] + axis_pad
            axis_len_y = obj_sy[selected] + axis_pad
            axis_len_z = obj_sz[selected] + axis_pad

        if skip_axes == 0:
            to_camera(obj_x[selected], obj_y[selected], obj_z[selected])
            if cam_tz <= near_clip:
                skip_axes = 1
            else:
                axis_cx = cam_tx / cam_tz * focal
                axis_cy = cam_ty / cam_tz * focal

        if skip_axes == 0:
            # X axis
            to_camera(obj_x[selected] + axis_len_x, obj_y[selected], obj_z[selected])
            if cam_tz > near_clip:
                axis_xx = cam_tx / cam_tz * focal
                axis_xy = cam_ty / cam_tz * focal
            else:
                axis_xx = 9999
                axis_xy = 9999

            # Y axis
            to_camera(obj_x[selected], obj_y[selected] + axis_len_y, obj_z[selected])
            if cam_tz > near_clip:
                axis_yx = cam_tx / cam_tz * focal
                axis_yy = cam_ty / cam_tz * focal
            else:
                axis_yx = 9999
                axis_yy = 9999

            # Z axis
            to_camera(obj_x[selected], obj_y[selected], obj_z[selected] + axis_len_z)
            if cam_tz > near_clip:
                axis_zx = cam_tx / cam_tz * focal
                axis_zy = cam_ty / cam_tz * focal
            else:
                axis_zx = 9999
                axis_zy = 9999

        if skip_axes == 0:
            pen_set_size(3)
            pen_set_color("#ff4040")
            clip_screen(axis_cx, axis_cy, axis_xx, axis_xy)
            if clip_ok == 1:
                go_to_xy(clip_x1, clip_y1)
                pen_down()
                go_to_xy(clip_x2, clip_y2)
                pen_up()

            pen_set_color("#40ff40")
            clip_screen(axis_cx, axis_cy, axis_yx, axis_yy)
            if clip_ok == 1:
                go_to_xy(clip_x1, clip_y1)
                pen_down()
                go_to_xy(clip_x2, clip_y2)
                pen_up()

            pen_set_color("#4090ff")
            clip_screen(axis_cx, axis_cy, axis_zx, axis_zy)
            if clip_ok == 1:
                go_to_xy(clip_x1, clip_y1)
                pen_down()
                go_to_xy(clip_x2, clip_y2)
                pen_up()

    @custom_block("draw gui", warp=True)
    def draw_gui():
        # Buttons top-left
        pen_set_color("#0f0f0f")
        pen_set_size(1)
        go_to_xy(-230, 170)
        pen_down()
        go_to_xy(-230, 120)
        go_to_xy(-110, 120)
        go_to_xy(-110, 170)
        go_to_xy(-230, 170)
        pen_up()

        # Mode buttons
        if tool_mode == 1:
            pen_set_color("#2a8fff")
        else:
            pen_set_color("#404040")
        go_to_xy(-225, 165)
        pen_down()
        go_to_xy(-225, 145)
        go_to_xy(-170, 145)
        go_to_xy(-170, 165)
        go_to_xy(-225, 165)
        pen_up()

        if tool_mode == 2:
            pen_set_color("#ff9f2a")
        else:
            pen_set_color("#404040")
        go_to_xy(-165, 165)
        pen_down()
        go_to_xy(-165, 145)
        go_to_xy(-115, 145)
        go_to_xy(-115, 165)
        go_to_xy(-165, 165)
        pen_up()

        # Shape add buttons
        pen_set_color("#2a4f8f")
        go_to_xy(-225, 140)
        pen_down()
        go_to_xy(-205, 130)
        go_to_xy(-185, 140)
        go_to_xy(-205, 150)
        go_to_xy(-225, 140)
        pen_up()

        pen_set_color("#8f5a1f")
        go_to_xy(-185, 140)
        pen_down()
        go_to_xy(-165, 130)
        go_to_xy(-145, 140)
        go_to_xy(-165, 150)
        go_to_xy(-185, 140)
        pen_up()

        pen_set_color("#2d8f4d")
        go_to_xy(-145, 140)
        pen_down()
        go_to_xy(-125, 130)
        go_to_xy(-105, 140)
        go_to_xy(-125, 150)
        go_to_xy(-145, 140)
        pen_up()

    @custom_block("handle click", warp=True)
    def handle_click():
        if mouse_down() == 0 or mouse_prev == 1:
            skip_click = 1
        else:
            skip_click = 0
        mx = mouse_x()
        my = mouse_y()

        if skip_click == 0:
            # GUI buttons
            if mx >= -225 and mx <= -170 and my >= 145 and my <= 165:
                tool_mode = 1
                skip_click = 1
            if skip_click == 0 and mx >= -165 and mx <= -115 and my >= 145 and my <= 165:
                tool_mode = 2
                skip_click = 1
            if skip_click == 0 and mx >= -230 and mx <= -200 and my >= 125 and my <= 155:
                add_shape(1)
                skip_click = 1
            if skip_click == 0 and mx >= -200 and mx <= -160 and my >= 125 and my <= 155:
                add_shape(2)
                skip_click = 1
            if skip_click == 0 and mx >= -160 and mx <= -120 and my >= 125 and my <= 155:
                add_shape(3)
                skip_click = 1

        if skip_click == 0:
            # Axis handle pick
            if selected != 0:
                dx = mx - axis_xx
                dy = my - axis_xy
                if dx * dx + dy * dy < axis_handle * axis_handle:
                    drag_mode = 1
                    drag_axis = 1
                    start_drag()
                    skip_click = 1
                if skip_click == 0:
                    dx = mx - axis_yx
                    dy = my - axis_yy
                    if dx * dx + dy * dy < axis_handle * axis_handle:
                        drag_mode = 1
                        drag_axis = 2
                        start_drag()
                        skip_click = 1
                if skip_click == 0:
                    dx = mx - axis_zx
                    dy = my - axis_zy
                    if dx * dx + dy * dy < axis_handle * axis_handle:
                        drag_mode = 1
                        drag_axis = 3
                        start_drag()
                        skip_click = 1

        if skip_click == 0:
            # Pick nearest object center
            best = 0
            best_d = 999999
            i = 1
            for i in range(1, len(obj_type) + 1):
                sx = obj_screen_x[i]
                sy = obj_screen_y[i]
                dx = mx - sx
                dy = my - sy
                d = dx * dx + dy * dy
                if d < best_d and d < 900:
                    best_d = d
                    best = i
            selected = best
            if selected != 0:
                drag_mode = 2
                drag_axis = 0
                start_drag()

    @custom_block("update camera", warp=True)
    def update_camera():
        move = 6
        turn = 3
        if key_pressed("left"):
            cam_yaw -= turn
        if key_pressed("right"):
            cam_yaw += turn
        if key_pressed("up"):
            cam_pitch += turn
        if key_pressed("down"):
            cam_pitch -= turn
        if cam_pitch > 80:
            cam_pitch = 80
        if cam_pitch < -80:
            cam_pitch = -80

        fx = sind(cam_yaw)
        fz = cosd(cam_yaw)
        rx = cosd(cam_yaw)
        rz = -sind(cam_yaw)
        if key_pressed("w"):
            cam_x += fx * move
            cam_z += fz * move
        if key_pressed("s"):
            cam_x -= fx * move
            cam_z -= fz * move
        if key_pressed("a"):
            cam_x -= rx * move
            cam_z -= rz * move
        if key_pressed("d"):
            cam_x += rx * move
            cam_z += rz * move
        if key_pressed("space"):
            cam_y += move
        if key_pressed("shift"):
            cam_y -= move
        if cam_y < floor_y + cam_floor_clearance:
            cam_y = floor_y + cam_floor_clearance

    @custom_block("reset state", warp=True)
    def reset_state():
        pen_clear()
        pen_up()
        set_rotation_style("dont rotate")

        clip_k_left = screen_left / focal
        clip_k_right = screen_right / focal
        clip_k_bottom = screen_bottom / focal
        clip_k_top = screen_top / focal
        grid_step_cur = grid_step

        cam_x = 0
        cam_y = 140
        cam_z = -240
        cam_yaw = 0
        cam_pitch = -12

        selected = 0
        tool_mode = 1
        drag_mode = 0
        drag_axis = 0
        mouse_prev = 0

        cam_tx = 0
        cam_ty = 0
        cam_tz = 0
        near_ok = 0
        far_ok = 0
        clip_ok = 0
        floor_ok = 0
        floor_t = 0
        horizon_sy = 0
        far_sy = 0
        floor_ok1 = 0
        floor_ok2 = 0
        floor_ok3 = 0
        floor_ok4 = 0
        floor_x1 = 0
        floor_z1 = 0
        floor_t1 = 0
        floor_x2 = 0
        floor_z2 = 0
        floor_t2 = 0
        floor_x3 = 0
        floor_z3 = 0
        floor_t3 = 0
        floor_x4 = 0
        floor_z4 = 0
        floor_t4 = 0
        axis_cx = 0
        axis_cy = 0
        axis_xx = 0
        axis_xy = 0
        axis_yx = 0
        axis_yy = 0
        axis_zx = 0
        axis_zy = 0

        obj_type.clear()
        obj_x.clear()
        obj_y.clear()
        obj_z.clear()
        obj_sx.clear()
        obj_sy.clear()
        obj_sz.clear()
        obj_depth.clear()
        obj_screen_x.clear()
        obj_screen_y.clear()
        draw_order.clear()

        shape_vx.clear()
        shape_vy.clear()
        shape_vz.clear()
        face_a.clear()
        face_b.clear()
        face_c.clear()
        cam_vx.clear()
        cam_vy.clear()
        cam_vz.clear()
        screen_vx.clear()
        screen_vy.clear()
        face_depth.clear()
        face_order.clear()

    @when_flag_clicked
    def main():
        reset_state()

        # initial objects
        add_shape(1)
        add_shape(2)
        add_shape(3)
        obj_x[1] = -120
        obj_z[1] = 80
        obj_x[2] = 0
        obj_z[2] = 80
        obj_x[3] = 120
        obj_z[3] = 80
        obj_y[1] = obj_sy[1]
        obj_y[2] = obj_sy[2]
        obj_y[3] = obj_sy[3]

        while True:
            update_camera()
            update_basis()
            prepare_objects()
            sort_objects()
            handle_click()
            update_drag()

            pen_clear()
            pen_up()
            draw_grid()
            i = 1
            for i in range(1, len(draw_order) + 1):
                draw_object(draw_order[i])
            draw_axes()
            draw_gui()

            mouse_prev = mouse_down()
            wait(0)
