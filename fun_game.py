with stage(costumes=["assets/backdrop_white.svg"]):
    @when_flag_clicked
    def setup_stage():
        switch_backdrop("backdrop_white")


with sprite("Player", costumes=["assets/sprite_cat.svg"], x=0, y=-140):
    @when_flag_clicked
    def setup_player():
        score = 0
        lives = 3
        game_over = 0
        show_variable("score")
        show_variable("lives")
        set_size(60)
        set_rotation_style("dont rotate")
        go_to_xy(0, -140)
        show()
        say_for_secs("Catch the stars!", 2)

    @when_flag_clicked
    def player_loop():
        while True:
            if game_over == 1:
                say("Game over!")
                stop_all()

            if key_pressed("left"):
                change_x(-8)
            if key_pressed("right"):
                change_x(8)

            if x_position() < -220:
                set_x(-220)
            if x_position() > 220:
                set_x(220)

            wait(0.02)

    @when_receive("caught")
    def on_caught():
        score += 1
        if score % 10 == 0:
            broadcast("speed_up")

    @when_receive("miss")
    def on_miss():
        lives -= 1
        if lives <= 0:
            game_over = 1
            broadcast("game_over")


with sprite("Star", costumes=["assets/sprite_default.svg"]):
    @when_flag_clicked
    def setup_star():
        speed = 4
        game_over = 0
        is_clone = 0
        hide()
        set_size(30)
        wait(0.1)

        while True:
            if game_over == 1:
                stop_this_script()
            create_clone_of("myself")
            wait(random.randint(6, 14) / 10)

    @when_receive("speed_up")
    def on_speed_up():
        if is_clone == 0:
            speed += 1

    @when_receive("game_over")
    def on_game_over():
        if is_clone == 0:
            game_over = 1

    @when_start_as_clone
    def fall():
        is_clone = 1
        go_to_xy(random.randint(-220, 220), 180)
        set_effect("color", random.randint(0, 100))
        show()

        while True:
            change_y(-speed)

            if touching("Player"):
                broadcast("caught")
                delete_this_clone()

            if y_position() < -180:
                broadcast("miss")
                delete_this_clone()

            wait(0.02)
