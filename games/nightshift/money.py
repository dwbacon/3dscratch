"""Money (integrator): Sam is behind on rent. Every module reports cash in/out here.

    money_add(cents, reason)   reason "wage" -> wage bucket, "scratch win" -> wins, else +tips, wages, scratch wins / -drive-offs, refunds, docked pay
    cash                       Sam's money tonight in cents (starts with the wallet)
    RENT_DUE                   what Sam needs by dawn (cents)
    money_log                  last few "+$2.00 tip" lines (HUD toast + ending breakdown)

Totals per reason category feed the ending screen (money_line()).
Store cash in the register is separate (tasks' drawer); this is Sam's own money.
"""

import math

RENT_DUE = 18000                 # $180.00 by morning
WAGE_PER_HOUR = 1150             # $11.50/h, paid at dawn for hours worked
START_CASH = 2300                # $23.00 in the wallet


def money_init():
    global cash, money_tips, money_wins, money_lost, money_bought, money_flash, money_flash_t, money_log, money_wage
    cash = START_CASH
    money_tips = 0
    money_wins = 0
    money_lost = 0
    money_bought = 0
    money_wage = 0
    money_flash = ""
    money_flash_t = 0
    money_log = []


def money_fmt(cents):
    sign = "-" if cents < 0 else ""
    c = abs(round(cents))
    d = math.floor(c / 100)
    r = c % 100
    return sign + "$" + str(d) + "." + ("0" if r < 10 else "") + str(r)


def money_add(cents, reason):
    """reason: a short HUD word ("tip", "drive-off", "refund", "scratch win", "coffee"...)."""
    global cash, money_tips, money_wins, money_lost, money_bought, money_flash, money_flash_t, money_wage
    cash += cents
    if cents >= 0:
        if reason == "scratch win":
            money_wins += cents
        elif reason == "wage":
            money_wage += cents
        else:
            money_tips += cents
        money_flash = "+" + money_fmt(cents) + " " + reason
    else:
        if reason == "bought":
            money_bought -= cents
        else:
            money_lost -= cents
        money_flash = money_fmt(cents) + " " + reason
    money_flash_t = 2.5
    if len(money_log) >= 6:
        money_log.pop(0)
    money_log.append(money_flash)


def money_can_pay(cents):
    return 1 if cash >= cents else 0


def money_update():
    global money_flash_t
    if money_flash_t > 0:
        money_flash_t -= dt


def money_line():
    """One-line breakdown for the ending screen."""
    return ("Cash " + money_fmt(cash) + " / rent " + money_fmt(RENT_DUE) + "   wage " + money_fmt(money_wage) + "  tips " + money_fmt(money_tips)
            + "  wins " + money_fmt(money_wins) + "  docked " + money_fmt(money_lost))


def money_draw():
    """HUD: wallet under the clock (top right), flash on change."""
    if game_state == "playing":
        t = money_fmt(cash)
        draw_text_shadow(t, 228 - text_width(t, 1), 142, 1, 0x9BE08A if cash >= RENT_DUE else 0xE8E8E0, 0x101014)
        if money_flash_t > 0:
            color = 0x9BE08A if money_flash[0] == "+" else 0xFF7A6A
            draw_text_shadow(money_flash, 228 - text_width(money_flash, 1), 130, 1, color, 0x101014)
