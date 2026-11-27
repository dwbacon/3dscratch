with stage(costumes=["assets/backdrop_white.svg"]):
    @when_flag_clicked
    def setup_stage():
        switch_backdrop("backdrop_white")


with sprite("Paddle", costumes=["assets/paddle.svg"], x=0, y=-145):
    @when_flag_clicked
    def setup_paddle():
        set_rotation_style("dont rotate")
        set_size(100)
        go_to_xy(0, -145)
        show()

        while True:
            if key_pressed("left"):
                change_x(-12)
            if key_pressed("right"):
                change_x(12)

            if x_position() < -185:
                set_x(-185)
            if x_position() > 185:
                set_x(185)

            wait(0.02)


with sprite("Ball", costumes=["assets/ball.svg"], x=0, y=20):
    def serve():
        go_to_xy(0, 10)
        dx = random.randint(4, 7)
        if random.randint(0, 1) == 0:
            dx = 0 - dx
        dy = random.randint(4, 6)

    @when_flag_clicked
    def play():
        score = 0
        lives = 3
        show_variable("score")
        show_variable("lives")
        set_size(70)
        show()
        serve()
        say_for_secs("Ping Pong!", 1)

        while True:
            change_x(dx)
            change_y(dy)

            if x_position() > 220:
                dx = 0 - dx
            if x_position() < -220:
                dx = 0 - dx
            if y_position() > 165:
                dy = 0 - dy

            if touching("Paddle"):
                if dy < 0:
                    dy = random.randint(5, 8)
                    score += 1
                    if key_pressed("left"):
                        dx = dx - 1
                    if key_pressed("right"):
                        dx = dx + 1

            if y_position() < -175:
                lives -= 1
                if lives <= 0:
                    say("Game over")
                    stop_all()
                serve()

            wait(0.02)
