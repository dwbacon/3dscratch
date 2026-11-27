# Scratch DSL ambience snippets for the gas-station horror build.
# This is meant to be copied or merged into the main game file by another worker.
# No imports: the compiler recognizes random.randint, decorators, and Scratch calls.

with stage():
    @when_flag_clicked
    def atmosphere_globals():
        threat_meter = 0
        power_level = 100
        event_cooldown = 0
        sting_cooldown = 0
        signage_fault = 0
        signage_phase = 0
        outside_lights_on = 1
        creepy_event_id = 0
        show_variable("threat_meter")
        hide_variable("power_level")
        hide_variable("event_cooldown")
        hide_variable("sting_cooldown")
        hide_variable("signage_fault")
        hide_variable("signage_phase")
        hide_variable("outside_lights_on")
        hide_variable("creepy_event_id")
        broadcast("atmosphere:reset")

    @custom_block("atmo clamp threat", warp=True)
    def atmo_clamp_threat():
        if threat_meter > 100:
            threat_meter = 100
        if threat_meter < 0:
            threat_meter = 0

    @custom_block("atmo add threat %n", warp=True)
    def atmo_add_threat(amount):
        threat_meter += amount
        atmo_clamp_threat()
        if threat_meter > 70:
            broadcast("atmosphere:high_threat")
        else:
            if threat_meter > 35:
                broadcast("atmosphere:uneasy")

    @when_receive("threat:small")
    def threat_small_signal():
        atmo_add_threat(5)

    @when_receive("threat:medium")
    def threat_medium_signal():
        atmo_add_threat(12)

    @when_receive("threat:large")
    def threat_large_signal():
        atmo_add_threat(25)

    @when_receive("atmosphere:reset")
    def atmosphere_soft_reset():
        threat_meter = 0
        power_level = 100
        event_cooldown = 20
        sting_cooldown = 35
        signage_fault = 0
        signage_phase = 0
        outside_lights_on = 1
        creepy_event_id = 0

    @when_flag_clicked
    def threat_decay_loop():
        while True:
            wait(1)
            if threat_meter > 0:
                threat_meter -= 1
                atmo_clamp_threat()
            if event_cooldown > 0:
                event_cooldown -= 1
            if sting_cooldown > 0:
                sting_cooldown -= 1


with sprite("Atmosphere Director", x=0, y=0):
    @custom_block("atmo roll creepy event", warp=True)
    def atmo_roll_creepy_event():
        creepy_event_id = random.randint(1, 6)
        if creepy_event_id == 1:
            broadcast("event:light_flicker")
        if creepy_event_id == 2:
            broadcast("event:sign_glitch")
        if creepy_event_id == 3:
            broadcast("event:door_chime")
        if creepy_event_id == 4:
            broadcast("event:pump_click")
        if creepy_event_id == 5:
            broadcast("event:far_shadow")
        if creepy_event_id == 6:
            broadcast("event:soft_sting")

    @when_flag_clicked
    def director_loop():
        hide()
        while True:
            wait(random.randint(3, 7))
            if event_cooldown == 0:
                if threat_meter > random.randint(12, 85):
                    atmo_roll_creepy_event()
                    event_cooldown = random.randint(8, 18)
                    threat_meter += random.randint(1, 4)

    @when_receive("event:door_chime")
    def door_chime_event():
        set_volume(35)
        play_sound("door_chime")
        broadcast("threat:small")

    @when_receive("event:pump_click")
    def pump_click_event():
        set_volume(28)
        set_sound_effect("pitch", -12)
        play_sound("pump_click")
        clear_sound_effects()
        broadcast("threat:small")

    @when_receive("event:far_shadow")
    def far_shadow_event():
        broadcast("threat:medium")
        if sting_cooldown == 0:
            broadcast("event:soft_sting")


with sprite("Forecourt Light Rig", x=0, y=0):
    @custom_block("light idle hum", warp=True)
    def light_idle_hum():
        if outside_lights_on == 1:
            set_effect("brightness", random.randint(-8, 4))
            set_effect("ghost", random.randint(12, 24))
        else:
            set_effect("brightness", -100)
            set_effect("ghost", 85)

    @custom_block("light flicker %n", warp=True)
    def light_flicker(strength):
        for i in range(strength):
            set_effect("brightness", random.randint(-95, 45))
            set_effect("ghost", random.randint(5, 70))
            wait(0.04)
            set_effect("brightness", random.randint(-30, 8))
            wait(0.06)
        light_idle_hum()

    @when_flag_clicked
    def light_loop():
        hide()
        outside_lights_on = 1
        while True:
            light_idle_hum()
            if random.randint(1, 100) < threat_meter:
                light_flicker(random.randint(2, 6))
                broadcast("threat:small")
            wait(0.3)

    @when_receive("event:light_flicker")
    def scripted_light_flicker():
        light_flicker(random.randint(5, 10))

    @when_receive("atmosphere:high_threat")
    def high_threat_lights():
        power_level -= random.randint(4, 10)
        if power_level < 35:
            outside_lights_on = 0
            light_flicker(8)
            wait(0.6)
            outside_lights_on = 1


with sprite("Gas Station Sign", x=0, y=132):
    @custom_block("sign show phase", warp=True)
    def sign_show_phase():
        clear_graphic_effects()
        set_size(115)
        if signage_fault == 0:
            if signage_phase == 0:
                say("OPEN 24 HOURS")
            if signage_phase == 1:
                say("PUMP 3 READY")
            if signage_phase == 2:
                say("PAY INSIDE")
        else:
            set_effect("color", random.randint(0, 100))
            set_effect("brightness", random.randint(-60, 35))
            if signage_phase == 0:
                say("OP_N 2_ H__RS")
            if signage_phase == 1:
                say("PUMP 3 WATCHES")
            if signage_phase == 2:
                say("PAY INS_DE")

    @when_flag_clicked
    def sign_loop():
        show()
        go_to_front()
        signage_phase = 0
        signage_fault = 0
        while True:
            sign_show_phase()
            signage_phase += 1
            if signage_phase > 2:
                signage_phase = 0
            if random.randint(1, 100) < threat_meter:
                signage_fault = 1
            else:
                signage_fault = 0
            wait(1.4)

    @when_receive("event:sign_glitch")
    def sign_glitch_event():
        signage_fault = 1
        for i in range(8):
            set_effect("ghost", random.randint(0, 65))
            set_effect("brightness", random.randint(-90, 45))
            if i % 2 == 0:
                say("NO SIGNAL")
            else:
                say("STAY IN LIGHT")
            wait(0.08)
        signage_fault = 0
        clear_graphic_effects()
        broadcast("threat:medium")


with sprite("Threat Meter Sprite", x=-205, y=155):
    @custom_block("threat meter looks", warp=True)
    def threat_meter_looks():
        set_size(55 + threat_meter // 2)
        set_effect("color", threat_meter)
        if threat_meter > 70:
            set_effect("brightness", random.randint(-25, 15))
            say("DANGER")
        else:
            if threat_meter > 35:
                set_effect("brightness", random.randint(-12, 10))
                say("UNEASY")
            else:
                clear_graphic_effects()
                say("QUIET")

    @when_flag_clicked
    def threat_meter_loop():
        show()
        go_to_front()
        while True:
            threat_meter_looks()
            wait(0.25)


with sprite("Subtle Sting", x=0, y=0):
    @custom_block("soft visual sting %n", warp=True)
    def soft_visual_sting(level):
        show()
        go_to_front()
        set_size(220)
        set_effect("ghost", 88 - level)
        set_effect("brightness", -70)
        set_effect("color", random.randint(0, 100))
        wait(0.05)
        set_effect("ghost", 100)
        hide()

    @when_flag_clicked
    def sting_setup():
        hide()
        set_volume(30)
        sting_cooldown = 20

    @when_receive("event:soft_sting")
    def soft_sting_event():
        if sting_cooldown == 0:
            sting_cooldown = random.randint(25, 45)
            set_volume(22 + threat_meter // 5)
            set_sound_effect("pitch", -30)
            play_sound("creepy_sting")
            clear_sound_effects()
            soft_visual_sting(12)
            broadcast("threat:small")

    @when_receive("atmosphere:high_threat")
    def high_threat_sting_hint():
        if sting_cooldown < 8:
            sting_cooldown = 8
