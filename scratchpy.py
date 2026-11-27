"""Scratch-Python DSL stubs.

These are compile-time markers for the SB3 compiler. They do not execute real
behavior at runtime. Importing this module is optional but helps editors.
"""

from contextlib import contextmanager
from typing import Callable, Iterable, Optional


def _noop(*_args, **_kwargs):
    raise RuntimeError("Scratch-Python DSL functions are compile-time only")


@contextmanager
def sprite(name: str, costumes: Optional[Iterable[str]] = None, **_kwargs):
    yield


@contextmanager
def stage(costumes: Optional[Iterable[str]] = None, **_kwargs):
    yield


def when_flag_clicked(func: Callable) -> Callable:
    return func


def when_sprite_clicked(func: Callable) -> Callable:
    return func


def when_start_as_clone(func: Callable) -> Callable:
    return func


def when_key_pressed(_key: str):
    def decorator(func: Callable) -> Callable:
        return func
    return decorator


def when_backdrop_switches_to(_name: str):
    def decorator(func: Callable) -> Callable:
        return func
    return decorator


def when_loudness_greater_than(_value: float):
    def decorator(func: Callable) -> Callable:
        return func
    return decorator


def when_timer_greater_than(_value: float):
    def decorator(func: Callable) -> Callable:
        return func
    return decorator


def when_receive(_message: str):
    def decorator(func: Callable) -> Callable:
        return func
    return decorator


def custom_block(_proccode: str, warp: bool = False):
    def decorator(func: Callable) -> Callable:
        return func
    return decorator


# Motion / Looks / Sound / Control / Sensing / Pen / Data stubs
move = _noop
turn_right = _noop
turn_left = _noop
go_to = _noop
go_to_xy = _noop
glide_to_xy = _noop
point_in_direction = _noop
point_towards = _noop
change_x = _noop
set_x = _noop
change_y = _noop
set_y = _noop
bounce_on_edge = _noop
set_rotation_style = _noop

print = _noop
say = _noop
say_for_secs = _noop
think = _noop
think_for_secs = _noop
switch_costume = _noop
next_costume = _noop
switch_backdrop = _noop
switch_backdrop_and_wait = _noop
change_size = _noop
set_size = _noop
change_effect = _noop
set_effect = _noop
clear_graphic_effects = _noop
show = _noop
hide = _noop
go_to_front = _noop
go_back_layers = _noop
go_forward_layers = _noop
go_backward_layers = _noop

play_sound = _noop
play_sound_until_done = _noop
stop_all_sounds = _noop
change_sound_effect = _noop
set_sound_effect = _noop
clear_sound_effects = _noop
change_volume = _noop
set_volume = _noop

broadcast = _noop
broadcast_and_wait = _noop
wait = _noop
wait_until = _noop
stop_all = _noop
stop_this_script = _noop
stop_other_scripts = _noop
create_clone_of = _noop
delete_this_clone = _noop

ask_and_wait = _noop
set_drag_mode = _noop
reset_timer = _noop

x_position = _noop
y_position = _noop
direction = _noop
size = _noop
costume_number = _noop
costume_name = _noop
backdrop_number = _noop
backdrop_name = _noop
volume = _noop

touching = _noop
touching_color = _noop
color_touching_color = _noop
distance_to = _noop
of = _noop
answer = _noop
key_pressed = _noop
mouse_down = _noop
mouse_x = _noop
mouse_y = _noop
loudness = _noop
timer = _noop
current_time = _noop
days_since_2000 = _noop
username = _noop

list_length = _noop
list_item = _noop
list_contains = _noop
list_item_index = _noop

pen_down = _noop
pen_up = _noop
pen_clear = _noop
pen_stamp = _noop
pen_set_color = _noop
pen_change_color = _noop
pen_set_color_param = _noop
pen_change_size = _noop
pen_set_size = _noop

show_variable = _noop
hide_variable = _noop
show_list = _noop
hide_list = _noop
