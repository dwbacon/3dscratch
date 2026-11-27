"""Round 3 object kinds (integrator). Reserved ids so every agent can code against
them before the models exist. The 3D MODELS agent builds a model for each id
(models_*.py: a ROUND3 list appended after ENV2 in models.py, padded so index == kind).
A kind with no model yet simply draws nothing.

KIND_USE[k] = 1 marks kinds the crosshair may target for an "[E] ..." action
(tasks' targeting and core's labels use this table, not a 4..20 range).
KIND3_LABEL[k - 99] = floating name shown when you look at it ("" = none).
"""

from models_env import K_TOILET, K_ICE_CHEST, K_MOP_SINK   # existing decor, made usable (add poses)

K3_FIRST = 99

# ---- 99-119: jobs (JOBS agent uses, MODELS builds) ----
K_HEIGHT_MARKS = 99      # story: Danny's pencil height marks on the back-room door frame (MODELS)
K3_SPARE_99 = 99         # (was free) existing K_TOILET is used: pose 0 clean, 1 dirty, 2 clogged
K_SINK_MIRROR = 100      # restroom sink + mirror; pose 0 clean, 1 grime/"wipe me"
K_PAPER_DISP = 101       # toilet paper / towel dispenser; pose 1 = empty
K_SPRAY_BOTTLE = 102     # cleaning spray on the restroom shelf (pick up)
K_LOTTO_CASE = 103       # scratch-card dispenser behind the counter
K_SCRATCH_CARD = 104     # a single card (on counter / held)
K_HOTDOG_ROLLER = 105    # roller grill on the counter; pose 1 = empty/burnt
K_COFFEE_POT = 106       # spare pot on the coffee warmer; pose 1 = empty
K_POLAROID = 107         # story card: pose 0 polaroid, 2 deputy's card, 3 punch card, 4 memorial card, 5 cooler sticker (MODELS)
K3_SPARE_107 = 107       # (was free) existing K_ICE_CHEST is used: pose 1 = empty
K_LITTER = 108           # cup/wrapper on the lot (pick up)
K_WIND_BUCKET = 109      # squeegee bucket at a pump island; pose 1 = empty
K_PUMP_PANEL = 110       # pump authorization console on the counter
K_CIG_RACK = 111         # cigarette wall behind the register (restock)
K_WITNESS_POSTER = 112   # story paper on a wall: pose 0 witness poster, 2 hit-and-run flyer, 3 drawing, 4 missing (MODELS)
K3_SPARE_112 = 112       # (was free) existing K_MOP_SINK is used: dump/refill mop water
K_PHONE2 = 113           # (spare) second phone / intercom
K_VOMIT = 114            # vomit puddle model (restroom/aisle), mop it
K_FOOTPRINTS = 115       # muddy footprints trail
K_GRAFFITI = 116         # marker graffiti on restroom stall (wipe)
K_PLUNGER = 117
K_RAG = 118
K_BROOM = 119

# ---- 120-139: road + traffic (TRAFFIC agent uses) ----
K_CAR_SEDAN = 120
K_CAR_PICKUP = 121
K_CAR_MINIVAN = 122
K_CAR_HATCH = 123
K_TRUCK_SEMI = 124       # passes on the road only
K_ROAD_SIGN = 125        # speed limit / route marker
K_MAILBOX = 126
K_ROAD_REFLECTOR = 127
K_FAR_HOUSE = 128        # lit farmhouse window across the road (far decor)
K_GUARDRAIL = 129
K_HEADLIGHTS = 130       # glow quad for car lights at night (optional)
K_GAS_NOZZLE = 131       # nozzle in a car's tank while pumping

# ---- 140-159: customers (CUSTOMERS agent uses) ----
K_PERSON_KAREN = 140     # bob haircut, big sunglasses, purse
K_PERSON_TRUCKER = 141
K_PERSON_TEEN = 142
K_PERSON_DRUNK = 143
K_PERSON_NURSE = 144
K_PERSON_OLD = 145
K_PERSON_KID = 146
K_CUST_ITEM = 147        # generic item the customer sets on the counter
K_ID_CARD = 148          # ID held out for checking

# ---- 160-189: anomalies (ANOMALY agent uses) ----
K_AN_JACKET = 160        # a child's yellow raincoat on the coat hook (Danny's)
K_AN_DRAWING = 161       # crayon drawing taped to a cooler door
K_AN_SHOES = 162         # small shoes in the middle of an aisle
K_AN_CLOCK = 163         # wall clock stuck at 2:14
K_AN_CHAIR = 164         # office chair upside down / on the counter
K_AN_FIGURE = 165        # tall dark figure standing still (Ray's shape)
K_AN_CART = 166          # shopping cart alone in the lot / aisle
K_AN_BALLOON = 167       # birthday balloon tied to a shelf
K_AN_TV = 168            # small TV showing static on the counter
K_AN_HANDPRINT = 169     # wet handprint (decal-like box) on glass
K_AN_TOYCAR = 170        # toy car on the counter
K_AN_CANDLES = 171       # roadside memorial: candles + flowers at the lot edge
K_AN_STACK = 172         # cans stacked into a tower
K_AN_DOLL = 173
K_AN_EXTRA_DOOR = 174    # a door model on a wall where there is no door
K_AN_PHOTO_WALL = 175    # missing-child poster
K_LOST_FOUND = 176       # LOST & FOUND box in the office: drop Danny's things here to fix anomalies
K_RACCOON = 177          # stock-room raccoon (JOBS)
K_LOGBOOK = 178          # story: the night log book on the office desk (MODELS; was spare radio dial)
K_RADIO_DIAL = 178       # (spare, reused as K_LOGBOOK)
K_DELIVERY_TRUCK = 179   # box truck at the alley (TRAFFIC)
K_HAND_TRUCK_USE = 180   # hand truck you push (JOBS)
# ---- 181-189 + spares: round 3c (MODELS allocated) ----
K_DELIVERY_BOX = 181     # delivery case; obj_pose 0..4 = SNACKS/DRINKS/CIGS/PAPER/CLEANING label, 5 = box addressed to "RAY"
K_SHELF_LABEL = 182      # back-room shelf sign; obj_pose 0..4 = SNACKS/DRINKS/CIGS/PAPER/CLEANING
K_PLYWOOD = 183          # pose 0 = plywood sheet + hammer leaning in the back room, pose 1 = nailed over a window
K_STAFF_PHOTOS = 184     # story: one wall frame; pose 0 1985 staff, 2 1996 plaque, 3 2001 staff, 4 Danny kid, 5 Danny 18
K_COMMUNITY_BOARD = 185  # story: corkboard; pose 0 store board, 2 office board (badge + letter)
K_DANNY_BOX = 186        # story: pose 0 box of Danny's things, 2 Marla's files box
K_DRAWER_ITEMS = 187     # story: desk drawer pulled out with the birthday card
K_RECEIPTS = 188         # story: receipts all printed 2:14 (counter spike)
K_MEMORIAL = 189         # story: permanent roadside memorial cross at the lot edge

# ---- 190-199: new viewmodels (held) ----
K_VM_SPRAY = 190
K_VM_RAG = 191
K_VM_PLUNGER = 192
K_VM_CARD = 193          # scratch card held, with scratch progress
K_VM_BROOM = 194
K_VM_CCTV_TABLET = 195   # optional handheld camera viewer
K_VM_BOARD = 196         # carrying the plywood sheet (MODELS)
K_VM_HAMMER = 197        # hammer in the right hand (MODELS)
K_STORY_MISC = 198       # story: pose 0 sheriff's letter on a desk, pose 2 Ray's old jacket on a hook (MODELS)
K_SCANNER = 199          # barcode scanner on the counter by the register (MODELS)

K3_LAST = 199

# which kinds can be targeted for an action (index = kind, 0..199)
_USE3 = [K_TOILET, K_SINK_MIRROR, K_PAPER_DISP, K_SPRAY_BOTTLE, K_LOTTO_CASE, K_SCRATCH_CARD,
         K_HOTDOG_ROLLER, K_COFFEE_POT, K_ICE_CHEST, K_LITTER, K_WIND_BUCKET, K_PUMP_PANEL,
         K_CIG_RACK, K_MOP_SINK, K_VOMIT, K_FOOTPRINTS, K_GRAFFITI, K_PLUNGER, K_RAG, K_BROOM,
         K_AN_JACKET, K_AN_DRAWING, K_AN_SHOES, K_AN_CLOCK, K_AN_CHAIR, K_AN_FIGURE, K_AN_CART,
         K_AN_BALLOON, K_AN_TV, K_AN_HANDPRINT, K_AN_TOYCAR, K_AN_CANDLES, K_AN_STACK, K_AN_DOLL,
         K_AN_EXTRA_DOOR, K_AN_PHOTO_WALL, K_RACCOON]   # K_RACCOON: JOBS (shoo it with the broom)
KIND_USE = [1 if (4 <= k <= 20 and k not in (11, 14)) or k in _USE3 else 0 for k in range(K3_LAST + 1)]

_L3 = [(K_TOILET, "TOILET"), (K_SINK_MIRROR, "SINK"), (K_PAPER_DISP, "DISPENSER"), (K_SPRAY_BOTTLE, "CLEANER"), (K_LOTTO_CASE, "SCRATCH CARDS"), (K_SCRATCH_CARD, "SCRATCH CARD"), (K_HOTDOG_ROLLER, "HOT DOGS"), (K_COFFEE_POT, "COFFEE POT"), (K_ICE_CHEST, "ICE"), (K_LITTER, "LITTER"), (K_WIND_BUCKET, "SQUEEGEE BUCKET"), (K_PUMP_PANEL, "PUMP CONSOLE"), (K_CIG_RACK, "CIGARETTES"), (K_MOP_SINK, "UTILITY SINK"), (K_VOMIT, "MESS"), (K_FOOTPRINTS, "FOOTPRINTS"), (K_GRAFFITI, "GRAFFITI"), (K_PLUNGER, "PLUNGER"), (K_RAG, "RAG"), (K_BROOM, "BROOM"), (K_LOST_FOUND, "LOST & FOUND"), (K_RACCOON, "RACCOON"), (K_HAND_TRUCK_USE, "HAND TRUCK"), (K_TOILET, "TOILET"), (K_ICE_CHEST, "ICE"), (K_MOP_SINK, "UTILITY SINK")]
KIND3_LABEL = [([n for kk, n in _L3 if kk == k] + [""])[0] for k in range(K3_FIRST, K3_LAST + 1)]
# labels for existing decor ids (< 99) that became usable
KIND_USE_LABEL_LO = [([n for kk, n in _L3 if kk == k] + [""])[0] for k in range(K3_FIRST)]
