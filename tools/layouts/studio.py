"""A bright room for looking at somebody: 4.8 x 4.4 m, free in the middle, with two wide windows, a stool and a plant.

    python tools/make.py studio --rays 128

Whoever only wants to change a character or its clothes needs no furnished flat: this room is a tenth of its size."""

from layouts.kit import *

SHIFT = (2.4, 2.2)  # the middle of the room is the origin of the files
SPREAD = 3.0  # metres: every place in the files lies between -SPREAD and SPREAD
START = (2.45, 2.15)
START_TURN = WEST + 0.9
OUTDOOR = ()

ROOMS = [("studio", "Studio", (0.0, 0.0, 4.8, 4.4))]
WALLS = [
    ("north", (-0.25, -0.125), (5.05, -0.125), OUTER),
    ("south", (-0.25, 4.525), (5.05, 4.525), OUTER),
    ("west", (-0.125, 0.0), (-0.125, 4.4), OUTER),
    ("east", (4.925, 0.0), (4.925, 4.4), OUTER),
]
OPENINGS = [
    ("door_front", "south", 4.10, 0.90, 0.0, 2.08, "door", "studio"),
    ("window_studio", "west", 2.20, 2.80, 0.45, 2.40, "window", "studio"),
    ("window_north", "north", 1.90, 2.80, 0.45, 2.40, "window", "studio"),
]
WIDE, WIDE_TOP, FACADE, TILED = [], 2.40, None, {}
LOOK = dict(studio=dict(wall="#f7f6f3", floor="floor", window="window_studio", lights=("lamp_room",)))

thing("stool", "Stool", "stool", "studio", (4.45, 1.55), WEST, (0.36, 0.46, 0.36))
thing("plant", "Plant", "plant", "studio", (4.35, 0.45), SOUTH, (0.50, 1.30, 0.50))
thing(
    "lamp_room",
    "Ceiling lamp",
    "lamp",
    "studio",
    (2.40, 2.20),
    SOUTH,
    (0.46, 0.16, 0.46),
    y=2.44,
    block=False,
    parts=[part("light", "switch", None, (2.40, 2.48, 2.20), 0, 1, ("Switch on", "Switch off"))],
)
thing(
    "switch",
    "Light switch",
    "switch",
    "studio",
    (3.45, 4.395),
    NORTH,
    (0.08, 0.08, 0.012),
    y=1.06,
    block=False,
    parts=[part("light", "switch", None, (3.45, 1.10, 4.39), 0, 1, ("Switch on", "Switch off"))],
)
window("window_studio", "Window", "studio", (-0.125, 2.20), EAST, 2.80, 1.95, 0.45)
window("window_north", "Window", "studio", (1.90, -0.125), SOUTH, 2.80, 1.95, 0.45)

# opening, title, room of the leaf, hinge, open angle, stand, handle
DOORS = [("door_front", "Door", "studio", (4.525, 4.4), -1.55, (4.05, 3.80, SOUTH), (3.70, 1.02, 4.38))]
SLIDERS = []
SWITCHES = dict(switch=("lamp_room",))
PARTS, PART_NAMES = {}, {}
AT_FIRST = {}
WATER = {}
# lamp, middle of its light, size, what it sends up, down and to the sides, colour, strength
LAMPS = [("lamp_room", 2.40, 2.40, 2.20, 0.20, 0.10, 1.0, 0.8, (1.0, 0.86, 0.68), 2.2)]
PORTALS = [
    ("window_studio", -0.25, 1.425, 2.20, 1.34, 0.93, "v", (1, 0, 0)),
    ("window_north", 1.90, 1.425, -0.25, 1.34, 0.93, "u", (0, 0, 1)),
]
PICTURES = []
