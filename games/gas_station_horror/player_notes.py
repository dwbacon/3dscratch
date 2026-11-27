# Player movement helper snippets for the gas station horror walking sim.
# This is intentionally standalone Scratch DSL code so it can compile by itself
# or be copied into the main game controller sprite.

with stage(costumes=["assets/backdrop_white.svg"]):
    @when_flag_clicked
    def setup_world_labels():
        switch_backdrop("backdrop_white")


with sprite("PlayerController", costumes=["assets/sprite_default.svg"], x=0, y=0):
    # Tunables and mutable player state.
    world_x = 0
    world_y = -145
    heading = 0
    look_pitch = 0
    room_id = 0

    walk_speed = 3
    sprint_speed = 5
    creep_speed = 1
    turn_speed = 4
    look_speed = 3
    collision_radius = 14

    # Scratch-friendly scratch variables used by helper blocks.
    move_speed = 0
    move_dx = 0
    move_dy = 0
    forward_x = 0
    forward_y = 1
    right_x = 1
    right_y = 0
    next_x = 0
    next_y = 0
    blocked = 0
    wall_i = 0

    # Axis-aligned collision rectangles. Indexes are Python-style 0-based;
    # the compiler shifts these to Scratch's 1-based list slots.
    wall_left = [-240, 220, -240, -240, -40, 76, 116, -104, -8]
    wall_right = [-220, 240, 240, 240, 40, 92, 132, -88, 8]
    wall_bottom = [-180, -180, -180, 170, -48, -180, -64, 32, 88]
    wall_top = [180, 180, -160, 180, -32, -72, 88, 96, 156]
    wall_count = 9

    @custom_block("reset player movement", warp=True)
    def reset_player_movement():
        world_x = 0
        world_y = -145
        heading = 0
        look_pitch = 0
        room_id = 1
        blocked = 0
        set_rotation_style("dont rotate")
        hide()

    @custom_block("test collision at %n %n", warp=True)
    def test_collision_at(px, py):
        blocked = 0

        # Hard world boundary. Keep this larger than the visible room so
        # hallway/parking-lot workers can extend it without changing the loop.
        if px < -230 + collision_radius:
            blocked = 1
        if px > 230 - collision_radius:
            blocked = 1
        if py < -170 + collision_radius:
            blocked = 1
        if py > 170 - collision_radius:
            blocked = 1

        for wall_i in range(wall_count):
            if px > wall_left[wall_i] - collision_radius:
                if px < wall_right[wall_i] + collision_radius:
                    if py > wall_bottom[wall_i] - collision_radius:
                        if py < wall_top[wall_i] + collision_radius:
                            blocked = 1

    @custom_block("try move by %n %n", warp=True)
    def try_move_by(dx, dy):
        # Move per axis so the player can slide along counters and walls.
        next_x = world_x + dx
        next_y = world_y
        test_collision_at(next_x, next_y)
        if blocked == 0:
            world_x = next_x

        next_x = world_x
        next_y = world_y + dy
        test_collision_at(next_x, next_y)
        if blocked == 0:
            world_y = next_y

    @custom_block("update room from world", warp=True)
    def update_room_from_world():
        # 1: store floor, 2: office, 3: storage, 4: pumps/outside,
        # 0: transition or unknown.
        room_id = 0

        if world_x >= -220 and world_x <= 220:
            if world_y >= -160 and world_y <= -50:
                room_id = 1
        if world_x >= -76 and world_x <= 76:
            if world_y >= -32 and world_y <= 72:
                room_id = 2
        if world_x >= -220 and world_x <= -92:
            if world_y >= 88 and world_y <= 160:
                room_id = 3
        if world_x >= 92 and world_x <= 220:
            if world_y >= -72 and world_y <= 160:
                room_id = 4

    @custom_block("face world point %n %n", warp=True)
    def face_world_point(target_x, target_y):
        # Lightweight compass snap for scripted scares. Fine enough for Scratch
        # without needing atan support in the compiler surface.
        if abs(target_x - world_x) > abs(target_y - world_y):
            if target_x > world_x:
                heading = 90
            else:
                heading = -90
        else:
            if target_y > world_y:
                heading = 0
            else:
                heading = 180

    @custom_block("update player input", warp=True)
    def update_player_input():
        move_dx = 0
        move_dy = 0
        move_speed = walk_speed

        # Space is sprint. C is the slow-creep key for tense indoor movement.
        if key_pressed("space"):
            move_speed = sprint_speed
        if key_pressed("c"):
            move_speed = creep_speed

        if key_pressed("left"):
            heading -= turn_speed
        if key_pressed("right"):
            heading += turn_speed
        if key_pressed("up"):
            look_pitch += look_speed
        if key_pressed("down"):
            look_pitch -= look_speed

        if look_pitch > 55:
            look_pitch = 55
        if look_pitch < -35:
            look_pitch = -35
        if heading > 180:
            heading -= 360
        if heading < -180:
            heading += 360

        forward_x = math.sin(heading)
        forward_y = math.cos(heading)
        right_x = math.cos(heading)
        right_y = -math.sin(heading)

        if key_pressed("w"):
            move_dx += forward_x * move_speed
            move_dy += forward_y * move_speed
        if key_pressed("s"):
            move_dx -= forward_x * move_speed
            move_dy -= forward_y * move_speed
        if key_pressed("d"):
            move_dx += right_x * move_speed
            move_dy += right_y * move_speed
        if key_pressed("a"):
            move_dx -= right_x * move_speed
            move_dy -= right_y * move_speed

        try_move_by(move_dx, move_dy)
        update_room_from_world()

    @when_flag_clicked
    def player_movement_loop():
        reset_player_movement()
        while True:
            update_player_input()
            wait(0.02)
