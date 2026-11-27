"""Art agent check: art.py constants + walls/floors/decals load through the compiler."""
from ..art import *

WALLS = sprite_sheet("../assets/walls.png", TEX, TEX)
FLOORS = sprite_sheet("../assets/floors.png", TEX, TEX)
DECALS = sprite_sheet("../assets/decals.png", TEX, TEX)

with sprite("ArtTest"):
    @when_flag_clicked
    def main():
        print(len(WALLS), N_WALL_TILES * TEX * TEX, len(FLOORS), len(DECALS), len(TILE_BANDS), len(ACT3_TILE),
              N_DECOR, TYPE_FLOOR_TILE[13], TYPE_CEIL_TILE[11])
