"""How the world moves (REALISM): hinged doors, things that fall and settle, liquids that
spread, the register drawer + receipt, coffee stream, the scratch-ticket tongue, the OPEN
sign's flicker, car headlight pools on the wet asphalt. Called once per frame from
npc_update() (npc.py imports this module), so it runs only while playing.

API (all cheap, safe to call any time after engine_init):
  phys_drop(o, z_from, z_to, vx, vy)   o falls from z_from onto z_to (gravity, bounce, slide)
  phys_knock(o, z_from, z_to, vx, vy, smash)  same, spinning; smash = 1: shatters on impact
  phys_spread(d, r, secs, delay)       decal d grows from a splash to radius r (ease out)
  phys_unfold(o)                       wet-floor A-frame opens
  phys_tear(o)                         scratch-card tongue feeds out and is torn
  phys_delivery(o, k)                  delivery box k is set down (stacked) after k * 1.1 s
Doors: engine.py draws a door cell closed only while door_vis[d] == 0; here door_vis follows
the leaf angle, and a leaf object swings on its hinge. door_open (passable) stays the
game's: the front door is "unlocked" when open, and swings for anyone near it.
"""

import math
import random
from world import *
from engine import *
from kinds3 import *
from models import N_KINDS, MODEL_COUNT
from audio import *

K_LEAF_GLASS, K_LEAF_WOOD, K_LEAF_STEEL, K_RECEIPT_STRIP, K_COFFEE_STREAM = 132, 133, 134, 135, 136
K_KAREN_CROSSED = 137
PH_K_REGISTER, PH_K_COFFEE, PH_K_SIGN, PH_K_WET = 8, 6, 20, 34

# door leaves (MODELS frame: the leaf runs along local +y from the hinge): door id, hinge, closed
# yaw, swing (deg), kind. Front glass pair opens out to the lot, the others into their rooms.
PH_LD = [0, 0, 1, 2, 3, 4]
PH_LX = [21 * CELL, 25 * CELL, 31 * CELL, 33.5 * CELL, 22.5 * CELL, 9 * CELL]
PH_LY = [13.5 * CELL, 13.5 * CELL, 31.5 * CELL, 36 * CELL, 37 * CELL, 42.5 * CELL]
PH_LYAW = [270, 90, 270, 0, 0, 270]
PH_LSW = [-88, 88, 92, -92, -92, 90]
PH_LK = [K_LEAF_GLASS, K_LEAF_GLASS, K_LEAF_WOOD, K_LEAF_WOOD, K_LEAF_WOOD, K_LEAF_STEEL]
PH_NL = 6
PH_FRONT_R2 = 1.7 * 1.7          # anyone this close to the front door (unlocked) opens it
PH_OPEN_T = 0.42                 # s to swing open
PH_CLOSE_T = [1.9, 0.5, 0.5, 0.5, 1.2]   # per door: the front door's closer is slow
PH_GRAV = 9.8
PH_HL_N = 4                      # light pools per car (3 headlight + 1 tail)
PH_HL_S = [1, 1, 1, -1]          # ahead of the nose / behind the tail ...
PH_HL_F = [1.3, 3.7, 6.1, -0.7]  # ... plus this far (m)
PH_HL_R = [0.75, 1.25, 1.75, 0.75]
PH_HL_A = [24, 18, 12, 14]
PH_HL_RGB = [0x9A8C6C, 0x9A8C6C, 0x9A8C6C, 0x901C12]


def phys_init():
    global ph_ready, ph_ef, ph_reg, ph_reg_was, ph_coffee, ph_sign, ph_sign_was, ph_sign_t
    global ph_receipt, ph_rc_t, ph_stream, ph_st_z, ph_lotto, ph_lot_t, ph_front_near
    ph_ready = 1
    ph_ef = eng_frames
    ph_dp = [0] * PH_NL
    ph_lo = []
    for l in range(PH_NL):
        o = spawn_obj(PH_LK[l], PH_LX[l], PH_LY[l], PH_LYAW[l])
        obj_hide[o] = 1
        ph_lo.append(o)
        ph_dp[l] = 1 if door_open[PH_LD[l]] == 1 and PH_LD[l] != 0 else 0
    door_vis = [0] * N_DOORS
    ph_front_near = 0
    # falling things
    ph_fo = []
    ph_fx = []
    ph_fy = []
    ph_fz = []
    ph_fs = []
    ph_fk = []
    ph_fw = []
    # spreading decals
    ph_gd = []
    ph_g0 = []
    ph_gr = []
    ph_gt = []
    ph_gw = []
    # props found once
    ph_reg = phys_find(PH_K_REGISTER)
    ph_reg_was = 0
    ph_coffee = phys_find(PH_K_COFFEE)
    ph_sign = phys_find(PH_K_SIGN)
    ph_sign_was = obj_pose[ph_sign] if ph_sign >= 0 else 0
    ph_sign_t = 0
    ph_receipt = spawn_obj(K_RECEIPT_STRIP, 0, 0, 0)
    obj_hide[ph_receipt] = 1
    ph_rc_t = 0
    ph_stream = spawn_obj(K_COFFEE_STREAM, 0, 0, 0)
    obj_hide[ph_stream] = 1
    ph_st_z = 0
    ph_lotto = phys_find(103)
    ph_lot_t = 0
    # unfolding signs
    ph_uo = []
    ph_ut = []
    # car light pools: decal ids per car slot
    ph_hl = [-1] * (TR_MAX * PH_HL_N)
    # wet lot: lamp reflections under the light poles and the canopy
    for e in range(N_ENVP):
        if ENVP_K[e] == 73:
            d = add_decal(ENVP_X[e], ENVP_Y[e], 2.4, 0x3A3426, 22)
            dec_k[d] = -2
    for k in range(4):
        d = add_decal(PUMP_X[k], PUMP_Y[k], 2.0, 0x2E3438, 20)
        dec_k[d] = -2
    # the canopy's glow smeared on the wet road in front of the lot
    for k in range(3):
        d = add_decal(8.0 + k * 7.0, -2.2, 2.6, 0x3C3A34, 14)
        dec_k[d] = -2


def phys_find(k):
    for i in range(len(obj_k)):
        if obj_k[i] == k:
            return i
    return -1


def ph_ease(p):
    return p * p * (3 - 2 * p)


# --- falling / settling --------------------------------------------------------------

def phys_knock(o, z_from, z_to, vx, vy, smash):
    """o tumbles off something: falls from z_from to the floor z_to with (vx, vy), spinning."""
    for i in range(len(ph_fo)):
        if ph_fo[i] == o:
            ph_fo[i] = -1
    obj_z[o] = z_from
    obj_hide[o] = 0
    ph_fo.append(o)
    ph_fx.append(vx)
    ph_fy.append(vy)
    ph_fz.append(0)
    ph_fs.append(z_to)
    ph_fk.append(smash)
    ph_fw.append(random.uniform(-500, 500) if (vx != 0 or vy != 0) else random.uniform(-40, 40))


def phys_drop(o, z_from, z_to, vx, vy):
    phys_knock(o, z_from, z_to, vx, vy, 0)
    ph_fw[len(ph_fw) - 1] = random.uniform(-60, 60)


def phys_delivery(o, k):
    """Delivery box k (0..5): the driver sets them down two high, one every 1.1 s."""
    obj_x[o] = (4.4 + (k % 3) * 0.95) * CELL + random.uniform(-0.03, 0.03)
    obj_y[o] = (40.0 + (k % 3) * 0.25) * CELL
    obj_yaw[o] = 88 + random.uniform(-6, 6)
    obj_hide[o] = 1
    phys_knock(o, 0.45 + 0.3 * (k // 3), 0.3 * (k // 3), 0, 0, 0)
    ph_fz[len(ph_fz) - 1] = 1.1 * k + 0.6      # delay before it appears (vz slot reused below 0)
    ph_fk[len(ph_fk) - 1] = 2
    ph_fw[len(ph_fw) - 1] = 0


def phys_falls():
    i = 0
    while i < len(ph_fo):
        o = ph_fo[i]
        done = 0
        if o < 0 or obj_k[o] < 0:
            done = 1
        elif ph_fk[i] == 2 and ph_fz[i] > 0:
            ph_fz[i] -= dt                       # delayed set-down
            if ph_fz[i] <= 0:
                ph_fz[i] = 0
                ph_fk[i] = 0
                obj_hide[o] = 0
        else:
            vz = ph_fz[i] - PH_GRAV * dt
            nx = obj_x[o] + ph_fx[i] * dt
            ny = obj_y[o] + ph_fy[i] * dt
            if walkable(nx, ny, 0.05) == 1 or walkable(obj_x[o], obj_y[o], 0.05) == 0:
                obj_x[o] = nx
                obj_y[o] = ny
            else:
                ph_fx[i] = -ph_fx[i] * 0.3
                ph_fy[i] = -ph_fy[i] * 0.3
            obj_yaw[o] = obj_yaw[o] + ph_fw[i] * dt
            z = obj_z[o] + vz * dt
            fl = ph_fs[i]
            if z <= fl:
                z = fl
                if vz < -0.9:
                    if ph_fk[i] == 1:            # glass / bottle: smashes into the spill
                        sfx_at("glass_break", obj_x[o], obj_y[o])
                        free_obj(o)
                        done = 1
                    else:
                        sfx_at("box_drop" if obj_k[o] == 9 else "drop", obj_x[o], obj_y[o])
                    vz = -vz * 0.28
                    ph_fx[i] = ph_fx[i] * 0.55
                    ph_fy[i] = ph_fy[i] * 0.55
                    ph_fw[i] = ph_fw[i] * 0.4
                else:
                    vz = 0
                    # sliding on the floor: friction
                    s = math.sqrt(ph_fx[i] * ph_fx[i] + ph_fy[i] * ph_fy[i])
                    if s < 0.04:
                        done = 1
                    else:
                        f = max(0, s - 3.2 * dt) / s
                        ph_fx[i] = ph_fx[i] * f
                        ph_fy[i] = ph_fy[i] * f
                        ph_fw[i] = ph_fw[i] * f
            if done == 0:
                obj_z[o] = z
                ph_fz[i] = vz
        if done == 1:
            del ph_fo[i]
            del ph_fx[i]
            del ph_fy[i]
            del ph_fz[i]
            del ph_fs[i]
            del ph_fk[i]
            del ph_fw[i]
        else:
            i += 1


# --- liquids -------------------------------------------------------------------------

def phys_spread(d, r, secs, delay):
    """Decal d spreads from a splash (15 %) to radius r over secs (after delay s), easing out."""
    if d < 0:
        return
    dec_r[d] = r * 0.15 if delay <= 0 else 0.001
    ph_gd.append(d)
    ph_g0.append(r * 0.15)
    ph_gr.append(r)
    ph_gt.append(-delay)
    ph_gw.append(secs)


def phys_resize(d, r, secs):
    """Decal d eases from its current radius to r (mop strokes, rain puddles)."""
    if d < 0:
        return
    ph_gd.append(d)
    ph_g0.append(dec_r[d])
    ph_gr.append(r)
    ph_gt.append(0)
    ph_gw.append(secs)


def phys_decals():
    i = 0
    while i < len(ph_gd):
        d = ph_gd[i]
        ph_gt[i] += dt
        t = ph_gt[i]
        if t > 0:
            p = 1 - min(1, t / ph_gw[i])
            dec_r[d] = ph_gr[i] + (ph_g0[i] - ph_gr[i]) * p * p * p
        if t >= ph_gw[i] or dec_a[d] <= 0:
            del ph_gd[i]
            del ph_g0[i]
            del ph_gr[i]
            del ph_gt[i]
            del ph_gw[i]
        else:
            i += 1


# --- props ---------------------------------------------------------------------------

def phys_unfold(o):
    if o < 0:
        return
    obj_anim[o] = 1
    ph_uo.append(o)
    ph_ut.append(0)
    phys_drop(o, 0.25, obj_z[o], 0, 0)


def phys_tear():
    global ph_lot_t
    ph_lot_t = 0.0001


def phys_props():
    global ph_reg_was, ph_rc_t, ph_sign_was, ph_sign_t, ph_st_z, ph_lot_t
    # register drawer: slides out on its runners (pose 1 = open), receipt feeds out of the printer
    r = ph_reg
    if r >= 0:
        want = 1.21 if obj_pose[r] == 1 else 0
        a = obj_anim[r]
        if want > a:
            a = min(want, a + dt * (0.8 + (want - a) * 9))     # spring kick, slows on the stop
        else:
            a = max(want, a - dt * 3.5)
        obj_anim[r] = a
        if obj_pose[r] == 1 and ph_reg_was == 0:
            ph_rc_t = 0.0001
            sfx_at("receipt_print", obj_x[r], obj_y[r])
        ph_reg_was = obj_pose[r]
        if ph_rc_t > 0:
            ph_rc_t += dt
            o = ph_receipt
            hc = cosd(obj_yaw[r])
            hs = sind(obj_yaw[r])
            obj_x[o] = obj_x[r] - 0.06 * hc + 0.16 * hs
            obj_y[o] = obj_y[r] - 0.06 * hs - 0.16 * hc
            obj_yaw[o] = obj_yaw[r]
            obj_z[o] = obj_z[r] + 0.13 + min(1, ph_rc_t / 1.1) * 0.13
            obj_anim[o] = min(1, ph_rc_t / 1.1)
            obj_hide[o] = 0
            if (obj_pose[r] == 0 and ph_rc_t > 1.3) or ph_rc_t > 6:
                ph_rc_t = 0          # torn off
                obj_hide[o] = 1
    # coffee: a thin stream from the brew head into the cup while it brews
    o = ph_stream
    c = task_brew_cup
    if task_brew_t > 0 and c >= 0 and ph_coffee >= 0:
        if ph_st_z <= 0:
            ph_st_z = obj_z[ph_coffee] + 0.46
        ph_st_z = max(obj_z[c] + 0.10, ph_st_z - dt * 2.4)    # the leading drop falls, then it's steady
        obj_x[o] = obj_x[c]
        obj_y[o] = obj_y[c]
        obj_z[o] = ph_st_z
        obj_anim[o] = random.uniform(-1, 1)
        obj_hide[o] = 0
    elif obj_hide[o] == 0:
        obj_z[o] = obj_z[o] - dt * 2.4                  # the tail falls into the cup
        if c < 0 or obj_z[o] < obj_z[c] - 0.25:
            obj_hide[o] = 1
            ph_st_z = 0
    # OPEN sign: the neon stutters when it's switched
    s = ph_sign
    if s >= 0:
        if ph_sign_t > 0:
            ph_sign_t -= dt
            if ph_sign_t <= 0:
                obj_pose[s] = ph_sign_was
            else:
                obj_pose[s] = (1 - ph_sign_was) if random.random() < 0.45 else ph_sign_was
        elif obj_pose[s] != ph_sign_was:
            ph_sign_was = obj_pose[s]
            ph_sign_t = 0.8
    # wet-floor signs unfold
    i = 0
    while i < len(ph_uo):
        ph_ut[i] += dt
        obj_anim[ph_uo[i]] = 1 - ph_ease(min(1, ph_ut[i] / 0.5))
        if ph_ut[i] >= 0.5:
            del ph_uo[i]
            del ph_ut[i]
        else:
            i += 1
    # scratch ticket: the tongue feeds out, then is torn back to the slot
    if ph_lot_t > 0 and ph_lotto >= 0:
        ph_lot_t += dt
        p = ph_lot_t / 0.55
        obj_anim[ph_lotto] = 1.4 * (p if p < 0.7 else max(0, (1 - p) / 0.3))
        if p >= 1:
            ph_lot_t = 0
            obj_anim[ph_lotto] = 0


# --- doors ---------------------------------------------------------------------------

def phys_doors():
    global ph_front_near
    near = 0
    if door_open[0] == 1:
        fx = DOOR_X[0]
        fy = DOOR_Y[0]
        if (px - fx) * (px - fx) + (py - fy) * (py - fy) < PH_FRONT_R2:
            near = 1
        for n in range(len(npc_obj)):
            o = npc_obj[n]
            if o >= 0 and near == 0:
                if obj_hide[o] == 0 and (obj_x[o] - fx) * (obj_x[o] - fx) + (obj_y[o] - fy) * (obj_y[o] - fy) < PH_FRONT_R2:
                    near = 1
    if near == 1 and ph_front_near == 0 and ph_dp[0] < 0.05:
        sfx_at("door_chime", DOOR_X[0], DOOR_Y[0])
    ph_front_near = near
    for l in range(PH_NL):
        d = PH_LD[l]
        want = door_open[d]
        if d == 0:
            want = near
        p = ph_dp[l]
        if want == 1:
            p = min(1, p + dt / PH_OPEN_T)
        elif p > 0:
            p = max(0, p - dt / PH_CLOSE_T[d])
            if p == 0 and d == 0 and l == 0:
                sfx_at("door_close", DOOR_X[0], DOOR_Y[0])
        ph_dp[l] = p
        o = ph_lo[l]
        if p > 0:
            # front door: the closer brings it back fast, then eases the last bit to the latch
            e = ph_ease(p) if (d != 0 or want == 1) else p * (2 - p)
            obj_yaw[o] = PH_LYAW[l] + PH_LSW[l] * e
            obj_hide[o] = 0
        else:
            obj_hide[o] = 1
    for d in range(N_DOORS):
        door_vis[d] = 0
    for l in range(PH_NL):
        if ph_dp[l] > 0:
            door_vis[PH_LD[l]] = 1


# --- cars: headlight pools on the wet asphalt, taillight glow ------------------------

def phys_cars():
    for c in range(len(tr_mode)):
        o = tr_obj[c]
        lit = 0
        if tr_mode[c] > 0 and obj_k[o] >= 120 and obj_k[o] <= 124 and obj_pose[o] != 1:
            lit = 1
        hc = cosd(obj_yaw[o])
        hs = sind(obj_yaw[o])
        hl = 8.2 if obj_k[o] == 124 else 2.4
        for k in range(PH_HL_N):
            d = ph_hl[c * PH_HL_N + k]
            if lit == 1:
                if d < 0:
                    d = add_decal(0, 0, 1, PH_HL_RGB[k], PH_HL_A[k])
                    dec_k[d] = -2
                    ph_hl[c * PH_HL_N + k] = d
                dec_r[d] = PH_HL_R[k]
                dec_x[d] = obj_x[o] + hc * (hl * PH_HL_S[k] + PH_HL_F[k])
                dec_y[d] = obj_y[o] + hs * (hl * PH_HL_S[k] + PH_HL_F[k])
            elif d >= 0:
                dec_a[d] = 0
                ph_hl[c * PH_HL_N + k] = -1


def phys_update():
    global ph_ef
    if ph_ready != 1 or eng_frames < ph_ef or len(obj_k) <= ph_lo[0] or obj_k[ph_lo[0]] != K_LEAF_GLASS:
        phys_init()
    ph_ef = eng_frames
    phys_doors()
    phys_falls()
    phys_decals()
    phys_props()
    phys_cars()
