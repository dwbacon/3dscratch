# Gas station horror world-layout snippets.
# This file is intentionally import-free so pieces can be pasted into the
# Scratch DSL main file or compiled as a standalone data target.

with stage():
    @custom_block("world load layout", warp=True)
    def world_load_layout():
        STAGE_LEFT = -240
        STAGE_RIGHT = 240
        STAGE_TOP = 180
        STAGE_BOTTOM = -180

        AREA_EXTERIOR_LOT = 1
        AREA_STORE = 2
        AREA_BACK_ROOM = 3
        AREA_FREEZER_AISLE = 4

        DOOR_FRONT_GLASS = 1
        DOOR_STORAGE = 2
        DOOR_FREEZER_AISLE = 3
        DOOR_REAR_EXIT = 4

        OBJ_KIND_WALL = 1
        OBJ_KIND_PROP = 2
        OBJ_KIND_SEARCH = 3
        OBJ_KIND_DOOR = 4
        OBJ_KIND_HAZARD = 5
        OBJ_KIND_CLUE = 6

        world_current_area = AREA_EXTERIOR_LOT
        world_spawn_x = -190
        world_spawn_y = -118
        world_exit_x = 218
        world_exit_y = -132
        world_focus_label = ""
        world_found_door_id = 0
        world_found_door_index = -1
        world_found_object_id = 0
        world_found_object_index = -1

        world_area_id = [
            AREA_EXTERIOR_LOT,
            AREA_STORE,
            AREA_BACK_ROOM,
            AREA_FREEZER_AISLE,
        ]
        world_area_name = [
            "Exterior Lot",
            "Gas Station Store",
            "Back Room",
            "Freezer Aisle",
        ]
        world_area_ambient = [
            "wind over empty pumps",
            "buzzing lights and radio static",
            "pipes ticking behind the wall",
            "freezer hum under glass doors",
        ]
        world_area_tint = [
            "#1b2436",
            "#2d3141",
            "#23201c",
            "#162e3c",
        ]
        world_area_floor = [
            "#20242b",
            "#474545",
            "#3a3227",
            "#203b46",
        ]

        world_rect_id = [
            101, 102, 103, 104, 105, 106, 107, 108,
            201, 202, 203, 204, 205, 206, 207, 208, 209,
            301, 302, 303, 304, 305, 306, 307,
            401, 402, 403, 404, 405, 406, 407,
        ]
        world_rect_area = [
            AREA_EXTERIOR_LOT, AREA_EXTERIOR_LOT, AREA_EXTERIOR_LOT, AREA_EXTERIOR_LOT,
            AREA_EXTERIOR_LOT, AREA_EXTERIOR_LOT, AREA_EXTERIOR_LOT, AREA_EXTERIOR_LOT,
            AREA_STORE, AREA_STORE, AREA_STORE, AREA_STORE, AREA_STORE,
            AREA_STORE, AREA_STORE, AREA_STORE, AREA_STORE,
            AREA_BACK_ROOM, AREA_BACK_ROOM, AREA_BACK_ROOM, AREA_BACK_ROOM,
            AREA_BACK_ROOM, AREA_BACK_ROOM, AREA_BACK_ROOM,
            AREA_FREEZER_AISLE, AREA_FREEZER_AISLE, AREA_FREEZER_AISLE,
            AREA_FREEZER_AISLE, AREA_FREEZER_AISLE, AREA_FREEZER_AISLE,
            AREA_FREEZER_AISLE,
        ]
        world_rect_name = [
            "asphalt lot", "night road", "store front", "glass front",
            "pump canopy", "pump island one", "pump island two", "parking stripe",
            "store tile", "front windows", "checkout counter", "snack shelf a",
            "snack shelf b", "middle aisle", "freezer wall", "storage door frame",
            "front door mat", "back concrete", "storage shelves", "breaker wall",
            "office desk", "mop corner", "rear exit frame", "dark hall edge",
            "cold floor", "left freezer cases", "right freezer cases",
            "end cap shelf", "frost patch", "service hatch", "black aisle end",
        ]
        world_rect_x = [
            0, -170, 58, 60, -52, -122, -8, -175,
            0, -62, 92, -96, -20, -56, 162, 210, 58,
            0, -112, 124, 20, -172, 212, -226,
            0, -156, 156, 0, -44, 212, 0,
        ]
        world_rect_y = [
            -22, -154, -82, -68, 82, 6, 6, -76,
            0, 124, -80, 12, 72, -34, 42, -8, -136,
            0, 36, 72, -68, -112, -126, 0,
            0, 24, 24, -122, -40, 100, 142,
        ]
        world_rect_w = [
            480, 150, 266, 166, 360, 58, 58, 92,
            480, 278, 132, 64, 74, 250, 74, 44, 92,
            480, 96, 82, 104, 86, 54, 28,
            480, 72, 72, 132, 92, 42, 420,
        ]
        world_rect_h = [
            316, 52, 128, 56, 50, 74, 74, 6,
            360, 36, 54, 158, 128, 34, 212, 102, 28,
            360, 208, 132, 70, 86, 86, 250,
            360, 258, 258, 54, 46, 82, 24,
        ]
        world_rect_color = [
            "#20242b", "#101217", "#6d6759", "#2e4662",
            "#c0a24b", "#9c2222", "#9c2222", "#d7d2b7",
            "#474545", "#263d55", "#776044", "#915d35",
            "#8c6939", "#6b5b45", "#8fb0bd", "#4b3428", "#26231f",
            "#3a3227", "#695139", "#2b2b31", "#4a3d32", "#384246",
            "#453124", "#141414", "#203b46", "#88b6c6", "#7eabba",
            "#74563b", "#b7dce4", "#334248", "#090d12",
        ]
        world_rect_layer = [
            1, 2, 3, 4, 5, 6, 6, 7,
            1, 2, 6, 5, 5, 5, 4, 7, 8,
            1, 5, 4, 6, 6, 8, 3,
            1, 4, 4, 5, 6, 7, 8,
        ]

        world_object_id = [
            1, 2, 3, 4, 5, 6, 7, 8, 9, 10,
            11, 12, 13, 14, 15, 16, 17, 18, 19, 20,
            21, 22,
        ]
        world_object_area = [
            AREA_EXTERIOR_LOT, AREA_EXTERIOR_LOT, AREA_EXTERIOR_LOT, AREA_EXTERIOR_LOT,
            AREA_STORE, AREA_STORE, AREA_STORE, AREA_STORE, AREA_STORE,
            AREA_STORE, AREA_STORE, AREA_STORE, AREA_BACK_ROOM, AREA_BACK_ROOM,
            AREA_BACK_ROOM, AREA_BACK_ROOM, AREA_BACK_ROOM, AREA_FREEZER_AISLE,
            AREA_FREEZER_AISLE, AREA_FREEZER_AISLE, AREA_FREEZER_AISLE,
            AREA_FREEZER_AISLE,
        ]
        world_object_name = [
            "Pump 1", "Pump 2", "Canopy Sign", "Front Glass Door",
            "Checkout Counter", "Cash Register", "Bell", "Shelf A",
            "Shelf B", "Shelf C", "Freezer Cases", "Storage Door",
            "Storage Rack", "Breaker Box", "Mop Bucket", "Rear Exit Door",
            "Security Monitor", "Left Freezer", "Right Freezer", "Frost Patch",
            "Service Hatch", "Aisle End Shadow",
        ]
        world_object_x = [
            -122, -8, -52, 58, 92, 120, 58, -96, -20, -56, 162, 210,
            -112, 124, -172, 212, 20, -156, 156, -44, 212, 0,
        ]
        world_object_y = [
            6, 6, 116, -136, -80, -68, -110, 12, 72, -34, 42, -8,
            36, 72, -112, -126, -68, 24, 24, -40, 100, 142,
        ]
        world_object_w = [
            58, 58, 170, 78, 132, 24, 20, 64, 74, 250, 74, 44,
            96, 82, 86, 54, 104, 72, 72, 92, 42, 420,
        ]
        world_object_h = [
            74, 74, 24, 28, 54, 18, 18, 158, 128, 34, 212, 102,
            208, 132, 86, 86, 70, 258, 258, 46, 82, 24,
        ]
        world_object_kind = [
            OBJ_KIND_SEARCH, OBJ_KIND_SEARCH, OBJ_KIND_CLUE, OBJ_KIND_DOOR,
            OBJ_KIND_PROP, OBJ_KIND_SEARCH, OBJ_KIND_CLUE, OBJ_KIND_SEARCH,
            OBJ_KIND_SEARCH, OBJ_KIND_PROP, OBJ_KIND_SEARCH, OBJ_KIND_DOOR,
            OBJ_KIND_SEARCH, OBJ_KIND_CLUE, OBJ_KIND_PROP, OBJ_KIND_DOOR,
            OBJ_KIND_CLUE, OBJ_KIND_SEARCH, OBJ_KIND_SEARCH, OBJ_KIND_HAZARD,
            OBJ_KIND_DOOR, OBJ_KIND_HAZARD,
        ]
        world_object_label = [
            "Pump 1: nozzle hangs loose",
            "Pump 2: receipt printer blinking",
            "Canopy sign: letters half-lit",
            "Front door: enter the store",
            "Counter: sightline to the whole shop",
            "Register: drawer stuck open",
            "Bell: it rings by itself",
            "Shelf A: chips and motor oil",
            "Shelf B: empty candy hooks",
            "Shelf C: narrow hiding aisle",
            "Freezer cases: cold breath on glass",
            "Storage door: employee only",
            "Back rack: boxes stacked too high",
            "Breaker box: restore power",
            "Mop bucket: fresh water, no footprints",
            "Rear exit: chained from outside",
            "Monitor: camera feed loops",
            "Left freezer: milk and black ice",
            "Right freezer: one door ajar",
            "Frost patch: footprints stop here",
            "Service hatch: maintenance crawlspace",
            "Aisle end: do not stare too long",
        ]

        world_door_id = [
            DOOR_FRONT_GLASS,
            DOOR_STORAGE,
            DOOR_FREEZER_AISLE,
            DOOR_REAR_EXIT,
        ]
        world_door_name = [
            "Front Glass Door",
            "Storage Door",
            "Freezer Aisle",
            "Rear Exit Door",
        ]
        world_door_from_area = [
            AREA_EXTERIOR_LOT,
            AREA_STORE,
            AREA_STORE,
            AREA_BACK_ROOM,
        ]
        world_door_to_area = [
            AREA_STORE,
            AREA_BACK_ROOM,
            AREA_FREEZER_AISLE,
            AREA_EXTERIOR_LOT,
        ]
        world_door_x = [
            58,
            210,
            162,
            212,
        ]
        world_door_y = [
            -136,
            -8,
            42,
            -126,
        ]
        world_door_w = [
            78,
            44,
            74,
            54,
        ]
        world_door_h = [
            34,
            102,
            212,
            86,
        ]
        world_door_locked = [
            0,
            0,
            0,
            1,
        ]
        world_door_required_item = [
            "",
            "",
            "",
            "bolt cutters",
        ]
        world_door_prompt = [
            "Enter store",
            "Open storage door",
            "Step into freezer aisle",
            "Cut chain on rear exit",
        ]

        world_label_id = [
            1, 2, 3, 4, 5, 6, 7, 8,
            9, 10, 11, 12, 13, 14, 15,
        ]
        world_label_area = [
            AREA_EXTERIOR_LOT, AREA_EXTERIOR_LOT, AREA_EXTERIOR_LOT,
            AREA_STORE, AREA_STORE, AREA_STORE, AREA_STORE, AREA_STORE,
            AREA_BACK_ROOM, AREA_BACK_ROOM, AREA_BACK_ROOM, AREA_BACK_ROOM,
            AREA_FREEZER_AISLE, AREA_FREEZER_AISLE, AREA_FREEZER_AISLE,
        ]
        world_label_text = [
            "LOT",
            "PUMP 1",
            "PUMP 2",
            "COUNTER",
            "SHELVES",
            "FREEZER",
            "STORAGE",
            "EXIT",
            "BACK ROOM",
            "BREAKER",
            "REAR EXIT",
            "CAMERA",
            "FREEZER AISLE",
            "SERVICE HATCH",
            "SHADOW",
        ]
        world_label_x = [
            -210, -122, -8, 92, -96, 162, 210, 58,
            -168, 124, 212, 20, -160, 212, 0,
        ]
        world_label_y = [
            140, 60, 60, -38, 102, 156, 58, -112,
            142, 142, -70, -28, 152, 152, 116,
        ]
        world_label_size = [
            70, 45, 45, 55, 50, 50, 50, 45,
            55, 45, 45, 45, 55, 45, 50,
        ]

        broadcast("world_layout_ready")

    @custom_block("world select area %n", warp=True)
    def world_select_area(area_id):
        world_selected_area_id = area_id
        world_selected_area_index = -1
        world_selected_area_name = ""
        world_selected_area_ambient = ""
        world_selected_area_tint = "#000000"
        world_selected_area_floor = "#000000"

        for world_area_i in range(len(world_area_id)):
            if world_area_id[world_area_i] == area_id:
                world_selected_area_index = world_area_i
                world_selected_area_name = world_area_name[world_area_i]
                world_selected_area_ambient = world_area_ambient[world_area_i]
                world_selected_area_tint = world_area_tint[world_area_i]
                world_selected_area_floor = world_area_floor[world_area_i]

    @custom_block("world select rect %n", warp=True)
    def world_select_rect(rect_index):
        world_selected_rect_id = world_rect_id[rect_index]
        world_selected_rect_area = world_rect_area[rect_index]
        world_selected_rect_name = world_rect_name[rect_index]
        world_selected_rect_x = world_rect_x[rect_index]
        world_selected_rect_y = world_rect_y[rect_index]
        world_selected_rect_w = world_rect_w[rect_index]
        world_selected_rect_h = world_rect_h[rect_index]
        world_selected_rect_color = world_rect_color[rect_index]
        world_selected_rect_layer = world_rect_layer[rect_index]

    @custom_block("world select object %n", warp=True)
    def world_select_object(object_index):
        world_selected_object_id = world_object_id[object_index]
        world_selected_object_area = world_object_area[object_index]
        world_selected_object_name = world_object_name[object_index]
        world_selected_object_x = world_object_x[object_index]
        world_selected_object_y = world_object_y[object_index]
        world_selected_object_w = world_object_w[object_index]
        world_selected_object_h = world_object_h[object_index]
        world_selected_object_kind = world_object_kind[object_index]
        world_selected_object_label = world_object_label[object_index]

    @custom_block("world select door %n", warp=True)
    def world_select_door(door_index):
        world_selected_door_id = world_door_id[door_index]
        world_selected_door_name = world_door_name[door_index]
        world_selected_door_from_area = world_door_from_area[door_index]
        world_selected_door_to_area = world_door_to_area[door_index]
        world_selected_door_x = world_door_x[door_index]
        world_selected_door_y = world_door_y[door_index]
        world_selected_door_w = world_door_w[door_index]
        world_selected_door_h = world_door_h[door_index]
        world_selected_door_locked = world_door_locked[door_index]
        world_selected_door_required_item = world_door_required_item[door_index]
        world_selected_door_prompt = world_door_prompt[door_index]

    @custom_block("world select label %n", warp=True)
    def world_select_label(label_index):
        world_selected_label_id = world_label_id[label_index]
        world_selected_label_area = world_label_area[label_index]
        world_selected_label_text = world_label_text[label_index]
        world_selected_label_x = world_label_x[label_index]
        world_selected_label_y = world_label_y[label_index]
        world_selected_label_size = world_label_size[label_index]

    @custom_block("world find door %n %n %n", warp=True)
    def world_find_door(area_id, player_x, player_y):
        world_found_door_id = 0
        world_found_door_index = -1
        world_focus_label = ""

        for world_door_i in range(len(world_door_id)):
            if world_door_from_area[world_door_i] == area_id:
                if abs(player_x - world_door_x[world_door_i]) < world_door_w[world_door_i] / 2:
                    if abs(player_y - world_door_y[world_door_i]) < world_door_h[world_door_i] / 2:
                        world_found_door_index = world_door_i
                        world_found_door_id = world_door_id[world_door_i]
                        world_focus_label = world_door_prompt[world_door_i]

    @custom_block("world find object %n %n %n", warp=True)
    def world_find_object(area_id, player_x, player_y):
        world_found_object_id = 0
        world_found_object_index = -1
        world_focus_label = ""

        for world_object_i in range(len(world_object_id)):
            if world_object_area[world_object_i] == area_id:
                if abs(player_x - world_object_x[world_object_i]) < world_object_w[world_object_i] / 2:
                    if abs(player_y - world_object_y[world_object_i]) < world_object_h[world_object_i] / 2:
                        world_found_object_index = world_object_i
                        world_found_object_id = world_object_id[world_object_i]
                        world_focus_label = world_object_label[world_object_i]

    @custom_block("world set room spawn %n", warp=True)
    def world_set_room_spawn(area_id):
        world_current_area = area_id
        if area_id == AREA_EXTERIOR_LOT:
            world_spawn_x = -190
            world_spawn_y = -118
        else:
            if area_id == AREA_STORE:
                world_spawn_x = 58
                world_spawn_y = -112
            else:
                if area_id == AREA_BACK_ROOM:
                    world_spawn_x = 176
                    world_spawn_y = -18
                else:
                    if area_id == AREA_FREEZER_AISLE:
                        world_spawn_x = 150
                        world_spawn_y = 42

    @when_flag_clicked
    def world_notes_bootstrap():
        world_load_layout()
