"""A small second home to copy from: one room, 3.6 x 3.0 m, with a window, a door, a bed, a desk and two lamps.

    python tools/make.py cabin        works on an ordinary processor in some minutes; then open index.html?home=cabin

The furniture is the flat's own; `look` and the kind say which piece is drawn (meshes.py)."""

from layouts.kit import *

SHIFT = (1.8, 1.5)  # the middle of the room is the origin of the files
SPREAD = 3.0  # metres: every place in the files lies between -SPREAD and SPREAD
START = (2.2, 2.0)
START_TURN = WEST - 0.35
OUTDOOR = ()

ROOMS = [("cabin", "Cabin", (0.0, 0.0, 3.6, 3.0))]
WALLS = [
    ("north", (-0.25, -0.125), (3.85, -0.125), OUTER),
    ("south", (-0.25, 3.125), (3.85, 3.125), OUTER),
    ("west", (-0.125, 0.0), (-0.125, 3.0), OUTER),
    ("east", (3.725, 0.0), (3.725, 3.0), OUTER),
]
OPENINGS = [
    ("door_front", "south", 2.90, 0.90, 0.0, 2.08, "door", "cabin"),
    ("window_desk", "west", 1.90, 1.60, 0.90, 2.25, "window", "cabin"),
]
WIDE, WIDE_TOP, FACADE, TILED = [], 2.30, None, {}
LOOK = dict(cabin=dict(wall="#e6dccb", floor="floor", window="window_desk", lights=("lamp_room", "lamp_desk")))

thing(
    "bed",
    "Bed",
    "bed",
    "cabin",
    (2.51, 0.53),
    WEST,
    (0.98, 0.85, 2.06),
    uses=[
        use("sit", "Sit on the bed", "bed_sit", (1.95, 1.02 + GAP, SOUTH), (1.95, 0.52, 0.72, SOUTH)),
        use("lie", "Lie down", "bed_sleep", (1.95, 1.02 + GAP, SOUTH), (2.74, 0.52, 0.53, EAST), lie=True),
    ],
    parts=[part("blanket", "blanket", None, (2.3, 0.55, 0.53), 0, 1, ("Fold back", "Make the bed"))],
    cover=dict(tint=[0.52, 0.30, 0.20], top=0.505),
    proxy=[(0, 0.26, 0.03, 0.94, 0.52, 1.98, 0.05), (0, 0.43, -1.00, 0.98, 0.85, 0.06, 0.02), (0, 0.57, -0.72, 0.62, 0.12, 0.40, 0.05)],
)
thing(
    "desk",
    "Desk",
    "desk",
    "cabin",
    (0.36, 1.90),
    EAST,
    (1.40, 0.74, 0.66),
    parts=[part("drawer", "slide", (1, 0, 0), (0.68, 0.66, 2.35), 0, 0.30)],
    proxy=[(0, 0.72, 0, 1.40, 0.04, 0.66, 0.01)],
)
STAND = (1.12, 1.90 + 0.24 + GAP, SOUTH)
SEAT, SEAT0 = (0.97, 0.46, 1.90, WEST), (1.12, 0.46, 1.98, SOUTH)
thing(
    "desk_chair",
    "Desk chair",
    "chair",
    "cabin",
    (1.02, 1.90),
    WEST,
    (0.54, 0.86, 0.54),
    uses=[use("sit", "Sit down", "chair_sit", STAND, SEAT, seat0=SEAT0), use("write", "Write", "desk_write", STAND, SEAT, seat0=SEAT0, holds="pen")],
    parts=[part("draw", "chair", UP, (1.02, 0, 1.90), 0, 1, ("Draw out", "Push in"))],
    proxy=[(0, 0.43, 0.02, 0.46, 0.06, 0.46, 0.03), (0, 0.68, -0.21, 0.42, 0.34, 0.05, 0.02)],
)
thing("notebook", "Notebook", "book", "cabin", (0.46, 1.95), EAST - 0.12, (0.15, 0.015, 0.21), y=0.74, small=True, block=False, on="desk")
thing(
    "lamp_desk",
    "Desk lamp",
    "lamp",
    "cabin",
    (0.20, 1.40),
    EAST - 0.5,
    (0.20, 0.48, 0.40),
    y=0.74,
    block=False,
    on="desk",
    uses=[use("switch", "Switch the lamp", "lamp_touch", (0.98, 1.36, WEST), touch=(0.32, 1.10, 1.48))],
    parts=[part("light", "switch", None, (0.32, 1.1, 1.48), 0, 1, ("Switch on", "Switch off"))],
)
thing(
    "shelf",
    "Shelf",
    "shelf",
    "cabin",
    (1.30, 2.83),
    NORTH,
    (1.08, 1.56, 0.33),
    uses=[use("take", "Take a book", "shelf_take", (1.55, 2.38, SOUTH), touch=(1.45, 1.25, 2.73), holds="book")],
    look="shelf_study",
)
thing("rug", "Rug", "rug", "cabin", (2.15, 1.85), SOUTH, (1.90, 0.012, 1.40), block=False, look="rug_study")
thing(
    "lamp_room",
    "Ceiling lamp",
    "lamp",
    "cabin",
    (1.90, 1.60),
    SOUTH,
    (0.46, 0.16, 0.46),
    y=2.44,
    block=False,
    parts=[part("light", "switch", None, (1.90, 2.48, 1.60), 0, 1, ("Switch on", "Switch off"))],
)
thing(
    "switch",
    "Light switch",
    "switch",
    "cabin",
    (2.25, 2.995),
    NORTH,
    (0.08, 0.08, 0.012),
    y=1.06,
    block=False,
    uses=[use("press", "Switch the light", "switch_press", (2.30, 2.55, SOUTH), touch=(2.25, 1.10, 2.99))],
    parts=[part("light", "switch", None, (2.25, 1.10, 2.99), 0, 1, ("Switch on", "Switch off"))],
)
for side, at, start in ((1, 0.92, 0.72), (-1, 2.88, 3.08)):
    thing(
        "curtain_l" if side > 0 else "curtain_r",
        "Curtain",
        "curtain",
        "cabin",
        (0.07, at),
        EAST,
        (0.46, 2.42, 0.12),
        block=False,
        parts=[part("draw", "slide", (0, 0, side), (0.07, 1.2, start), 0, 0.74, ("Draw", "Open"))],
    )
window("window_desk", "Window", "cabin", (-0.125, 1.90), EAST, 1.60, 1.35, 0.90)

# opening, title, room of the leaf, hinge, open angle, stand, handle
DOORS = [("door_front", "Door", "cabin", (3.325, 3.0), -1.55, (2.85, 2.40, SOUTH), (2.50, 1.02, 2.98))]
SLIDERS = []
SWITCHES = dict(switch=("lamp_room",))
PARTS, PART_NAMES = {}, {("desk", "drawer"): "Desk drawer"}
AT_FIRST = {}
WATER = {}
# lamp, middle of its light, size, what it sends up, down and to the sides, colour, strength
LAMPS = [
    ("lamp_room", 1.90, 2.40, 1.60, 0.20, 0.10, 1.0, 0.8, (1.0, 0.80, 0.56), 1.4),
    ("lamp_desk", 0.27, 1.08, 1.50, 0.04, 0.0, 1.0, 0.05, (1.0, 0.74, 0.48), 0.60),
]
PORTALS = [("window_desk", -0.25, 1.575, 1.90, 0.74, 0.63, "v", (1, 0, 0))]
PICTURES = [("picture", "cabin", 0.72, 0.92, 1, 0.08, (2.30, 1.55, 0.012), SOUTH)]
