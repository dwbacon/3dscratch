with stage(costumes=["assets/backdrop_white.svg"]):
    @when_flag_clicked
    def setup_stage():
        switch_backdrop("backdrop_white")


with sprite("DoorSystem", costumes=["assets/sprite_default.svg"], x=0, y=0, visible=False):
    def setup_doors():
        # door_state: 0 closed, 1 opening, 2 open, 3 closing.
        # door_anim is 0..10 for renderer/costume code to read later.
        door_x = [-94, 118, 6]
        door_y = [18, 44, -94]
        door_half_w = [18, 28, 34]
        door_half_h = [48, 16, 14]
        door_prompt_range = [54, 48, 42]
        door_state = [0, 0, 0]
        door_anim = [0, 0, 0]
        nearest_door = -1
        nearest_gap = 999
        candidate_gap = 999
        door_blocked = 0
        move_blocked = 0
        player_radius = 14
        next_player_x = 0
        next_player_y = 0
        player_x = 0
        player_y = -130
        player_dx = 0
        player_dy = 0
        interaction_prompt = 0

    def find_nearest_door():
        nearest_door = -1
        nearest_gap = 999
        for i in range(len(door_x)):
            candidate_gap = abs(player_x - door_x[i]) + abs(player_y - door_y[i])
            if candidate_gap <= door_prompt_range[i]:
                if candidate_gap < nearest_gap:
                    nearest_gap = candidate_gap
                    nearest_door = i

        if nearest_door < 0:
            interaction_prompt = 0
        else:
            interaction_prompt = 1

    def request_door_toggle():
        if nearest_door >= 0:
            if door_state[nearest_door] == 0:
                door_state[nearest_door] = 1
                broadcast("door_opening")
            else:
                if door_state[nearest_door] == 2:
                    door_state[nearest_door] = 3
                    broadcast("door_closing")

    def animate_doors():
        for i in range(len(door_x)):
            if door_state[i] == 1:
                door_anim[i] = door_anim[i] + 2
                if door_anim[i] >= 10:
                    door_anim[i] = 10
                    door_state[i] = 2

            if door_state[i] == 3:
                door_anim[i] = door_anim[i] - 2
                if door_anim[i] <= 0:
                    door_anim[i] = 0
                    door_state[i] = 0

    def door_blocks_point(point_x, point_y, i):
        # Keyboard/proximity rectangles only; no mouse_down, pen, or color hit tests.
        door_blocked = 0
        if door_state[i] == 0 or door_state[i] == 3:
            left_edge = door_x[i] - door_half_w[i] - player_radius
            right_edge = door_x[i] + door_half_w[i] + player_radius
            bottom_edge = door_y[i] - door_half_h[i] - player_radius
            top_edge = door_y[i] + door_half_h[i] + player_radius
            if point_x >= left_edge and point_x <= right_edge:
                if point_y >= bottom_edge and point_y <= top_edge:
                    door_blocked = 1

    def apply_door_blocking():
        move_blocked = 0
        for i in range(len(door_x)):
            door_blocks_point(next_player_x, next_player_y, i)
            if door_blocked == 1:
                move_blocked = 1

    def try_player_step():
        next_player_x = player_x + player_dx
        next_player_y = player_y + player_dy
        apply_door_blocking()
        if move_blocked == 0:
            player_x = next_player_x
            player_y = next_player_y
        else:
            broadcast("door_bump")

    def read_keyboard_step():
        player_dx = 0
        player_dy = 0
        if key_pressed("left") or key_pressed("a"):
            player_dx = -4
        if key_pressed("right") or key_pressed("d"):
            player_dx = 4
        if key_pressed("up") or key_pressed("w"):
            player_dy = 4
        if key_pressed("down") or key_pressed("s"):
            player_dy = -4

    @when_flag_clicked
    def run_door_helpers():
        setup_doors()
        hide()
        while True:
            read_keyboard_step()
            try_player_step()
            find_nearest_door()
            animate_doors()
            wait(0.03)

    @when_key_pressed("e")
    def interact_with_nearest_door():
        find_nearest_door()
        request_door_toggle()
