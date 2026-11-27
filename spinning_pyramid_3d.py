with stage(costumes=["assets/backdrop_white.svg"]):
    @when_flag_clicked
    def setup_stage():
        switch_backdrop("backdrop_white")


with sprite("Spinning Pyramid 3D", costumes=["assets/sprite_default.svg"], x=0, y=0):
    distance = 260
    scale = 185
    fill_steps = 14

    angle_x = 18
    angle_y = 0
    angle_z = 0

    vertex_x = [-80, 80, 80, -80, 0]
    vertex_y = [-58, -58, -58, -58, 92]
    vertex_z = [-80, -80, 80, 80, 0]

    screen_x = [0, 0, 0, 0, 0]
    screen_y = [0, 0, 0, 0, 0]
    screen_z = [0, 0, 0, 0, 0]
    face_depth_0 = 0
    face_depth_1 = 0
    face_depth_2 = 0
    face_depth_3 = 0
    face_drawn_0 = 0
    face_drawn_1 = 0
    face_drawn_2 = 0
    face_drawn_3 = 0
    best_depth = 0
    best_face = 0

    @custom_block("project pyramid vertices", warp=True)
    def project_vertices():
        sin_x = math.sin(angle_x)
        cos_x = math.cos(angle_x)
        sin_y = math.sin(angle_y)
        cos_y = math.cos(angle_y)
        sin_z = math.sin(angle_z)
        cos_z = math.cos(angle_z)

        for i in range(0, 5):
            x0 = vertex_x[i]
            y0 = vertex_y[i]
            z0 = vertex_z[i]

            x1 = x0 * cos_y + z0 * sin_y
            z1 = 0 - x0 * sin_y + z0 * cos_y
            y1 = y0

            y2 = y1 * cos_x - z1 * sin_x
            z2 = y1 * sin_x + z1 * cos_x
            x2 = x1

            x3 = x2 * cos_z - y2 * sin_z
            y3 = x2 * sin_z + y2 * cos_z
            z3 = z2

            factor = scale / (z3 + distance)
            screen_x[i] = x3 * factor
            screen_y[i] = y3 * factor
            screen_z[i] = z3

        face_depth_0 = (screen_z[0] + screen_z[1] + screen_z[4]) / 3
        face_depth_1 = (screen_z[1] + screen_z[2] + screen_z[4]) / 3
        face_depth_2 = (screen_z[2] + screen_z[3] + screen_z[4]) / 3
        face_depth_3 = (screen_z[3] + screen_z[0] + screen_z[4]) / 3

    @custom_block("draw line between %n %n", warp=True)
    def draw_edge(a, b):
        go_to_xy(screen_x[a], screen_y[a])
        pen_down()
        go_to_xy(screen_x[b], screen_y[b])
        pen_up()

    @custom_block("fill triangle %n %n %n", warp=True)
    def fill_triangle(a, b, c):
        for step in range(0, fill_steps + 1):
            t = step / fill_steps
            x1 = screen_x[a] + (screen_x[b] - screen_x[a]) * t
            y1 = screen_y[a] + (screen_y[b] - screen_y[a]) * t
            x2 = screen_x[a] + (screen_x[c] - screen_x[a]) * t
            y2 = screen_y[a] + (screen_y[c] - screen_y[a]) * t
            go_to_xy(x1, y1)
            pen_down()
            go_to_xy(x2, y2)
            pen_up()

    @custom_block("draw face %n", warp=True)
    def draw_face(face_id):
        if face_id == 0:
            pen_set_color("#2dd4bf")
            fill_triangle(0, 1, 4)
            face_drawn_0 = 1
        if face_id == 1:
            pen_set_color("#60a5fa")
            fill_triangle(1, 2, 4)
            face_drawn_1 = 1
        if face_id == 2:
            pen_set_color("#f472b6")
            fill_triangle(2, 3, 4)
            face_drawn_2 = 1
        if face_id == 3:
            pen_set_color("#fbbf24")
            fill_triangle(3, 0, 4)
            face_drawn_3 = 1

    @custom_block("draw farthest remaining face", warp=True)
    def draw_farthest_face():
        best_depth = -99999
        best_face = 0

        if face_drawn_0 == 0:
            if face_depth_0 > best_depth:
                best_depth = face_depth_0
                best_face = 0
        if face_drawn_1 == 0:
            if face_depth_1 > best_depth:
                best_depth = face_depth_1
                best_face = 1
        if face_drawn_2 == 0:
            if face_depth_2 > best_depth:
                best_depth = face_depth_2
                best_face = 2
        if face_drawn_3 == 0:
            if face_depth_3 > best_depth:
                best_depth = face_depth_3
                best_face = 3

        draw_face(best_face)

    @custom_block("draw shadow", warp=True)
    def draw_shadow():
        pen_set_color("#cfd3d8")
        pen_set_color_param("transparency", 18)
        pen_set_size(5)
        go_to_xy(-95, -128)
        pen_down()
        go_to_xy(105, -128)
        go_to_xy(78, -145)
        go_to_xy(-125, -145)
        go_to_xy(-95, -128)
        pen_up()

    @custom_block("render pyramid", warp=True)
    def render_pyramid():
        pen_clear()
        draw_shadow()

        pen_set_size(8)
        pen_set_color_param("transparency", 55)
        face_drawn_0 = 0
        face_drawn_1 = 0
        face_drawn_2 = 0
        face_drawn_3 = 0
        draw_farthest_face()
        draw_farthest_face()
        draw_farthest_face()
        draw_farthest_face()

        pen_set_size(3)
        pen_set_color("#111827")
        pen_set_color_param("transparency", 0)
        draw_edge(0, 1)
        draw_edge(1, 2)
        draw_edge(2, 3)
        draw_edge(3, 0)
        draw_edge(0, 4)
        draw_edge(1, 4)
        draw_edge(2, 4)
        draw_edge(3, 4)

        pen_set_size(1)
        pen_set_color("#ffffff")
        pen_set_color_param("transparency", 20)
        draw_edge(0, 4)
        draw_edge(1, 4)

    @when_flag_clicked
    def run():
        hide()
        pen_up()
        pen_clear()
        while True:
            angle_y = angle_y + 4
            angle_z = angle_z + 1
            angle_x = 18 + math.sin(angle_y * 2) * 9
            project_vertices()
            render_pyramid()
            wait(0.03)
