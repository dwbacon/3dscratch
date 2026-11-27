"""Structured world data for the gas station horror scene.

The coordinates are renderer-friendly world units:

- x: left/right across the lot and store
- y: height from the floor
- z: depth, with negative z outside near the pumps

This module is intentionally dependency-free so it can be imported by local
tools, copied into the Scratch DSL pipeline, or read directly by a renderer.
"""

WORLD_UNITS = "scratch_world_units"

AREAS = {
    "lot": {
        "name": "Exterior Lot",
        "bounds": (-300, -430, 300, -121),
        "floor": "wet_asphalt",
        "ambient": "wind over empty pumps",
    },
    "store": {
        "name": "Store Floor",
        "bounds": (-160, -120, 160, 180),
        "floor": "dirty_tile",
        "ambient": "buzzing lights and radio static",
    },
    "stockroom": {
        "name": "Stockroom",
        "bounds": (160, 20, 280, 180),
        "floor": "painted_concrete",
        "ambient": "pipes ticking behind the wall",
    },
    "freezer": {
        "name": "Freezer Aisle",
        "bounds": (-280, 20, -160, 180),
        "floor": "cold_tile",
        "ambient": "freezer hum under glass doors",
    },
}

MATERIALS = {
    "blacktop": {"color": "#111111", "roughness": 0.95},
    "curb": {"color": "#6b7280", "roughness": 0.85},
    "brick": {"color": "#7f1d1d", "roughness": 0.75},
    "glass": {"color": "#7dd3fc", "alpha": 0.45, "roughness": 0.12},
    "aluminum": {"color": "#cbd5e1", "roughness": 0.35},
    "tile": {"color": "#4b5563", "roughness": 0.7},
    "counter_wood": {"color": "#6b4423", "roughness": 0.65},
    "shelf_metal": {"color": "#475569", "roughness": 0.55},
    "freezer_blue": {"color": "#93c5fd", "alpha": 0.55, "roughness": 0.18},
    "warning_red": {"color": "#dc2626", "roughness": 0.45},
    "fluorescent": {"color": "#fff7b0", "emissive": 1.0},
    "shadow": {"color": "#020617", "roughness": 1.0},
}

PLAYER_START = {
    "x": 0,
    "y": 0,
    "z": -360,
    "yaw_degrees": 0,
}


def _box_segments(x1, z1, x2, z2):
    return (
        (x1, z1, x2, z1),
        (x2, z1, x2, z2),
        (x2, z2, x1, z2),
        (x1, z2, x1, z1),
    )


def _box_quads(name, x1, y1, z1, x2, y2, z2, material):
    return [
        {
            "id": name + "_front",
            "kind": "quad",
            "material": material,
            "points": ((x1, y1, z1), (x2, y1, z1), (x2, y2, z1), (x1, y2, z1)),
        },
        {
            "id": name + "_back",
            "kind": "quad",
            "material": material,
            "points": ((x2, y1, z2), (x1, y1, z2), (x1, y2, z2), (x2, y2, z2)),
        },
        {
            "id": name + "_left",
            "kind": "quad",
            "material": material,
            "points": ((x1, y1, z2), (x1, y1, z1), (x1, y2, z1), (x1, y2, z2)),
        },
        {
            "id": name + "_right",
            "kind": "quad",
            "material": material,
            "points": ((x2, y1, z1), (x2, y1, z2), (x2, y2, z2), (x2, y2, z1)),
        },
        {
            "id": name + "_top",
            "kind": "quad",
            "material": material,
            "points": ((x1, y2, z1), (x2, y2, z1), (x2, y2, z2), (x1, y2, z2)),
        },
    ]


WALLS = [
    {
        "id": "front_wall_left_glass",
        "area": "store",
        "from": (-160, 0, -120),
        "to": (-36, 0, -120),
        "height": 108,
        "material": "glass",
        "blocks": True,
    },
    {
        "id": "front_wall_right_glass",
        "area": "store",
        "from": (36, 0, -120),
        "to": (160, 0, -120),
        "height": 108,
        "material": "glass",
        "blocks": True,
    },
    {
        "id": "back_wall",
        "area": "store",
        "from": (-160, 0, 180),
        "to": (160, 0, 180),
        "height": 108,
        "material": "brick",
        "blocks": True,
    },
    {
        "id": "left_wall",
        "area": "store",
        "from": (-160, 0, -120),
        "to": (-160, 0, 180),
        "height": 108,
        "material": "brick",
        "blocks": True,
    },
    {
        "id": "right_wall",
        "area": "store",
        "from": (160, 0, -120),
        "to": (160, 0, 180),
        "height": 108,
        "material": "brick",
        "blocks": True,
    },
    {
        "id": "freezer_partition",
        "area": "store",
        "from": (-160, 0, 20),
        "to": (-160, 0, 180),
        "height": 102,
        "material": "freezer_blue",
        "blocks": True,
    },
    {
        "id": "stockroom_partition",
        "area": "store",
        "from": (160, 0, 20),
        "to": (160, 0, 180),
        "height": 102,
        "material": "brick",
        "blocks": True,
    },
    {
        "id": "canopy_back_beam",
        "area": "lot",
        "from": (-235, 126, -315),
        "to": (235, 126, -315),
        "height": 18,
        "material": "warning_red",
        "blocks": False,
    },
]

PUMPS = [
    {
        "id": "pump_1",
        "name": "Pump 1",
        "area": "lot",
        "body_box": (-210, 0, -295, -162, 72, -258),
        "screen": (-201, 48, -296),
        "hose_points": ((-164, 46, -276), (-144, 36, -286), (-151, 9, -266)),
        "trigger": "inspect_pump_1",
        "material": "warning_red",
    },
    {
        "id": "pump_2",
        "name": "Pump 2",
        "area": "lot",
        "body_box": (162, 0, -295, 210, 72, -258),
        "screen": (171, 48, -296),
        "hose_points": ((210, 47, -276), (230, 32, -286), (218, 8, -263)),
        "trigger": "inspect_pump_2",
        "material": "warning_red",
    },
    {
        "id": "pump_3_dead",
        "name": "Dead Pump",
        "area": "lot",
        "body_box": (-28, 0, -340, 28, 64, -305),
        "screen": (-18, 44, -341),
        "hose_points": ((28, 40, -322), (44, 18, -338), (35, 4, -304)),
        "trigger": "inspect_dead_pump",
        "material": "shadow",
    },
]

SHELVES = [
    {
        "id": "snack_shelf_left",
        "name": "Snack Shelf",
        "area": "store",
        "box": (-130, 0, 15, -28, 52, 45),
        "aisle_side": "left",
        "items": ("chips", "motor_oil", "empty_hooks"),
        "trigger": "search_snack_shelf",
    },
    {
        "id": "snack_shelf_center",
        "name": "Center Shelf",
        "area": "store",
        "box": (-128, 0, 78, -24, 52, 108),
        "aisle_side": "left",
        "items": ("candy", "battery_rack", "missing_flashlight"),
        "trigger": "search_center_shelf",
    },
    {
        "id": "counter",
        "name": "Checkout Counter",
        "area": "store",
        "box": (48, 0, -12, 142, 54, 28),
        "aisle_side": "right",
        "items": ("register", "service_bell", "security_key_hook"),
        "trigger": "search_counter",
    },
    {
        "id": "freezer_cases",
        "name": "Freezer Cases",
        "area": "store",
        "box": (70, 0, 142, 150, 88, 178),
        "aisle_side": "back",
        "items": ("milk_glass", "one_open_door", "black_ice"),
        "trigger": "inspect_freezers",
    },
    {
        "id": "stockroom_rack",
        "name": "Stockroom Rack",
        "area": "stockroom",
        "box": (190, 0, 56, 250, 90, 170),
        "aisle_side": "right",
        "items": ("cleaning_boxes", "bolt_cutters", "old_schedule"),
        "trigger": "search_stockroom_rack",
    },
]

DOORS = [
    {
        "id": "front_glass_door",
        "name": "Front Glass Door",
        "from_area": "lot",
        "to_area": "store",
        "hinge": (-32, 0, -121),
        "closed_segment": (-32, -121, 32, -121),
        "hit_box": (-46, -150, 46, -105),
        "height": 96,
        "width": 64,
        "locked": False,
        "requires": None,
        "prompt": "Enter store",
        "spawn": (0, 0, -92),
    },
    {
        "id": "stockroom_door",
        "name": "Stockroom Door",
        "from_area": "store",
        "to_area": "stockroom",
        "hinge": (160, 0, 60),
        "closed_segment": (160, 60, 160, 118),
        "hit_box": (140, 46, 184, 132),
        "height": 92,
        "width": 58,
        "locked": False,
        "requires": None,
        "prompt": "Open storage door",
        "spawn": (188, 0, 92),
    },
    {
        "id": "freezer_aisle_door",
        "name": "Freezer Aisle Door",
        "from_area": "store",
        "to_area": "freezer",
        "hinge": (-160, 0, 72),
        "closed_segment": (-160, 72, -160, 128),
        "hit_box": (-184, 58, -140, 142),
        "height": 88,
        "width": 56,
        "locked": False,
        "requires": None,
        "prompt": "Step into freezer aisle",
        "spawn": (-188, 0, 98),
    },
    {
        "id": "rear_exit",
        "name": "Rear Exit",
        "from_area": "stockroom",
        "to_area": "lot",
        "hinge": (230, 0, 180),
        "closed_segment": (206, 180, 254, 180),
        "hit_box": (200, 158, 260, 202),
        "height": 92,
        "width": 48,
        "locked": True,
        "requires": "bolt_cutters",
        "prompt": "Cut chain on rear exit",
        "spawn": (238, 0, -210),
    },
]

LIGHTS = [
    {
        "id": "canopy_left_fluorescent",
        "area": "lot",
        "position": (-115, 122, -312),
        "color": "#fff1a6",
        "radius": 210,
        "intensity": 0.72,
        "flicker": (0, 1, 1, 0, 1, 0),
    },
    {
        "id": "canopy_right_fluorescent",
        "area": "lot",
        "position": (116, 122, -312),
        "color": "#e5bf68",
        "radius": 180,
        "intensity": 0.55,
        "flicker": (1, 0, 1, 1, 0, 0),
    },
    {
        "id": "store_ceiling_front",
        "area": "store",
        "position": (0, 104, -42),
        "color": "#fff7b0",
        "radius": 190,
        "intensity": 0.76,
        "flicker": (1, 1, 1, 0, 1, 1),
    },
    {
        "id": "freezer_cold_spill",
        "area": "store",
        "position": (110, 72, 154),
        "color": "#bfdbfe",
        "radius": 130,
        "intensity": 0.58,
        "flicker": (1, 1, 0, 1, 0, 1),
    },
    {
        "id": "stockroom_bulb",
        "area": "stockroom",
        "position": (220, 92, 102),
        "color": "#fef3c7",
        "radius": 95,
        "intensity": 0.42,
        "flicker": (1, 0, 0, 1, 0, 0),
    },
]

TRIGGERS = [
    {
        "id": "inspect_pump_1",
        "area": "lot",
        "hit_box": (-230, -320, -142, -238),
        "label": "Nozzle hangs loose",
        "event": "pump_nozzle_swings",
        "once": False,
    },
    {
        "id": "inspect_pump_2",
        "area": "lot",
        "hit_box": (142, -320, 230, -238),
        "label": "Receipt printer blinking",
        "event": "receipt_prints_blank",
        "once": False,
    },
    {
        "id": "inspect_dead_pump",
        "area": "lot",
        "hit_box": (-50, -360, 50, -284),
        "label": "Pump display says PAY INSIDE",
        "event": "dead_pump_static",
        "once": True,
    },
    {
        "id": "search_counter",
        "area": "store",
        "hit_box": (34, -28, 156, 44),
        "label": "Register drawer is stuck open",
        "event": "find_security_key_hook",
        "once": True,
    },
    {
        "id": "search_snack_shelf",
        "area": "store",
        "hit_box": (-145, 4, -12, 58),
        "label": "Something moved behind the chips",
        "event": "shelf_rattle",
        "once": False,
    },
    {
        "id": "search_center_shelf",
        "area": "store",
        "hit_box": (-145, 66, -10, 120),
        "label": "The candy hooks are all empty",
        "event": "find_flashlight_gap",
        "once": True,
    },
    {
        "id": "inspect_freezers",
        "area": "store",
        "hit_box": (58, 130, 162, 188),
        "label": "One freezer door is not fully shut",
        "event": "freezer_breath",
        "once": False,
    },
    {
        "id": "search_stockroom_rack",
        "area": "stockroom",
        "hit_box": (178, 40, 266, 184),
        "label": "Bolt cutters are behind old boxes",
        "event": "take_bolt_cutters",
        "once": True,
    },
    {
        "id": "shadow_at_aisle_end",
        "area": "freezer",
        "hit_box": (-262, 132, -174, 190),
        "label": "Do not stare too long",
        "event": "aisle_shadow_notices_player",
        "once": False,
    },
]

COLLISION_SEGMENTS = [
    {
        "id": "store_front_left",
        "from": (-160, -120),
        "to": (-36, -120),
        "blocks": True,
        "source": "wall",
    },
    {
        "id": "store_front_right",
        "from": (36, -120),
        "to": (160, -120),
        "blocks": True,
        "source": "wall",
    },
    {
        "id": "store_back",
        "from": (-160, 180),
        "to": (160, 180),
        "blocks": True,
        "source": "wall",
    },
    {
        "id": "store_left",
        "from": (-160, -120),
        "to": (-160, 180),
        "blocks": True,
        "source": "wall",
    },
    {
        "id": "store_right",
        "from": (160, -120),
        "to": (160, 180),
        "blocks": True,
        "source": "wall",
    },
]

for _door in DOORS:
    if _door["locked"]:
        _x1, _z1, _x2, _z2 = _door["closed_segment"]
        COLLISION_SEGMENTS.append(
            {
                "id": _door["id"] + "_locked",
                "from": (_x1, _z1),
                "to": (_x2, _z2),
                "blocks": True,
                "source": "door",
            }
        )

for _shelf in SHELVES:
    _x1, _y1, _z1, _x2, _y2, _z2 = _shelf["box"]
    for _index, _segment in enumerate(_box_segments(_x1, _z1, _x2, _z2)):
        COLLISION_SEGMENTS.append(
            {
                "id": _shelf["id"] + "_edge_" + str(_index + 1),
                "from": (_segment[0], _segment[1]),
                "to": (_segment[2], _segment[3]),
                "blocks": True,
                "source": "shelf",
            }
        )

for _pump in PUMPS:
    _x1, _y1, _z1, _x2, _y2, _z2 = _pump["body_box"]
    for _index, _segment in enumerate(_box_segments(_x1, _z1, _x2, _z2)):
        COLLISION_SEGMENTS.append(
            {
                "id": _pump["id"] + "_edge_" + str(_index + 1),
                "from": (_segment[0], _segment[1]),
                "to": (_segment[2], _segment[3]),
                "blocks": True,
                "source": "pump",
            }
        )

QUADS = [
    {
        "id": "lot_floor",
        "kind": "quad",
        "material": "blacktop",
        "points": ((-300, 0, -430), (300, 0, -430), (300, 0, -120), (-300, 0, -120)),
    },
    {
        "id": "store_floor",
        "kind": "quad",
        "material": "tile",
        "points": ((-160, 0, -120), (160, 0, -120), (160, 0, 180), (-160, 0, 180)),
    },
    {
        "id": "canopy_roof",
        "kind": "quad",
        "material": "aluminum",
        "points": ((-240, 126, -360), (240, 126, -360), (230, 126, -245), (-230, 126, -245)),
    },
    {
        "id": "front_sign_face",
        "kind": "quad",
        "material": "warning_red",
        "points": ((-86, 86, -126), (86, 86, -126), (86, 114, -126), (-86, 114, -126)),
    },
]

for _wall in WALLS:
    _x1, _y1, _z1 = _wall["from"]
    _x2, _y2, _z2 = _wall["to"]
    _height = _wall["height"]
    QUADS.append(
        {
            "id": _wall["id"],
            "kind": "quad",
            "material": _wall["material"],
            "points": (
                (_x1, 0, _z1),
                (_x2, 0, _z2),
                (_x2, _height, _z2),
                (_x1, _height, _z1),
            ),
        }
    )

for _shelf in SHELVES:
    _x1, _y1, _z1, _x2, _y2, _z2 = _shelf["box"]
    QUADS.extend(_box_quads(_shelf["id"], _x1, _y1, _z1, _x2, _y2, _z2, "shelf_metal"))

for _pump in PUMPS:
    _x1, _y1, _z1, _x2, _y2, _z2 = _pump["body_box"]
    QUADS.extend(_box_quads(_pump["id"], _x1, _y1, _z1, _x2, _y2, _z2, _pump["material"]))

TRIANGLES = [
    {
        "id": "canopy_left_shadow",
        "kind": "triangle",
        "material": "shadow",
        "points": ((-240, 124, -245), (-88, 124, -245), (-196, 18, -122)),
    },
    {
        "id": "canopy_right_shadow",
        "kind": "triangle",
        "material": "shadow",
        "points": ((240, 124, -245), (88, 124, -245), (196, 18, -122)),
    },
    {
        "id": "freezer_spill_triangle",
        "kind": "triangle",
        "material": "freezer_blue",
        "points": ((70, 0, 142), (150, 0, 142), (112, 0, 74)),
    },
    {
        "id": "aisle_shadow_triangle",
        "kind": "triangle",
        "material": "shadow",
        "points": ((-270, 0, 188), (-170, 0, 188), (-220, 78, 154)),
    },
]

RENDER_SURFACES = QUADS + TRIANGLES

WORLD_DATA = {
    "units": WORLD_UNITS,
    "player_start": PLAYER_START,
    "areas": AREAS,
    "materials": MATERIALS,
    "walls": WALLS,
    "pumps": PUMPS,
    "shelves": SHELVES,
    "doors": DOORS,
    "lights": LIGHTS,
    "triggers": TRIGGERS,
    "collision_segments": COLLISION_SEGMENTS,
    "quads": QUADS,
    "triangles": TRIANGLES,
    "render_surfaces": RENDER_SURFACES,
}


def get_world_data():
    """Return the shared structured world data."""
    return WORLD_DATA


def iter_collision_segments(blocking_only=True):
    """Yield 2D collision segments as dictionaries."""
    for segment in COLLISION_SEGMENTS:
        if not blocking_only or segment["blocks"]:
            yield segment


def iter_render_surfaces():
    """Yield renderer-ready triangle and quad dictionaries."""
    for surface in RENDER_SURFACES:
        yield surface


def iter_objects_for_area(area_id):
    """Yield pumps, shelves, doors, lights, and triggers for one area."""
    for pump in PUMPS:
        if pump["area"] == area_id:
            yield pump
    for shelf in SHELVES:
        if shelf["area"] == area_id:
            yield shelf
    for door in DOORS:
        if door["from_area"] == area_id or door["to_area"] == area_id:
            yield door
    for light in LIGHTS:
        if light["area"] == area_id:
            yield light
    for trigger in TRIGGERS:
        if trigger["area"] == area_id:
            yield trigger


def point_in_hit_box(x, z, hit_box):
    """Return True if the x/z point is inside a 2D hit box."""
    x1, z1, x2, z2 = hit_box
    if x1 > x2:
        x1, x2 = x2, x1
    if z1 > z2:
        z1, z2 = z2, z1
    return x >= x1 and x <= x2 and z >= z1 and z <= z2


def find_door_at(area_id, x, z):
    """Find the first door whose hit box contains x/z in the given area."""
    for door in DOORS:
        if door["from_area"] == area_id and point_in_hit_box(x, z, door["hit_box"]):
            return door
    return None


def find_trigger_at(area_id, x, z):
    """Find the first trigger whose hit box contains x/z in the given area."""
    for trigger in TRIGGERS:
        if trigger["area"] == area_id and point_in_hit_box(x, z, trigger["hit_box"]):
            return trigger
    return None


def validate_world_data():
    """Return a list of structural problems; an empty list means usable data."""
    problems = []
    for door in DOORS:
        if door["from_area"] not in AREAS:
            problems.append("door has unknown from_area: " + door["id"])
        if door["to_area"] not in AREAS:
            problems.append("door has unknown to_area: " + door["id"])
    for light in LIGHTS:
        if light["area"] not in AREAS:
            problems.append("light has unknown area: " + light["id"])
    for trigger in TRIGGERS:
        if trigger["area"] not in AREAS:
            problems.append("trigger has unknown area: " + trigger["id"])
    for surface in RENDER_SURFACES:
        point_count = len(surface["points"])
        if surface["kind"] == "quad" and point_count != 4:
            problems.append("quad does not have four points: " + surface["id"])
        if surface["kind"] == "triangle" and point_count != 3:
            problems.append("triangle does not have three points: " + surface["id"])
        if surface["material"] not in MATERIALS:
            problems.append("surface has unknown material: " + surface["id"])
    return problems


__all__ = [
    "AREAS",
    "COLLISION_SEGMENTS",
    "DOORS",
    "LIGHTS",
    "MATERIALS",
    "PLAYER_START",
    "PUMPS",
    "QUADS",
    "RENDER_SURFACES",
    "SHELVES",
    "TRIANGLES",
    "TRIGGERS",
    "WALLS",
    "WORLD_DATA",
    "WORLD_UNITS",
    "find_door_at",
    "find_trigger_at",
    "get_world_data",
    "iter_collision_segments",
    "iter_objects_for_area",
    "iter_render_surfaces",
    "point_in_hit_box",
    "validate_world_data",
]
