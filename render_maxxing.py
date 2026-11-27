with stage(costumes=["assets/backdrop_white.svg"]):
    @when_flag_clicked
    def stage_setup():
        switch_backdrop("backdrop_white")


with sprite("world-data", costumes=["assets/render_maxxing_world.svg", "assets/render_maxxing_palette.svg", "assets/render_maxxing_noise.svg"], x=0, y=0, size=1, visible=False):
    world_packet = []
    material_palette = []

    @when_flag_clicked
    def world_data_main():
        hide()
        world_packet.clear()
        material_palette.clear()
        world_packet.append("gas_station")
        world_packet.append("store_shell")
        world_packet.append("canopy")
        world_packet.append("pumps")
        world_packet.append("sign")
        world_packet.append("house_candidate")
        world_packet.append("lights")
        world_packet.append("fog")
        material_palette.append("wall")
        material_palette.append("door")
        material_palette.append("window")
        material_palette.append("pump")
        material_palette.append("red_trim")
        material_palette.append("dark_metal")
        material_palette.append("ground")
        material_palette.append("screen")
        material_palette.append("lamp")


with sprite("framebuffer-debug", costumes=["assets/render_maxxing_framebuffer.svg"], x=0, y=0, size=1, visible=False):
    framebuffer_layout = ["80x60", "depth_buffer", "time_buffer", "texture_rgb", "projected verts"]

    @when_flag_clicked
    def framebuffer_debug_main():
        hide()


with sprite("render-maxxing", costumes=["assets/sprite_default.svg"], x=0, y=0):
    # A heavier all-Scratch walking-sim/game-maker engine.
    # Modes: 0 title, 1 horror walking sim, 2 maker.
    mode = 1
    frame = 0
    lock = 0
    flicker = 0
    fear = 0
    message = 0

    map_w = 18
    map_h = 16
    map = []
    doors_x = []
    doors_z = []
    doors_open = []
    doors_target = []
    props_x = []
    props_z = []
    props_kind = []
    lights_x = []
    lights_z = []
    texture_rgb = []
    depth_buffer = []
    time_buffer = []
    verts = []
    tris = []
    proj_xs = []
    proj_ys = []
    proj_zs = []

    px = 9.0
    pz = 6.8
    pa = 35
    pitch = 0
    spawn_x = 9.0
    spawn_z = 6.8

    cursor_x = 9
    cursor_z = 8
    brush = 1
    maker_dirty = 1

    columns = 120
    col_step = 4
    fb_w = 80
    fb_h = 60
    fb_res = 6
    fov = 68
    horizon = 4
    max_cells = 34

    tile_out = 0
    door_index = -1
    door_amount = 0
    hit = 0
    hit_tile = 0
    hit_dist = 1
    hit_side = 0
    hit_u = 0
    hit_x = 0
    hit_z = 0

    shade = 0
    sample_color = 0
    sample_index = 0
    tex_x = 0
    tex_y = 0
    tex_r = 0
    tex_g = 0
    tex_b = 0
    tex_base = 0
    sx = 0
    sy = 0
    cam_x = 0
    cam_y = 0
    cam_z = 0
    tri_count = 0
    tri_i = 0
    va = 0
    vb = 0
    vc = 0
    ax = 0
    ay = 0
    az = 1
    bx = 0
    by = 0
    bz = 1
    cx = 0
    cy = 0
    cz = 1
    au = 0
    av = 0
    bu = 0
    bv = 0
    cu = 0
    cv = 0
    tri_mat = 1
    min_x = 0
    max_x = 0
    min_y = 0
    max_y = 0
    denom = 1
    w1 = 0
    w2 = 0
    w3 = 0
    pix_z = 0
    pix_u = 0
    pix_v = 0
    pix_i = 0
    fbx = 0
    fby = 0
    edge_ok = 0
    tmp = 0

    @custom_block("stroke %n %n %n %n", warp=True)
    def stroke(x1, y1, x2, y2):
        if x1 < -242:
            x1 = -242
        if x1 > 242:
            x1 = 242
        if x2 < -242:
            x2 = -242
        if x2 > 242:
            x2 = 242
        if y1 < -182:
            y1 = -182
        if y1 > 182:
            y1 = 182
        if y2 < -182:
            y2 = -182
        if y2 > 182:
            y2 = 182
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

    @custom_block("fill rect %n %n %n %n %n", warp=True)
    def fill_rect(x1, y1, x2, y2, step):
        if y2 < y1:
            tmp = y1
            y1 = y2
            y2 = tmp
        pen_set_size(step + 1)
        for fy in range(math.floor(y1), math.floor(y2) + 1, step):
            stroke(x1, fy, x2, fy)

    @custom_block("make texel %n %n %n", warp=True)
    def make_texel(mat, tx, ty):
        tex_r = 8
        tex_g = 10
        tex_b = 14
        if mat == 1:
            tex_r = 26 + (tx % 4) * 8
            tex_g = 31 + (ty % 4) * 7
            tex_b = 38 + (tx % 3) * 6
            if tx % 8 == 0 or ty % 8 == 0:
                tex_r = 92
                tex_g = 98
                tex_b = 108
        if mat == 2:
            tex_r = 82 + (tx % 5) * 10
            tex_g = 18 + (ty % 3) * 5
            tex_b = 24 + (tx % 4) * 4
            if tx % 7 == 0:
                tex_r = 238
                tex_g = 76
                tex_b = 76
        if mat == 3:
            tex_r = 22 + (tx % 5) * 6
            tex_g = 78 + (ty % 6) * 10
            tex_b = 116 + (tx % 4) * 18
            if tx % 8 == 0 or ty % 8 == 0:
                tex_r = 200
                tex_g = 236
                tex_b = 255
        if mat == 4:
            tex_r = 74 + (ty % 4) * 12
            tex_g = 58 + (tx % 3) * 8
            tex_b = 50 + (tx % 3) * 5
            if tx % 6 == 0:
                tex_r = 20
                tex_g = 16
                tex_b = 14
        if mat == 5:
            tex_r = 142 + (tx % 5) * 16
            tex_g = 20 + (ty % 4) * 7
            tex_b = 20 + (tx % 3) * 5
            if ty % 5 == 0:
                tex_r = 250
                tex_g = 214
                tex_b = 72
        if mat == 6:
            tex_r = 22 + (tx % 3) * 6
            tex_g = 24 + (ty % 4) * 5
            tex_b = 30 + (tx % 5) * 4
            if tx % 11 == 0 or ty % 11 == 0:
                tex_r = 78
                tex_g = 86
                tex_b = 96
        if mat == 7:
            tex_r = 8 + (tx % 4) * 5
            tex_g = 9 + (ty % 4) * 5
            tex_b = 12 + (tx % 3) * 5
            if tx % 9 == 0:
                tex_r = 184
                tex_g = 156
                tex_b = 68
        if mat == 8:
            tex_r = 50 + (tx % 5) * 5
            tex_g = 50 + (ty % 5) * 5
            tex_b = 46 + (tx % 3) * 4
        if mat == 9:
            tex_r = 18 + (tx % 3) * 6
            tex_g = 22 + (ty % 4) * 6
            tex_b = 30 + (tx % 5) * 5
            if ty % 6 < 2:
                tex_r = 210
                tex_g = 176
                tex_b = 96
        sample_color = tex_r * 65536 + tex_g * 256 + tex_b

    @custom_block("build texture atlas", warp=False)
    def build_texture_atlas():
        texture_rgb.clear()
        for mat in range(0, 10):
            for ty in range(0, 8):
                for tx in range(0, 8):
                    make_texel(mat, tx, ty)
                    texture_rgb.append(sample_color)

    @custom_block("clear renderer buffers", warp=True)
    def clear_renderer_buffers():
        depth_buffer.clear()
        time_buffer.clear()
        for bi in range(0, fb_w * fb_h):
            depth_buffer.append(999)
            time_buffer.append(0)

    @custom_block("sample texture %n %n %n %n", warp=True)
    def sample_texture(mat, u, v, light):
        tex_x = abs(math.floor(u)) % 8
        tex_y = abs(math.floor(v)) % 8
        sample_index = mat * 64 + tex_y * 8 + tex_x
        sample_color = texture_rgb[sample_index]
        if mat == 0:
            pen_set_color("#05070a")
        if mat == 1:
            pen_set_color("#242a31")
        if mat == 2:
            pen_set_color("#7c2730")
        if mat == 3:
            pen_set_color("#235670")
        if mat == 4:
            pen_set_color("#4b3328")
        if mat == 5:
            pen_set_color("#8b3b32")
        if mat == 6:
            pen_set_color("#181e27")
        if mat == 7:
            pen_set_color("#202832")
        if mat == 8:
            pen_set_color("#343433")
        if mat >= 9:
            pen_set_color("#c5b06d")
        if hit_side == 1:
            light -= 14
        if tex_x == 0:
            light -= 16
        if tex_y == 0:
            light += 8
        if (tex_x + tex_y) % 5 == 0:
            light -= 9
        if flicker < 10:
            light -= 20
        light = light - 42
        if light < -64:
            light = -64
        if light > 42:
            light = 42
        pen_set_color_param("brightness", light)

    @custom_block("add vertex %n %n %n", warp=True)
    def add_vertex(vx, vy, vz):
        verts.append(vx)
        verts.append(vy)
        verts.append(vz)

    @custom_block("add tri %n %n %n %n %n %n %n %n %n %n", warp=True)
    def add_tri(mat, a, b, c, u1, v1, u2, v2, u3, v3):
        tris.append(mat)
        tris.append(a)
        tris.append(b)
        tris.append(c)
        tris.append(u1)
        tris.append(v1)
        tris.append(u2)
        tris.append(v2)
        tris.append(u3)
        tris.append(v3)

    @custom_block("add wall %n %n %n %n %n %n", warp=True)
    def add_wall(x1, z1, x2, z2, h, mat):
        base = len(verts) / 3
        add_vertex(x1, 0, z1)
        add_vertex(x2, 0, z2)
        add_vertex(x2, h, z2)
        add_vertex(x1, h, z1)
        add_tri(mat, base, base + 1, base + 2, 0, 15, 15, 15, 15, 0)
        add_tri(mat, base, base + 2, base + 3, 0, 15, 15, 0, 0, 0)

    @custom_block("add floor %n %n %n %n %n %n", warp=True)
    def add_floor(x1, z1, x2, z2, y, mat):
        base = len(verts) / 3
        add_vertex(x1, y, z1)
        add_vertex(x2, y, z1)
        add_vertex(x2, y, z2)
        add_vertex(x1, y, z2)
        add_tri(mat, base, base + 1, base + 2, 0, 0, 15, 0, 15, 15)
        add_tri(mat, base, base + 2, base + 3, 0, 0, 15, 15, 0, 15)

    @custom_block("add box %n %n %n %n %n %n", warp=True)
    def add_box(x1, z1, x2, z2, h, mat):
        add_wall(x1, z1, x2, z1, h, mat)
        add_wall(x2, z1, x2, z2, h, mat)
        add_wall(x2, z2, x1, z2, h, mat)
        add_wall(x1, z2, x1, z1, h, mat)
        add_floor(x1, z1, x2, z2, h, mat)

    @custom_block("build scene mesh", warp=True)
    def build_scene_mesh():
        verts.clear()
        tris.clear()
        proj_xs.clear()
        proj_ys.clear()
        proj_zs.clear()
        # Ground, ceiling, store shell, pumps, shelves, sign, canopy. This is
        # the renderer-facing mesh layer, separate from grid collision.
        add_floor(0, 0, 18, 16, 0, 7)
        add_floor(4, 4, 14, 10, 2.4, 9)
        add_wall(4, 4, 14, 4, 2.4, 1)
        add_wall(14, 4, 14, 10, 2.4, 1)
        add_wall(14, 10, 10, 10, 2.4, 1)
        add_wall(8, 10, 4, 10, 2.4, 1)
        add_wall(4, 10, 4, 4, 2.4, 1)
        add_wall(5, 4.01, 6.8, 4.01, 1.4, 3)
        add_wall(11, 4.01, 12.8, 4.01, 1.4, 3)
        add_wall(8, 10.02, 10, 10.02, 2.1, 2)
        add_wall(13.98, 6.6, 13.98, 7.9, 2.1, 2)
        add_box(4.8, 5.8, 6.7, 6.4, 1.25, 4)
        add_box(7.8, 5.8, 9.7, 6.4, 1.25, 4)
        add_box(10.8, 7.9, 12.6, 9.6, 1.35, 2)
        add_box(4.9, 8.8, 6.8, 9.6, 1.0, 5)
        add_box(2.8, 12.8, 4.3, 14.2, 1.2, 5)
        add_box(13.2, 12.8, 14.7, 14.2, 1.2, 5)
        add_wall(3, 12, 3, 15, 2.7, 6)
        add_wall(15, 12, 15, 15, 2.7, 6)
        add_floor(2, 12, 16, 15, 2.7, 9)
        add_wall(7.7, 2.6, 10.3, 2.6, 2.8, 9)

    @custom_block("project vertex %n", warp=True)
    def project_vertex(vi):
        wx = verts[vi * 3]
        wy = verts[vi * 3 + 1]
        wz = verts[vi * 3 + 2]
        dx = wx - px
        dz = wz - pz
        cam_x = dx * cosd(pa) - dz * sind(pa)
        cam_z = dx * sind(pa) + dz * cosd(pa)
        cam_y = wy - 1.05
        if cam_z < 0.08:
            cam_z = 0.08
        sx = cam_x / cam_z * 178
        sy = horizon + pitch + cam_y / cam_z * 142
        proj_xs.append(sx)
        proj_ys.append(sy)
        proj_zs.append(cam_z)

    @custom_block("project mesh", warp=True)
    def project_mesh():
        proj_xs.clear()
        proj_ys.clear()
        proj_zs.clear()
        for vi in range(0, len(verts) / 3):
            project_vertex(vi)

    @custom_block("framebuffer test %n %n %n", warp=True)
    def framebuffer_test(px2, py2, pz2):
        edge_ok = 0
        fbx = math.floor((px2 + 240) / fb_res)
        fby = math.floor((py2 + 180) / fb_res)
        if fbx >= 0 and fbx < fb_w and fby >= 0 and fby < fb_h:
            pix_i = fby * fb_w + fbx
            if time_buffer[pix_i] != frame:
                edge_ok = 1
            else:
                if pz2 < depth_buffer[pix_i]:
                    edge_ok = 1
            if edge_ok == 1:
                depth_buffer[pix_i] = pz2
                time_buffer[pix_i] = frame

    @custom_block("draw framebuffer pixel %n %n %n %n %n %n", warp=True)
    def draw_framebuffer_pixel(px2, py2, mat, u, v, pz2):
        framebuffer_test(px2, py2, pz2)
        if edge_ok == 1:
            shade = 112
            if pz2 > 2.5:
                shade = 92
            if pz2 > 4.5:
                shade = 72
            if pz2 > 7:
                shade = 52
            if pz2 > 10:
                shade = 34
            if flicker < 10:
                shade -= 18
            if shade < 20:
                shade = 20
            sample_texture(mat, u, v, shade)
            pen_set_size(fb_res + 1)
            stroke(px2, py2, px2 + 0.1, py2)

    @custom_block("draw mesh tri %n", warp=True)
    def draw_mesh_tri(tindex):
        tri_i = tindex * 10
        tri_mat = tris[tri_i]
        va = tris[tri_i + 1]
        vb = tris[tri_i + 2]
        vc = tris[tri_i + 3]
        au = tris[tri_i + 4]
        av = tris[tri_i + 5]
        bu = tris[tri_i + 6]
        bv = tris[tri_i + 7]
        cu = tris[tri_i + 8]
        cv = tris[tri_i + 9]
        ax = proj_xs[va]
        ay = proj_ys[va]
        az = proj_zs[va]
        bx = proj_xs[vb]
        by = proj_ys[vb]
        bz = proj_zs[vb]
        cx = proj_xs[vc]
        cy = proj_ys[vc]
        cz = proj_zs[vc]
        min_x = ax
        if bx < min_x:
            min_x = bx
        if cx < min_x:
            min_x = cx
        max_x = ax
        if bx > max_x:
            max_x = bx
        if cx > max_x:
            max_x = cx
        min_y = ay
        if by < min_y:
            min_y = by
        if cy < min_y:
            min_y = cy
        max_y = ay
        if by > max_y:
            max_y = by
        if cy > max_y:
            max_y = cy
        if min_x < -240:
            min_x = -240
        if max_x > 240:
            max_x = 240
        if min_y < -180:
            min_y = -180
        if max_y > 180:
            max_y = 180
        denom = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(denom) > 0.001:
            for py2 in range(math.floor(min_y), math.floor(max_y) + 1, fb_res):
                for px2 in range(math.floor(min_x), math.floor(max_x) + 1, fb_res):
                    w1 = ((by - cy) * (px2 - cx) + (cx - bx) * (py2 - cy)) / denom
                    w2 = ((cy - ay) * (px2 - cx) + (ax - cx) * (py2 - cy)) / denom
                    w3 = 1 - w1 - w2
                    if w1 >= 0 and w2 >= 0 and w3 >= 0:
                        pix_z = w1 * az + w2 * bz + w3 * cz
                        pix_u = w1 * au + w2 * bu + w3 * cu
                        pix_v = w1 * av + w2 * bv + w3 * cv
                        draw_framebuffer_pixel(px2, py2, tri_mat, pix_u, pix_v, pix_z)

    @custom_block("render mesh scene", warp=True)
    def render_mesh_scene():
        pen_clear()
        horizon = 6 + pitch
        pen_set_color("#02040a")
        fill_rect(-240, horizon, 240, 180, 10)
        pen_set_color("#0c111c")
        fill_rect(-240, -180, 240, horizon, 8)
        for row in range(0, 30):
            yy = horizon - row * 6
            sample_texture(7, row + frame, row, 72 - row)
            pen_set_size(7)
            stroke(-240, yy, 240, yy)
        project_mesh()
        tri_count = len(tris) / 10
        for ti in range(0, tri_count):
            draw_mesh_tri(ti)

    @custom_block("tile at %n %n", warp=True)
    def tile_at(gx, gz):
        tile_out = 1
        if gx >= 0 and gx < map_w and gz >= 0 and gz < map_h:
            tile_out = map[math.floor(gz) * map_w + math.floor(gx)]

    @custom_block("set tile %n %n %n", warp=True)
    def set_tile(gx, gz, val):
        if gx >= 0 and gx < map_w and gz >= 0 and gz < map_h:
            map[math.floor(gz) * map_w + math.floor(gx)] = val

    @custom_block("add door %n %n", warp=True)
    def add_door(dx, dz):
        set_tile(dx, dz, 4)
        doors_x.append(dx)
        doors_z.append(dz)
        doors_open.append(0)
        doors_target.append(0)

    @custom_block("door at %n %n", warp=True)
    def door_at(dx, dz):
        door_index = -1
        door_amount = 0
        for di in range(0, len(doors_x)):
            if doors_x[di] == dx and doors_z[di] == dz:
                door_index = di
                door_amount = doors_open[di]

    @custom_block("build gas station", warp=True)
    def build_gas_station():
        map.clear()
        doors_x.clear()
        doors_z.clear()
        doors_open.clear()
        doors_target.clear()
        props_x.clear()
        props_z.clear()
        props_kind.clear()
        lights_x.clear()
        lights_z.clear()
        for z in range(0, map_h):
            for x in range(0, map_w):
                v = 0
                if x == 0 or z == 0 or x == map_w - 1 or z == map_h - 1:
                    v = 6
                map.append(v)
        # Store shell.
        for x2 in range(4, 14):
            set_tile(x2, 4, 1)
            set_tile(x2, 10, 1)
        for z2 in range(4, 11):
            set_tile(4, z2, 1)
            set_tile(13, z2, 1)
        add_door(8, 10)
        add_door(9, 10)
        add_door(13, 7)
        # Windows, counter, shelves, freezer, restroom block.
        set_tile(5, 4, 3)
        set_tile(6, 4, 3)
        set_tile(11, 4, 3)
        set_tile(12, 4, 3)
        set_tile(5, 6, 4)
        set_tile(6, 6, 4)
        set_tile(8, 6, 4)
        set_tile(9, 6, 4)
        set_tile(11, 8, 2)
        set_tile(12, 8, 2)
        set_tile(12, 9, 2)
        set_tile(5, 9, 5)
        set_tile(6, 9, 5)
        # Pumps, canopy posts, sign, road edge.
        set_tile(3, 13, 5)
        set_tile(4, 13, 5)
        set_tile(13, 13, 5)
        set_tile(14, 13, 5)
        set_tile(3, 12, 4)
        set_tile(14, 12, 4)
        set_tile(8, 2, 9)
        set_tile(9, 2, 9)
        for r in range(11, 15):
            set_tile(1, r, 7)
            set_tile(16, r, 7)
        lights_x.append(8.5)
        lights_z.append(7.2)
        lights_x.append(8.5)
        lights_z.append(12.8)
        lights_x.append(3.5)
        lights_z.append(13.3)
        lights_x.append(14.5)
        lights_z.append(13.3)
        props_x.append(3.5)
        props_z.append(13.5)
        props_kind.append(1)
        props_x.append(14.5)
        props_z.append(13.5)
        props_kind.append(1)
        props_x.append(8.5)
        props_z.append(2.7)
        props_kind.append(2)
        props_x.append(6.1)
        props_z.append(6.4)
        props_kind.append(3)
        props_x.append(11.4)
        props_z.append(8.8)
        props_kind.append(4)
        px = spawn_x
        pz = spawn_z
        pa = 35

    @custom_block("update doors", warp=True)
    def update_doors():
        for di in range(0, len(doors_x)):
            if doors_target[di] == 1:
                if doors_open[di] < 1:
                    doors_open[di] = doors_open[di] + 0.08
            else:
                if doors_open[di] > 0:
                    doors_open[di] = doors_open[di] - 0.08
            if doors_open[di] < 0:
                doors_open[di] = 0
            if doors_open[di] > 1:
                doors_open[di] = 1

    @custom_block("interact doors", warp=True)
    def interact_doors():
        if lock == 0 and key_pressed("e"):
            fx = px + sind(pa) * 0.95
            fz = pz + cosd(pa) * 0.95
            for di in range(0, len(doors_x)):
                if abs((doors_x[di] + 0.5) - fx) < 1.2 and abs((doors_z[di] + 0.5) - fz) < 1.2:
                    if doors_target[di] == 0:
                        doors_target[di] = 1
                    else:
                        doors_target[di] = 0
                    fear = 16
                    lock = 14

    @custom_block("shade from distance %n", warp=True)
    def shade_from_distance(d):
        shade = 112
        if d > 2.5:
            shade = 92
        if d > 4.5:
            shade = 72
        if d > 7:
            shade = 52
        if d > 10:
            shade = 34
        # Fluorescent flicker moves the whole palette, not just an overlay.
        if flicker < 10:
            shade -= 18
        if shade < 20:
            shade = 20

    @custom_block("cast dda %n", warp=True)
    def cast_dda(ray_angle):
        rx = sind(ray_angle)
        rz = cosd(ray_angle)
        cell_x = math.floor(px)
        cell_z = math.floor(pz)
        if abs(rx) < 0.001:
            delta_x = 999
        else:
            delta_x = abs(1 / rx)
        if abs(rz) < 0.001:
            delta_z = 999
        else:
            delta_z = abs(1 / rz)
        if rx < 0:
            step_x = -1
            side_x = (px - cell_x) * delta_x
        else:
            step_x = 1
            side_x = (cell_x + 1 - px) * delta_x
        if rz < 0:
            step_z = -1
            side_z = (pz - cell_z) * delta_z
        else:
            step_z = 1
            side_z = (cell_z + 1 - pz) * delta_z
        hit = 0
        hit_tile = 0
        hit_side = 0
        hit_dist = 14
        for loop in range(0, max_cells):
            if hit == 0:
                if side_x < side_z:
                    side_x += delta_x
                    cell_x += step_x
                    hit_side = 0
                else:
                    side_z += delta_z
                    cell_z += step_z
                    hit_side = 1
                tile_at(cell_x, cell_z)
                if tile_out > 0:
                    passable = 0
                    if tile_out == 4:
                        door_at(cell_x, cell_z)
                        if door_amount > 0.62:
                            passable = 1
                    if passable == 0:
                        hit = 1
                        hit_tile = tile_out
                        if hit_side == 0:
                            hit_dist = (cell_x - px + (1 - step_x) / 2) / rx
                            hit_u = math.floor((pz + hit_dist * rz) * 24) % 24
                        else:
                            hit_dist = (cell_z - pz + (1 - step_z) / 2) / rz
                            hit_u = math.floor((px + hit_dist * rx) * 24) % 24
                        hit_dist = hit_dist * cosd(ray_angle - pa)
                        hit_x = cell_x
                        hit_z = cell_z
        if hit_dist < 0.08:
            hit_dist = 0.08

    @custom_block("draw textured column %n %n %n %n", warp=True)
    def draw_textured_column(screen_x, top, bottom, mat):
        if top > 178:
            top = 178
        if bottom < -178:
            bottom = -178
        if bottom < top:
            shade_from_distance(hit_dist)
            pen_set_size(col_step + 1)
            wall_h = top - bottom
            seg = wall_h / 8
            if seg < 4:
                seg = 4
            for part in range(0, 8):
                vy1 = bottom + part * seg
                vy2 = bottom + (part + 1) * seg
                sample_texture(mat, hit_u, part * 3, shade)
                stroke(screen_x, vy1, screen_x, vy2)
            if hit_tile == 4:
                pen_set_color("#0b0f16")
                pen_set_size(1)
                stroke(screen_x - col_step / 2, bottom, screen_x - col_step / 2, top)
                if door_amount > 0:
                    pen_set_color("#facc15")
                    stroke(screen_x, top - 12, screen_x, top - 5)

    @custom_block("draw sky ceiling floor", warp=True)
    def draw_sky_ceiling_floor():
        pen_set_color("#02040a")
        fill_rect(-240, horizon, 240, 180, 10)
        pen_set_color("#0c111c")
        fill_rect(-240, -180, 240, horizon, 8)
        # Ceiling panels.
        pen_set_size(2)
        for cy in range(horizon + 18, 174, 18):
            sample_texture(9, cy, frame, 74)
            stroke(-240, cy, 240, cy)
        # Perspective floor strips with asphalt/concrete texture.
        for row in range(0, 34):
            yy = horizon - row * 6
            dist_row = 120 / (row + 5)
            sample_texture(7, row + frame, math.floor(dist_row), 72 - row)
            pen_set_size(7)
            stroke(-240, yy, 240, yy)
        pen_set_color("#facc15")
        pen_set_color_param("transparency", 35)
        pen_set_size(2)
        for lane in range(-4, 5):
            lx1 = lane * 18
            ly1 = -178
            lx2 = lane * 9
            ly2 = horizon - 18
            stroke(lx1, ly1, lx2, ly2)
        pen_set_color_param("transparency", 0)

    @custom_block("project point %n %n", warp=True)
    def project_point(wx, wz):
        dx = wx - px
        dz = wz - pz
        side = dx * cosd(pa) - dz * sind(pa)
        forward = dx * sind(pa) + dz * cosd(pa)
        sx = 999
        sy = 999
        if forward > 0.05:
            sx = side / forward * 178
            sy = horizon - 70 / forward

    @custom_block("draw prop %n %n %n", warp=True)
    def draw_prop(wx, wz, kind):
        dx = wx - px
        dz = wz - pz
        dist = math.sqrt(dx * dx + dz * dz)
        project_point(wx, wz)
        if sx > -250 and sx < 250 and dist > 0.2:
            h = 128 / dist
            if h > 190:
                h = 190
            w = h / 3
            if kind == 1:
                sample_texture(5, frame, math.floor(dist * 10), 96)
            if kind == 2:
                sample_texture(9, frame, 0, 100)
            if kind == 3:
                sample_texture(4, frame, math.floor(dist), 78)
            if kind == 4:
                sample_texture(3, frame, math.floor(dist), 86)
            pen_set_size(5)
            for xx in range(math.floor(sx - w), math.floor(sx + w), 5):
                stroke(xx, horizon - h, xx, horizon)
            pen_set_color("#05070c")
            pen_set_size(1)
            box(sx - w, horizon - h, sx + w, horizon)

    @custom_block("draw props ordered", warp=True)
    def draw_props_ordered():
        # Hand-bucketed far-to-near. Scratch-friendly and stable enough here.
        for i in range(len(props_x) - 1, -1, -1):
            draw_prop(props_x[i], props_z[i], props_kind[i])

    @custom_block("render 3d", warp=True)
    def render_3d():
        render_mesh_scene()

    @custom_block("try move %n %n", warp=True)
    def try_move(dx, dz):
        nx = px + dx
        nz = pz + dz
        tile_at(math.floor(nx), math.floor(pz))
        can_x = 0
        if tile_out == 0:
            can_x = 1
        if tile_out == 4:
            door_at(math.floor(nx), math.floor(pz))
            if door_amount > 0.62:
                can_x = 1
        if can_x == 1:
            px = nx
        tile_at(math.floor(px), math.floor(nz))
        can_z = 0
        if tile_out == 0:
            can_z = 1
        if tile_out == 4:
            door_at(math.floor(px), math.floor(nz))
            if door_amount > 0.62:
                can_z = 1
        if can_z == 1:
            pz = nz

    @custom_block("update player", warp=True)
    def update_player():
        speed = 0.058
        if key_pressed("space"):
            speed = 0.094
        if key_pressed("left"):
            pa -= 3.4
        if key_pressed("right"):
            pa += 3.4
        if key_pressed("up"):
            pitch += 1.2
        if key_pressed("down"):
            pitch -= 1.2
        if pitch > 32:
            pitch = 32
        if pitch < -32:
            pitch = -32
        mx = 0
        mz = 0
        if key_pressed("w"):
            mx += sind(pa) * speed
            mz += cosd(pa) * speed
        if key_pressed("s"):
            mx -= sind(pa) * speed
            mz -= cosd(pa) * speed
        if key_pressed("a"):
            mx -= cosd(pa) * speed
            mz += sind(pa) * speed
        if key_pressed("d"):
            mx += cosd(pa) * speed
            mz -= sind(pa) * speed
        try_move(mx, mz)
        interact_doors()

    @custom_block("draw overlay", warp=True)
    def draw_overlay():
        if fear > 0:
            pen_set_color("#e11d48")
            pen_set_color_param("transparency", 40)
            pen_set_size(8)
            box(-238, -178, 238, 178)
            pen_set_color_param("transparency", 0)
        pen_set_color("#dbeafe")
        pen_set_size(1)
        stroke(-8, 0, 8, 0)
        stroke(0, -8, 0, 8)
        pen_set_color("#22c55e")
        pen_set_size(2)
        stroke(-232, -166, -184, -166)
        if message > 0:
            pen_set_color("#facc15")
            pen_set_size(2)
            box(-120, -154, 120, -128)

    @custom_block("draw glyph %n %n %n", warp=True)
    def draw_glyph(code, gx, gy):
        # Seven-segment-ish pen font. Codes: 1=M,2=I,3=D,4=N,5=T,6=S,
        # 7=E,8=R,9=V,10=C,11=G,12=A,13=O.
        pen_set_size(4)
        if code == 1:
            stroke(gx, gy, gx, gy + 36)
            stroke(gx + 24, gy, gx + 24, gy + 36)
            stroke(gx, gy + 36, gx + 12, gy + 18)
            stroke(gx + 24, gy + 36, gx + 12, gy + 18)
        if code == 2:
            stroke(gx + 12, gy, gx + 12, gy + 36)
            stroke(gx + 3, gy + 36, gx + 21, gy + 36)
            stroke(gx + 3, gy, gx + 21, gy)
        if code == 3:
            stroke(gx, gy, gx, gy + 36)
            stroke(gx, gy + 36, gx + 18, gy + 30)
            stroke(gx + 18, gy + 30, gx + 18, gy + 6)
            stroke(gx + 18, gy + 6, gx, gy)
        if code == 4:
            stroke(gx, gy, gx, gy + 36)
            stroke(gx, gy + 36, gx + 24, gy)
            stroke(gx + 24, gy, gx + 24, gy + 36)
        if code == 5:
            stroke(gx, gy + 36, gx + 24, gy + 36)
            stroke(gx + 12, gy, gx + 12, gy + 36)
        if code == 6:
            stroke(gx + 22, gy + 36, gx, gy + 36)
            stroke(gx, gy + 36, gx, gy + 18)
            stroke(gx, gy + 18, gx + 22, gy + 18)
            stroke(gx + 22, gy + 18, gx + 22, gy)
            stroke(gx + 22, gy, gx, gy)
        if code == 7:
            stroke(gx + 22, gy + 36, gx, gy + 36)
            stroke(gx, gy + 36, gx, gy)
            stroke(gx, gy + 18, gx + 18, gy + 18)
            stroke(gx, gy, gx + 22, gy)
        if code == 8:
            stroke(gx, gy, gx, gy + 36)
            stroke(gx, gy + 36, gx + 22, gy + 36)
            stroke(gx + 22, gy + 36, gx + 22, gy + 18)
            stroke(gx + 22, gy + 18, gx, gy + 18)
            stroke(gx, gy + 18, gx + 24, gy)
        if code == 9:
            stroke(gx, gy + 36, gx + 12, gy)
            stroke(gx + 24, gy + 36, gx + 12, gy)
        if code == 10:
            stroke(gx + 22, gy + 36, gx, gy + 36)
            stroke(gx, gy + 36, gx, gy)
            stroke(gx, gy, gx + 22, gy)
        if code == 11:
            stroke(gx + 24, gy + 30, gx + 16, gy + 36)
            stroke(gx + 16, gy + 36, gx, gy + 30)
            stroke(gx, gy + 30, gx, gy + 6)
            stroke(gx, gy + 6, gx + 12, gy)
            stroke(gx + 12, gy, gx + 24, gy)
            stroke(gx + 24, gy, gx + 24, gy + 16)
            stroke(gx + 24, gy + 16, gx + 12, gy + 16)
        if code == 12:
            stroke(gx, gy, gx + 12, gy + 36)
            stroke(gx + 24, gy, gx + 12, gy + 36)
            stroke(gx + 6, gy + 17, gx + 18, gy + 17)
        if code == 13:
            box(gx, gy, gx + 24, gy + 36)

    @custom_block("draw title", warp=True)
    def draw_title():
        pen_clear()
        pen_set_color("#030712")
        fill_rect(-240, -180, 240, 180, 10)
        pen_set_color("#ef4444")
        pen_set_size(5)
        box(-220, 56, 220, 128)
        pen_set_color("#f8fafc")
        draw_glyph(1, -188, 76)
        draw_glyph(2, -156, 76)
        draw_glyph(3, -124, 76)
        draw_glyph(4, -92, 76)
        draw_glyph(2, -60, 76)
        draw_glyph(11, -28, 76)
        draw_glyph(12, 4, 76)
        draw_glyph(6, 36, 76)
        draw_glyph(6, 68, 76)
        draw_glyph(5, 100, 76)
        draw_glyph(12, 132, 76)
        draw_glyph(5, 164, 76)
        pen_set_color("#22c55e")
        pen_set_size(3)
        box(-152, -58, 152, -18)
        pen_set_color("#93c5fd")
        box(-152, -118, 152, -82)
        pen_set_color("#facc15")
        pen_set_size(2)
        for x in range(-138, 139, 20):
            stroke(x, -42, x + 10, -34)
        pen_set_color("#64748b")
        pen_set_size(1)
        box(-232, -172, 232, 172)

    @custom_block("draw maker tile %n %n %n", warp=True)
    def draw_maker_tile(gx, gz, val):
        mx = -216 + gx * 24
        my = 154 - gz * 20
        sample_texture(val, gx, gz, 100)
        fill_rect(mx, my - 18, mx + 22, my - 2, 4)
        pen_set_color("#020617")
        pen_set_size(1)
        box(mx, my - 20, mx + 24, my)

    @custom_block("draw maker", warp=True)
    def draw_maker():
        pen_clear()
        pen_set_color("#02040a")
        fill_rect(-240, -180, 240, 180, 10)
        for mz2 in range(0, map_h):
            for mx2 in range(0, map_w):
                tile_at(mx2, mz2)
                draw_maker_tile(mx2, mz2, tile_out)
        mx = -216 + cursor_x * 24
        my = 154 - cursor_z * 20
        pen_set_color("#ffffff")
        pen_set_size(3)
        box(mx - 2, my - 22, mx + 26, my + 2)
        pen_set_color("#22c55e")
        pen_set_size(2)
        box(-236, -172, 236, -132)
        for b in range(0, 10):
            sample_texture(b, b, frame, 100)
            fill_rect(-224 + b * 28, -162, -202 + b * 28, -144, 4)
        maker_dirty = 0

    @custom_block("maker controls", warp=True)
    def maker_controls():
        if lock > 0:
            lock -= 1
        if lock == 0:
            if key_pressed("left") and cursor_x > 1:
                cursor_x -= 1
                lock = 6
                maker_dirty = 1
            if key_pressed("right") and cursor_x < map_w - 2:
                cursor_x += 1
                lock = 6
                maker_dirty = 1
            if key_pressed("up") and cursor_z > 1:
                cursor_z -= 1
                lock = 6
                maker_dirty = 1
            if key_pressed("down") and cursor_z < map_h - 2:
                cursor_z += 1
                lock = 6
                maker_dirty = 1
            if key_pressed("0"):
                brush = 0
                lock = 7
            if key_pressed("1"):
                brush = 1
                lock = 7
            if key_pressed("2"):
                brush = 2
                lock = 7
            if key_pressed("3"):
                brush = 3
                lock = 7
            if key_pressed("4"):
                brush = 4
                lock = 7
            if key_pressed("5"):
                brush = 5
                lock = 7
            if key_pressed("6"):
                brush = 6
                lock = 7
            if key_pressed("7"):
                brush = 7
                lock = 7
            if key_pressed("8"):
                brush = 8
                lock = 7
            if key_pressed("9"):
                brush = 9
                lock = 7
            if key_pressed("space"):
                set_tile(cursor_x, cursor_z, brush)
                if brush == 4:
                    add_door(cursor_x, cursor_z)
                lock = 9
                maker_dirty = 1
            if key_pressed("p"):
                spawn_x = cursor_x + 0.5
                spawn_z = cursor_z + 0.5
                px = spawn_x
                pz = spawn_z
                lock = 10
                maker_dirty = 1

    @custom_block("global controls", warp=True)
    def global_controls():
        if lock > 0:
            lock -= 1
        if lock == 0:
            if key_pressed("g"):
                if mode == 2:
                    mode = 1
                else:
                    mode = 2
                    maker_dirty = 1
                lock = 16
            if key_pressed("r"):
                build_gas_station()
                mode = 1
                lock = 16
            if key_pressed("m"):
                mode = 2
                maker_dirty = 1
                lock = 16

    @custom_block("engine tick", warp=True)
    def engine_tick():
        frame += 1
        flicker = random.randint(0, 100)
        if fear > 0:
            fear -= 1
        if message > 0:
            message -= 1
        global_controls()
        if mode == 0:
            draw_title()
            if key_pressed("space"):
                mode = 1
                lock = 18
            if key_pressed("g"):
                mode = 2
                maker_dirty = 1
                lock = 18
        if mode == 1:
            update_doors()
            update_player()
            render_3d()
            draw_overlay()
        if mode == 2:
            maker_controls()
            if maker_dirty == 1:
                draw_maker()

    @when_flag_clicked
    def run():
        wait(0.15)
        hide()
        pen_up()
        pen_clear()
        draw_title()
        build_texture_atlas()
        clear_renderer_buffers()
        build_gas_station()
        build_scene_mesh()
        mode = 1
        lock = 0
        while True:
            engine_tick()
            wait(0.02)
