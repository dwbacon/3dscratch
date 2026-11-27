with stage(costumes=["assets/backdrop_white.svg"]):
    @when_flag_clicked
    def setup_stage():
        switch_backdrop("backdrop_white")


with sprite("Snake", costumes=["assets/sprite_default.svg"], x=0, y=0):
    def spawn_food():
        found = 0
        while found == 0:
            fx = random.randint(-11, 11) * 20
            fy = random.randint(-8, 8) * 20
            on_snake = 0
            for i in range(len(snake_x)):
                if fx == snake_x[i] and fy == snake_y[i]:
                    on_snake = 1
            if on_snake == 0:
                food_x = fx
                food_y = fy
                found = 1

    def draw_board():
        pen_clear()
        set_effect("color", 0)
        for i in range(len(snake_x)):
            go_to_xy(snake_x[i], snake_y[i])
            pen_stamp()
        set_effect("color", 70)
        go_to_xy(food_x, food_y)
        pen_stamp()
        set_effect("color", 0)

    @when_flag_clicked
    def main():
        snake_x = [0, -20, -40, -60]
        snake_y = [0, 0, 0, 0]
        dir_x = 20
        dir_y = 0
        score = 0
        alive = 1
        food_x = 0
        food_y = 0

        set_size(35)
        set_rotation_style("dont rotate")
        hide()
        show_variable("score")
        spawn_food()

        while True:
            if alive == 0:
                show()
                say("Game over!")
                stop_all()

            new_x = snake_x[0] + dir_x
            new_y = snake_y[0] + dir_y

            if new_x > 220 or new_x < -220 or new_y > 160 or new_y < -160:
                alive = 0

            for i in range(len(snake_x)):
                if new_x == snake_x[i] and new_y == snake_y[i]:
                    alive = 0

            if alive == 1:
                snake_x.insert(0, new_x)
                snake_y.insert(0, new_y)

                if new_x == food_x and new_y == food_y:
                    score += 1
                    spawn_food()
                else:
                    snake_x.pop()
                    snake_y.pop()

                draw_board()
                wait(0.12)

    @when_key_pressed("up")
    def turn_up():
        if alive == 1 and dir_y == 0:
            dir_x = 0
            dir_y = 20

    @when_key_pressed("down")
    def turn_down():
        if alive == 1 and dir_y == 0:
            dir_x = 0
            dir_y = -20

    @when_key_pressed("left")
    def turn_left_key():
        if alive == 1 and dir_x == 0:
            dir_x = -20
            dir_y = 0

    @when_key_pressed("right")
    def turn_right_key():
        if alive == 1 and dir_x == 0:
            dir_x = 20
            dir_y = 0
