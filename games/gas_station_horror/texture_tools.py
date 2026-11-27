"""Small procedural texture tables for Scratch pen/stamp rendering.

The helpers in this file return plain Python dictionaries with:

- ``palette``: RGB tuples.
- ``pixels``: rows of palette indexes.
- ``colors``: rows of RGB tuples, convenient for pen color changes.
- ``numbers``: rows of ``0xRRGGBB`` integer colors.

Everything is deterministic and dependency-free so generated tables can be
copied into Scratch DSL code or used directly by a lightweight renderer.
"""

TEXTURE_NAMES = (
    "asphalt",
    "concrete",
    "wall_tiles",
    "glass",
    "metal",
    "neon_sign",
)


def make_texture(name, width=16, height=16, seed=0):
    """Return a texture table dictionary for one supported texture name."""
    if width <= 0 or height <= 0:
        raise ValueError("width and height must be positive")

    if name == "asphalt":
        palette, pixels = _asphalt(width, height, seed)
    elif name == "concrete":
        palette, pixels = _concrete(width, height, seed)
    elif name == "wall_tiles":
        palette, pixels = _wall_tiles(width, height, seed)
    elif name == "glass":
        palette, pixels = _glass(width, height, seed)
    elif name == "metal":
        palette, pixels = _metal(width, height, seed)
    elif name == "neon_sign":
        palette, pixels = _neon_sign(width, height, seed)
    else:
        raise ValueError("unknown texture: " + repr(name))

    colors = _indexes_to_colors(palette, pixels)
    return {
        "name": name,
        "width": width,
        "height": height,
        "palette": palette,
        "pixels": pixels,
        "colors": colors,
        "numbers": _colors_to_numbers(colors),
    }


def make_all_textures(width=16, height=16, seed=0):
    """Return all built-in texture tables keyed by texture name."""
    return {
        name: make_texture(name, width=width, height=height, seed=seed)
        for name in TEXTURE_NAMES
    }


def print_texture(name, width=16, height=16, seed=0, numeric=False):
    """Print a compact ASCII preview or numeric color table for quick checks."""
    texture = make_texture(name, width=width, height=height, seed=seed)
    if numeric:
        for row in texture["numbers"]:
            print(row)
        return

    symbols = " .:-=+*#%@ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for row in texture["pixels"]:
        print("".join(symbols[value % len(symbols)] for value in row))


def _asphalt(width, height, seed):
    palette = _shade_palette((28, 29, 29), (-8, -7, -7), 9)
    palette += [(64, 62, 57), (88, 86, 77), (12, 13, 13)]
    pixels = []
    for y in range(height):
        row = []
        for x in range(width):
            noise = _noise(x, y, seed)
            value = 4 + noise % 5
            if _noise(x * 3, y * 5, seed + 17) > 238:
                value = 9
            if _noise(x * 7 + 2, y * 2, seed + 31) > 246:
                value = 10
            if _is_crack(x, y, seed, width):
                value = 11
            row.append(value)
        pixels.append(row)
    return palette, pixels


def _concrete(width, height, seed):
    palette = _shade_palette((117, 115, 108), (-15, -14, -12), 9)
    palette += [(84, 83, 79), (148, 145, 135), (70, 68, 65)]
    pixels = []
    slab_w = max(5, width // 3)
    slab_h = max(5, height // 3)
    for y in range(height):
        row = []
        for x in range(width):
            grout = x % slab_w == 0 or y % slab_h == 0
            hairline = (x + y * 2 + seed) % 19 == 0 and _noise(x, y, seed) > 90
            speck = _noise(x * 5, y * 3, seed + 7)
            if grout:
                value = 9
            elif hairline:
                value = 11
            elif speck > 245:
                value = 10
            else:
                value = 3 + speck % 5
            row.append(value)
        pixels.append(row)
    return palette, pixels


def _wall_tiles(width, height, seed):
    palette = [
        (178, 189, 184),
        (191, 201, 196),
        (160, 171, 168),
        (126, 137, 136),
        (92, 101, 101),
        (205, 213, 209),
        (135, 148, 145),
        (75, 86, 87),
    ]
    pixels = []
    tile_w = max(4, width // 4)
    tile_h = max(4, height // 4)
    for y in range(height):
        row = []
        for x in range(width):
            grout = x % tile_w == 0 or y % tile_h == 0
            corner_grime = (x % tile_w <= 1 and y % tile_h <= 1)
            drip = x % tile_w == tile_w - 1 and _noise(x, y, seed + 11) > 210
            if grout and corner_grime:
                value = 7
            elif grout:
                value = 4
            elif drip:
                value = 6
            else:
                value = _tile_body_index(x, y, seed)
            row.append(value)
        pixels.append(row)
    return palette, pixels


def _glass(width, height, seed):
    palette = [
        (22, 36, 42),
        (31, 58, 68),
        (45, 83, 96),
        (60, 111, 128),
        (92, 151, 163),
        (137, 198, 204),
        (203, 238, 236),
        (9, 16, 21),
    ]
    pixels = []
    for y in range(height):
        row = []
        for x in range(width):
            vertical = 1 if x % 5 == 0 else 0
            streak = 1 if _noise(x, y * 6, seed + 23) > 216 else 0
            glare = 3 if abs((x - y) - width // 4) <= 1 else 0
            edge = 1 if x in (0, width - 1) or y in (0, height - 1) else 0
            value = 1 + vertical + streak + glare - edge
            if _noise(x * 2, y, seed + 5) < 20:
                value -= 1
            row.append(_clamp(value, 0, 7))
        pixels.append(row)
    return palette, pixels


def _metal(width, height, seed):
    palette = [
        (63, 66, 66),
        (83, 86, 85),
        (103, 107, 105),
        (125, 129, 126),
        (151, 154, 149),
        (177, 179, 171),
        (43, 45, 46),
        (205, 205, 195),
    ]
    pixels = []
    for y in range(height):
        row = []
        for x in range(width):
            band = (x * 3 + _noise(0, y, seed)) % 8
            value = 1 + band // 2
            if y % 6 == 0:
                value = 6
            if (x + 2) % 7 == 0 and (y + 1) % 6 == 0:
                value = 7
            if _noise(x * 4, y, seed + 41) > 240:
                value = _clamp(value - 1, 0, 7)
            row.append(value)
        pixels.append(row)
    return palette, pixels


def _neon_sign(width, height, seed):
    palette = [
        (8, 9, 12),
        (18, 18, 24),
        (48, 19, 43),
        (91, 22, 77),
        (181, 39, 151),
        (255, 73, 208),
        (255, 172, 235),
        (74, 248, 232),
        (178, 255, 248),
        (44, 45, 50),
    ]
    pixels = []
    mid_y = height // 2
    for y in range(height):
        row = []
        for x in range(width):
            border = x in (0, width - 1) or y in (0, height - 1)
            tube = abs(y - mid_y) <= 1 and 2 <= x < width - 2
            zig = abs((x % 8) - 3) <= 1 and abs(y - mid_y) <= 3
            glow = abs(y - mid_y) <= 3 and 1 <= x < width - 1
            flicker = _noise(x, y, seed + 53) < 20
            if border:
                value = 9
            elif tube or zig:
                value = 7 if flicker else 8
            elif glow:
                value = 4 + (_noise(x, y, seed + 3) % 3)
            else:
                value = 1 if _noise(x, y, seed) > 80 else 0
            row.append(value)
        pixels.append(row)
    return palette, pixels


def _tile_body_index(x, y, seed):
    shine = (x + y + seed) % 11 == 0
    stain = _noise(x * 3, y * 3, seed + 19) > 236
    if shine:
        return 5
    if stain:
        return 3
    return _noise(x, y, seed) % 3


def _is_crack(x, y, seed, width):
    center = width // 2 + (_noise(0, y, seed + 13) % 5) - 2
    return abs(x - center) == 0 and (y + seed) % 3 != 0


def _shade_palette(base, offset, count):
    palette = []
    middle = count // 2
    for index in range(count):
        step = index - middle
        palette.append((
            _clamp(base[0] + offset[0] * -step, 0, 255),
            _clamp(base[1] + offset[1] * -step, 0, 255),
            _clamp(base[2] + offset[2] * -step, 0, 255),
        ))
    return palette


def _indexes_to_colors(palette, pixels):
    return [[palette[index] for index in row] for row in pixels]


def _colors_to_numbers(colors):
    return [[_rgb_to_number(color) for color in row] for row in colors]


def _rgb_to_number(color):
    return (color[0] << 16) + (color[1] << 8) + color[2]


def _noise(x, y, seed):
    value = x * 374761393 + y * 668265263 + seed * 2246822519
    value = (value ^ (value >> 13)) * 1274126177
    value = value ^ (value >> 16)
    return value & 255


def _clamp(value, low, high):
    return max(low, min(high, value))


if __name__ == "__main__":
    for texture_name in TEXTURE_NAMES:
        print(texture_name)
        print_texture(texture_name, width=16, height=8)
        print("")
