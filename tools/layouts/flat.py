"""The one source of the two-bedroom flat: rooms, walls, openings and everything that stands in it.

plan.py writes home/flat.json from it, meshes.py makes the furniture. Nothing is placed anywhere else.
In the files the origin is the middle of the living room: x = u - 6.2, z = v - 5.5."""

from layouts.kit import *

SHIFT = (6.2, 5.5)  # what is subtracted from u, v
SPREAD = 6.5  # metres: every place in the files lies between -SPREAD and SPREAD
START = (8.10, 7.20)  # where a visitor stands first, and which way they look
START_TURN = -2.25
OUTDOOR = ("balcony",)

# id, name, box in the plan
ROOMS = [
    ("hall", "Living room", (3.4, 3.0, 9.0, 8.0)),
    ("kitchen", "Kitchen", (6.7, 0.0, 9.0, 3.0)),
    ("bedroom", "Bedroom", (0.0, 4.1, 3.4, 8.0)),
    ("study", "Study", (0.0, 0.0, 3.4, 4.1)),
    ("bath", "Bathroom", (3.4, 0.0, 5.4, 3.0)),
    ("entrance", "Entrance", (5.4, 0.0, 6.7, 3.0)),
    ("balcony", "Balcony", (4.9, 8.25, 8.5, 9.45)),
]

# id, from, to, thickness; the outer walls lie outside of the 9 x 8 m
WALLS = [
    ("north", (-0.25, -0.125), (9.25, -0.125), OUTER),
    ("south", (-0.25, 8.125), (9.25, 8.125), OUTER),
    ("west", (-0.125, 0.0), (-0.125, 8.0), OUTER),
    ("east", (9.125, 0.0), (9.125, 8.0), OUTER),
    ("spine", (3.4, 0.0), (3.4, 8.0), INNER),  # bedrooms | hall and bath
    ("beds", (0.0, 4.1), (3.35, 4.1), INNER),  # study | bedroom
    ("bath_s", (3.45, 3.0), (5.45, 3.0), INNER),  # bath | hall
    ("bath_e", (5.4, 0.0), (5.4, 2.95), INNER),  # bath | entrance
    ("kitchen_w", (6.7, 0.0), (6.7, 3.0), INNER),  # entrance | kitchen
]

# id, wall, middle along the wall (u or v), width, sill, top, kind, the room its leaf belongs to
OPENINGS = [
    ("door_front", "north", 6.05, 0.95, 0.0, 2.10, "door", "entrance"),
    ("door_bath", "bath_e", 2.40, 0.86, 0.0, 2.08, "door", "bath"),
    ("door_bedroom", "spine", 4.70, 0.86, 0.0, 2.08, "door", "bedroom"),
    ("door_study", "spine", 3.55, 0.86, 0.0, 2.08, "door", "study"),
    ("door_balcony", "south", 6.70, 3.00, 0.0, 2.25, "slider", "hall"),
    ("window_bedroom", "south", 1.70, 1.60, 0.45, 2.25, "window", "bedroom"),
    ("window_study", "west", 2.20, 1.60, 0.90, 2.25, "window", "study"),
    ("window_kitchen", "north", 7.60, 1.20, 1.12, 2.10, "window", "kitchen"),
]
# rooms that are open towards each other, without a door: from, to
WIDE = [((5.45, 3.0), (6.65, 3.0)), ((6.75, 3.0), (9.0, 3.0))]
WIDE_TOP = 2.30

# colour of the walls, material of the floor, the window (opening) most of the daylight comes from, lamps for the evening
LOOK = dict(
    hall=dict(wall="#efe7da", floor="floor", window="door_balcony", lights=("dining_lamp", "floor_lamp", "fan")),
    kitchen=dict(wall="#efe7da", floor="tiles", window="window_kitchen", lights=("lamp_kitchen",)),
    bedroom=dict(wall="#dfc9b5", floor="floor", window="window_bedroom", lights=("lamp_bedroom", "lamp_bed_n", "lamp_bed_s")),
    study=dict(wall="#ccd3c6", floor="floor", window="window_study", lights=("lamp_study", "lamp_desk")),
    bath=dict(wall="#f0ebe2", floor="tiles", window=None, lights=("lamp_bath",)),
    entrance=dict(wall="#e8ddcc", floor="floor", window="door_balcony", lights=("lamp_entrance",)),
    balcony=dict(floor="deck", window="door_balcony"),
)
# tiles on the walls: room -> side of the room -> from height, to height, how far along (None: the whole wall), material
TILED = dict(
    bath=dict(
        north=(0, 2.55, None, "wall_tiles"),
        south=(0, 1.20, None, "wall_tiles"),
        west=(0, 1.20, None, "wall_tiles"),
        east=(0, 1.20, None, "wall_tiles"),
    ),
    kitchen=dict(north=(0.97, 1.45, None, "splash"), east=(0.97, 1.45, 2.33, "splash")),
)
# the front of the house as one sees it from the balcony: which wall, from, to, low, high. It goes on far below: one looks down beside the balcony
FACADE = dict(wall="south", ends=(-0.25, 9.4), low=-6.0, high=3.2)

# ---------------------------------------------------------------- living hall
SOFA = 4.38  # front edge of the sofa
thing(
    "sofa",
    "Sofa",
    "sofa",
    "hall",
    (3.92, 6.50),
    EAST,
    (2.30, 0.80, 0.92),
    uses=[
        use("sit", "Sit down", "sofa_sit", (SOFA + GAP, 6.50, EAST), (SOFA - 0.38, 0.43, 6.50, EAST)),
        use("sit_left", "Sit on the left", "sofa_sit", (SOFA + GAP, 5.86, EAST), (SOFA - 0.38, 0.43, 5.86, EAST)),
        use("sit_right", "Sit on the right", "sofa_sit", (SOFA + GAP, 7.14, EAST), (SOFA - 0.38, 0.43, 7.14, EAST)),
        use("lie", "Lie down", "sofa_lie", (SOFA + GAP, 6.62, EAST), (SOFA - 0.33, 0.43, 6.12, NORTH), lie=True),
    ],
    proxy=[
        (0, 0.215, 0.04, 1.90, 0.43, 0.84, 0.05),
        (0, 0.40, -0.36, 2.30, 0.80, 0.20, 0.08),
        (-1.05, 0.30, 0, 0.20, 0.60, 0.92, 0.06),
        (1.05, 0.30, 0, 0.20, 0.60, 0.92, 0.06),
    ],
)

thing(
    "coffee_table",
    "Coffee table",
    "table",
    "hall",
    (5.35, 6.50),
    EAST,
    (1.15, 0.38, 0.55),
    uses=[use("clean", "Wipe the table", "table_wipe", (5.90, 6.50, WEST), touch=(5.45, 0.38, 6.50), holds="cloth")],
)
thing(
    "armchair",
    "Armchair",
    "armchair",
    "hall",
    (5.45, 5.02),
    SOUTH + 0.12,
    (0.74, 0.92, 0.80),
    uses=[use("sit", "Sit down", "chair_sit", (5.52, 5.62, SOUTH + 0.12), (5.47, 0.43, 5.10, SOUTH + 0.12))],
    proxy=[
        (0, 0.215, 0.06, 0.60, 0.43, 0.66, 0.04),
        (0, 0.55, -0.30, 0.60, 0.72, 0.12, 0.04),
        (-0.33, 0.30, 0.02, 0.07, 0.60, 0.66, 0.02),
        (0.33, 0.30, 0.02, 0.07, 0.60, 0.66, 0.02),
    ],
)
thing(
    "rug",
    "Rug",
    "rug",
    "hall",
    (5.75, 6.50),
    EAST,
    (2.60, 0.012, 2.30),
    block=False,
    uses=[
        use("sit_floor", "Sit on the rug", "floor_sit", (6.40, 6.50, EAST), (6.40, 0.012, 6.50, EAST)),
        use("stretch", "Stretch", "stretch", (6.45, 6.50, EAST)),
    ],
)
thing(
    "tv_board",
    "TV board",
    "cabinet",
    "hall",
    (8.79, 6.50),
    WEST,
    (1.83, 0.50, 0.40),
    uses=[use("dust", "Dust it", "shelf_dust", (8.30, 5.90, EAST), touch=(8.72, 0.50, 5.90), holds="cloth")],
)
thing(
    "tv",
    "TV",
    "tv",
    "hall",
    (8.955, 6.50),
    WEST,
    (1.24, 0.71, 0.045),
    y=0.78,
    block=False,
    on="tv_board",
    uses=[use("watch", "Watch TV", "sofa_tv", (SOFA + GAP, 6.50, EAST), (SOFA - 0.38, 0.43, 6.50, EAST))],
    parts=[
        part("power", "switch", None, (8.92, 1.10, 6.50), 0, 1, ("Switch on", "Switch off")),
        part("channel", "switch", None, (8.92, 0.80, 7.05), 0, 1, ("Next channel", "Next channel")),
    ],
)
thing(
    "bookshelf",
    "Bookshelf",
    "shelf",
    "hall",
    (4.75, 3.21),
    SOUTH,
    (1.20, 1.92, 0.32),
    uses=[
        use("take", "Take a book", "shelf_take", (4.75, 3.72, NORTH), touch=(4.75, 1.32, 3.30), holds="book"),
        use("dust", "Dust it", "shelf_dust", (4.40, 3.72, NORTH), touch=(4.40, 1.15, 3.30), holds="cloth"),
    ],
)
thing(
    "floor_lamp",
    "Floor lamp",
    "lamp",
    "hall",
    (3.62, 7.84),
    EAST,
    (0.26, 1.62, 0.26),
    parts=[part("light", "switch", None, (3.62, 1.45, 7.84), 0, 1, ("Switch on", "Switch off"))],
)
thing(
    "plant_big",
    "Fiddle plant",
    "plant",
    "hall",
    (8.70, 7.68),
    WEST,
    (0.50, 1.45, 0.50),
    uses=[use("water", "Water the plant", "plant_water", (8.15, 7.35, EAST), touch=(8.55, 0.75, 7.60), holds="watering_can")],
)
thing("plant_shelf", "Plant", "plant", "hall", (8.76, 5.80), WEST, (0.30, 0.36, 0.30), y=0.50, block=False, on="tv_board")
thing("watering_can", "Watering can", "can", "hall", (8.42, 7.24), SOUTH, (0.16, 0.22, 0.36), small=True, block=False)
thing(
    "fan",
    "Ceiling fan",
    "fan",
    "hall",
    (6.00, 6.50),
    SOUTH,
    (1.30, 0.32, 1.30),
    y=2.28,
    block=False,
    parts=[
        part("spin", "switch", UP, (6.00, 2.40, 6.50), 0, 1, ("Switch on", "Switch off")),
        part("light", "switch", None, (6.00, 2.24, 6.50), 0, 1, ("Switch on", "Switch off")),
    ],
)
thing(
    "curtain_hall_l",
    "Curtain",
    "curtain",
    "hall",
    (5.07, 7.93),
    NORTH,
    (0.50, 2.42, 0.12),
    block=False,
    parts=[part("draw", "slide", (1, 0, 0), (4.80, 1.2, 7.93), 0, 1.35, ("Draw", "Open"))],
)
thing(
    "curtain_hall_r",
    "Curtain",
    "curtain",
    "hall",
    (8.33, 7.93),
    NORTH,
    (0.50, 2.42, 0.12),
    block=False,
    parts=[part("draw", "slide", (-1, 0, 0), (8.60, 1.2, 7.93), 0, 1.35, ("Draw", "Open"))],
)

DINING = 4.45  # the middle of the table; behind the chairs there is still a way into the kitchen
thing(
    "dining_table",
    "Dining table",
    "table",
    "hall",
    (7.55, DINING),
    SOUTH,
    (1.60, 0.74, 0.85),
    uses=[use("clean", "Wipe the table", "table_wipe", (6.42, DINING, EAST), touch=(6.95, 0.74, DINING), holds="cloth")],
)
CHAIR = [(0, 0.23, 0.02, 0.44, 0.46, 0.44, 0.03), (0, 0.66, -0.20, 0.42, 0.30, 0.05, 0.02)]


def dining_chair(name, u, turn, out, side):
    """it stands so far from the table that the trunk is free of its edge, also while one leans forwards to eat; to sit down it is drawn out
    until one sits at `out`, turned to the free side, and then it goes back with the person"""
    step, ahead = 1 if side == EAST else -1, 1 if turn == SOUTH else -1
    edge = DINING - ahead * 0.425
    sits, plate = edge - ahead * FREE, edge + ahead * PLATE
    stand = (out[0] + step * (0.22 + GAP), out[1], side)
    seat, seat0 = (u, 0.46, sits, turn), (out[0] + step * 0.08, 0.46, out[1], side)
    thing(
        name,
        "Chair",
        "chair",
        "hall",
        (u, sits - ahead * 0.04),  # 21.5 cm from the back rest to where the hips are: that is room for fuller ones as well
        turn,
        (0.46, 0.80, 0.50),
        proxy=CHAIR,
        uses=[
            use("sit", "Sit down", "chair_sit", stand, seat, seat0=seat0),
            use("eat", "Have something", "chair_eat", stand, seat, seat0=seat0, touch=(u, 0.74, plate)),
        ],
        parts=[part("draw", "chair", UP, (u, 0, sits - ahead * 0.04), 0, 1, ("Draw out", "Push in"))],
    )


FREE, PLATE = 0.245, 0.225  # from the edge of the table to where one sits, and to the middle of the plate
dining_chair("chair_nw", 7.22, SOUTH, (6.98, 3.70), WEST)
dining_chair("chair_ne", 7.88, SOUTH, (8.18, 3.70), EAST)
dining_chair("chair_sw", 7.22, NORTH, (6.98, 5.20), WEST)
dining_chair("chair_se", 7.88, NORTH, (8.14, 5.12), EAST)
thing(
    "dining_lamp",
    "Pendant lamp",
    "lamp",
    "hall",
    (7.55, DINING),
    SOUTH,
    (0.42, 0.95, 0.42),
    y=1.62,
    block=False,
    parts=[part("light", "switch", None, (7.55, 1.75, DINING), 0, 1, ("Switch on", "Switch off"))],
)
thing(
    "switch_hall",
    "Light switch",
    "switch",
    "hall",
    (5.30, 3.055),
    SOUTH,
    (0.08, 0.08, 0.012),
    y=1.06,
    block=False,
    uses=[use("press", "Switch the light", "switch_press", (5.62, 3.42, NORTH - 0.55), touch=(5.30, 1.10, 3.06))],
    parts=[part("light", "switch", None, (5.30, 1.10, 3.06), 0, 1, ("Switch on", "Switch off"))],
)

# small things of the hall
thing(
    "cup_hall",
    "Cup",
    "cup",
    "hall",
    (5.30, 6.22),
    SOUTH,
    (0.11, 0.09, 0.085),
    y=0.38,
    small=True,
    block=False,
    on="coffee_table",
    uses=[
        use(
            "drink",
            "Drink",
            "sofa_drink",
            (SOFA + GAP, 6.50, EAST),
            (SOFA - 0.38, 0.43, 6.50, EAST),
            touch=(5.30, 0.42, 6.22),
            fetch=(SOFA + GAP, 6.30, EAST),
            holds="cup_hall",
        )
    ],
)
thing(
    "book_hall",
    "Book",
    "book",
    "hall",
    (5.36, 6.82),
    EAST - 0.3,
    (0.15, 0.03, 0.21),
    y=0.38,
    small=True,
    block=False,
    on="coffee_table",
    uses=[
        use(
            "read",
            "Read",
            "sofa_read",
            (SOFA + GAP, 6.50, EAST),
            (SOFA - 0.38, 0.43, 6.50, EAST),
            touch=(5.36, 0.40, 6.82),
            fetch=(SOFA + GAP, 6.75, EAST),
            holds="book_hall",
        )
    ],
)
thing("cushion_a", "Cushion", "cushion", "hall", (4.03, 5.72), EAST - 0.15, (0.45, 0.42, 0.15), y=0.45, small=True, block=False, on="sofa")
thing("cushion_b", "Cushion", "cushion", "hall", (4.02, 7.14), EAST + 0.12, (0.45, 0.42, 0.15), y=0.45, small=True, block=False, on="sofa")
thing(
    "blanket",
    "Blanket",
    "blanket",
    "hall",
    (4.06, 7.504),
    EAST,
    (0.40, 0.42, 0.54),
    y=0.20,
    block=False,
    on="sofa",
)

# ---------------------------------------------------------------- kitchen
thing(
    "worktop_n",
    "Worktop",
    "worktop",
    "kitchen",
    (7.875, 0.31),
    SOUTH,
    (2.25, 0.91, 0.62),
    parts=[
        part("tap", "tap", None, (7.60, 1.12, 0.20), 0, 1, ("Turn on", "Turn off")),
        part("under_sink", "hinge", UP, (7.30, 0.45, 0.60), 0, -1.7),
        part("cupboard_a", "hinge", UP, (6.76, 0.45, 0.60), 0, -1.7),
        part("drawer_a", "slide", (0, 0, 1), (8.20, 0.75, 0.60), 0, 0.38),
        part("drawer_b", "slide", (0, 0, 1), (8.20, 0.45, 0.60), 0, 0.38),
    ],
    uses=[
        use("wash", "Wash up", "sink_wash", (7.60, 0.89, NORTH), touch=(7.60, 0.95, 0.36)),
        use("tea", "Make tea", "kettle_tea", (7.10, 0.89, NORTH), touch=(7.05, 1.05, 0.32), holds="kettle"),
    ],
)
thing(
    "worktop_e",
    "Worktop",
    "worktop",
    "kitchen",
    (8.69, 1.46),
    WEST,
    (1.68, 0.91, 0.62),
    parts=[
        part("oven", "hinge", (0, 0, 1), (8.39, 0.16, 1.40), 0, 1.45),
        part("hob", "switch", None, (8.69, 0.92, 1.40), 0, 1, ("Switch on", "Switch off")),
        part("drawer_c", "slide", (-1, 0, 0), (8.40, 0.75, 2.00), 0, 0.38),
        part("drawer_d", "slide", (-1, 0, 0), (8.40, 0.45, 2.00), 0, 0.38),
    ],
    uses=[
        use("cook", "Cook", "stove_cook", (8.11, 1.40, EAST), touch=(8.62, 1.00, 1.40), holds="spoon"),
        use("chop", "Cut vegetables", "board_chop", (8.11, 1.98, EAST), touch=(8.60, 0.94, 1.98), holds="knife"),
        use("clean", "Wipe the worktop", "table_wipe", (8.11, 1.80, EAST), touch=(8.60, 0.91, 1.80), holds="cloth"),
    ],
)
thing(
    "cupboards",
    "Wall cupboards",
    "cupboard",
    "kitchen",
    (8.82, 1.46),
    WEST,
    (1.68, 0.72, 0.36),
    y=1.45,
    block=False,
    parts=[part("a", "hinge", UP, (8.64, 1.8, 0.63), 0, -1.75), part("b", "hinge", UP, (8.64, 1.8, 2.29), 0, 1.75)],
    uses=[use("take", "Take a cup", "shelf_take", (8.20, 2.00, EAST), touch=(8.75, 1.55, 2.00), holds="cup_kitchen")],
)
thing(
    "fridge",
    "Fridge",
    "fridge",
    "kitchen",
    (8.67, 2.635),
    WEST,
    (0.61, 1.90, 0.66),
    parts=[part("door", "hinge", UP, (8.34, 1.25, 2.94), 0, 1.75), part("freezer", "hinge", UP, (8.34, 0.38, 2.94), 0, 1.75)],
    uses=[use("open", "Look into the fridge", "fridge_open", (7.72, 2.55, EAST), touch=(8.30, 1.10, 2.38))],
)
thing("kettle", "Kettle", "kettle", "kitchen", (7.05, 0.30), SOUTH + 0.5, (0.20, 0.23, 0.17), y=0.91, small=True, block=False, on="worktop_n")
thing("cup_kitchen", "Cup", "cup", "kitchen", (6.88, 0.42), SOUTH, (0.11, 0.09, 0.085), y=0.91, small=True, block=False, on="worktop_n")
thing("fruit", "Fruit bowl", "bowl", "kitchen", (8.62, 0.34), SOUTH, (0.30, 0.14, 0.30), y=0.91, small=True, block=False, on="worktop_n")
thing("board", "Chopping board", "board", "kitchen", (8.62, 2.00), WEST, (0.36, 0.03, 0.24), y=0.91, block=False, on="worktop_e")
thing("pot", "Pot", "pot", "kitchen", (8.78, 1.27), WEST, (0.30, 0.16, 0.22), y=0.915, small=True, block=False, on="worktop_e")
thing(
    "broom",
    "Broom",
    "broom",
    "kitchen",
    (6.84, 2.62),
    EAST,
    (0.36, 1.42, 0.16),
    small=False,
    uses=[use("sweep", "Sweep the floor", "broom_sweep", (7.55, 1.75, SOUTH), fetch=(7.22, 2.62, WEST), touch=(6.84, 1.10, 2.62), holds="broom")],
)
thing(
    "switch_kitchen",
    "Light switch",
    "switch",
    "kitchen",
    (6.755, 2.25),
    EAST,
    (0.08, 0.08, 0.012),
    y=1.06,
    block=False,
    uses=[use("press", "Switch the light", "switch_press", (7.12, 2.10, WEST + 0.15), touch=(6.76, 1.10, 2.25))],
    parts=[part("light", "switch", None, (6.76, 1.10, 2.25), 0, 1, ("Switch on", "Switch off"))],
)

# ---------------------------------------------------------------- bedroom
NORTH_EDGE, SOUTH_EDGE = 5.56, 7.24  # long sides of the double bed
thing(
    "bed",
    "Bed",
    "bed",
    "bedroom",
    (1.09, 6.40),
    EAST,
    (1.68, 0.98, 2.10),
    uses=[
        use("sit", "Sit on the bed", "bed_sit", (1.30, NORTH_EDGE - GAP, NORTH), (1.30, 0.52, NORTH_EDGE + 0.30, NORTH)),
        use("lie", "Sleep", "bed_sleep", (1.30, NORTH_EDGE - GAP, NORTH), (0.86, 0.52, 5.98, WEST), lie=True),
        use("sit_far", "Sit on this side", "bed_sit", (1.30, SOUTH_EDGE + GAP, SOUTH), (1.30, 0.52, SOUTH_EDGE - 0.30, SOUTH)),
        use("lie_far", "Sleep on this side", "bed_sleep", (1.30, SOUTH_EDGE + GAP, SOUTH), (0.86, 0.52, 6.82, WEST), lie=True),
        use("make", "Make the bed", "bed_make", (1.60, NORTH_EDGE - GAP, SOUTH), touch=(1.50, 0.55, 5.85)),
        use("jump", "Jump on the bed", "bed_jump", (2.42, 6.40, WEST), (1.20, 0.52, 6.40, EAST)),
    ],
    parts=[part("blanket", "blanket", None, (1.3, 0.55, 6.40), 0, 1, ("Fold back", "Make the bed"))],
    cover=dict(tint=[0.6, 0.55, 0.46], top=0.505),
    proxy=[
        (0, 0.26, 0.03, 1.64, 0.52, 2.02, 0.06),
        (0, 0.49, -1.01, 1.68, 0.98, 0.08, 0.03),
        (-0.40, 0.57, -0.74, 0.66, 0.12, 0.42, 0.05),
        (0.40, 0.57, -0.74, 0.66, 0.12, 0.42, 0.05),
    ],
)
thing("pillow", "Cushion", "pillow", "bedroom", (0.285, 5.992), EAST, (0.60, 0.40, 0.25), y=0.52, small=True, block=False, on="bed")
for tag, v in (("n", 5.27), ("s", 7.53)):
    thing(
        "bedside_" + tag,
        "Bedside table",
        "bedside",
        "bedroom",
        (0.24, v),
        EAST,
        (0.44, 0.50, 0.40),
        parts=[part("drawer", "slide", (1, 0, 0), (0.44, 0.36, v), 0, 0.24)],
    )
    thing(
        "lamp_bed_" + tag,
        "Bedside lamp",
        "lamp",
        "bedroom",
        (0.16, v),
        EAST,
        (0.18, 0.40, 0.18),
        y=0.50,
        block=False,
        on="bedside_" + tag,
        parts=[part("light", "switch", None, (0.16, 0.78, v), 0, 1, ("Switch on", "Switch off"))],
    )
thing(
    "book_bed",
    "Book",
    "book",
    "bedroom",
    (0.355, 7.60),
    EAST + 0.06,
    (0.13, 0.025, 0.18),
    y=0.50,
    small=True,
    block=False,
    on="bedside_s",
    uses=[
        use(
            "read",
            "Read in bed",
            "bed_read",
            (1.30, SOUTH_EDGE + GAP, SOUTH),
            (0.86, 0.52, 6.82, WEST),
            lie=True,
            touch=(0.355, 0.52, 7.60),
            holds="book_bed",
        )
    ],
)
thing("alarm", "Alarm clock", "clock", "bedroom", (0.35, 5.34), EAST, (0.10, 0.12, 0.06), y=0.50, small=True, block=False, on="bedside_n")
thing(
    "wardrobe",
    "Wardrobe",
    "wardrobe",
    "bedroom",
    (1.22, 4.455),
    SOUTH,
    (1.84, 2.20, 0.60),
    parts=[part("left", "slide", (1, 0, 0), (0.76, 1.1, 4.74), 0, 0.86), part("right", "slide", (-1, 0, 0), (1.68, 1.1, 4.77), 0, 0.86)],
    uses=[use("open", "Choose clothes", "wardrobe_open", (1.45, 5.14, NORTH), touch=(1.40, 1.05, 4.78))],
)
thing(
    "mirror",
    "Mirror",
    "mirror",
    "bedroom",
    (3.31, 6.40),
    WEST,
    (0.78, 1.90, 0.06),
    uses=[use("look", "Look into the mirror", "mirror_look", (2.62, 6.40, EAST))],
)
thing(
    "curtain_bed_l",
    "Curtain",
    "curtain",
    "bedroom",
    (0.72, 7.93),
    NORTH,
    (0.46, 2.42, 0.12),
    block=False,
    parts=[part("draw", "slide", (1, 0, 0), (0.52, 1.2, 7.93), 0, 0.74, ("Draw", "Open"))],
)
thing(
    "curtain_bed_r",
    "Curtain",
    "curtain",
    "bedroom",
    (2.68, 7.93),
    NORTH,
    (0.46, 2.42, 0.12),
    block=False,
    parts=[part("draw", "slide", (-1, 0, 0), (2.88, 1.2, 7.93), 0, 0.74, ("Draw", "Open"))],
)
thing(
    "plant_bed",
    "Plant",
    "plant",
    "bedroom",
    (3.05, 7.66),
    WEST,
    (0.50, 0.80, 0.50),
    uses=[use("water", "Water the plant", "plant_water", (2.62, 7.30, EAST - 0.85), touch=(3.00, 0.50, 7.60), holds="watering_can")],
)
thing("rug_bed", "Rug", "rug", "bedroom", (1.75, 6.40), EAST, (2.60, 0.012, 1.55), block=False)
thing(
    "lamp_bedroom",
    "Ceiling lamp",
    "lamp",
    "bedroom",
    (1.75, 6.10),
    SOUTH,
    (0.46, 0.16, 0.46),
    y=2.44,
    block=False,
    parts=[part("light", "switch", None, (1.75, 2.48, 6.10), 0, 1, ("Switch on", "Switch off"))],
)
thing(
    "switch_bedroom",
    "Light switch",
    "switch",
    "bedroom",
    (3.345, 5.32),
    WEST,
    (0.08, 0.08, 0.012),
    y=1.06,
    block=False,
    uses=[use("press", "Switch the light", "switch_press", (2.95, 5.36, EAST), touch=(3.34, 1.10, 5.32))],
    parts=[part("light", "switch", None, (3.34, 1.10, 5.32), 0, 1, ("Switch on", "Switch off"))],
)

# ---------------------------------------------------------------- study
thing(
    "bed_study",
    "Single bed",
    "bed",
    "study",
    (1.09, 0.53),
    EAST,
    (0.98, 0.85, 2.06),
    uses=[
        use("sit", "Sit on the bed", "bed_sit", (1.50, 1.02 + GAP, SOUTH), (1.50, 0.52, 0.72, SOUTH)),
        use("lie", "Lie down", "bed_sleep", (1.50, 1.02 + GAP, SOUTH), (0.86, 0.52, 0.53, WEST), lie=True),
    ],
    parts=[part("blanket", "blanket", None, (1.3, 0.55, 0.53), 0, 1, ("Fold back", "Make the bed"))],
    cover=dict(tint=[0.27, 0.36, 0.33], top=0.505),
    proxy=[(0, 0.26, 0.03, 0.94, 0.52, 1.98, 0.05), (0, 0.43, -1.00, 0.98, 0.85, 0.06, 0.02), (0, 0.57, -0.72, 0.62, 0.12, 0.40, 0.05)],
)
thing(
    "desk",
    "Desk",
    "desk",
    "study",
    (0.36, 2.20),
    EAST,
    (1.40, 0.74, 0.66),
    parts=[part("drawer", "slide", (1, 0, 0), (0.68, 0.66, 2.65), 0, 0.30)],
    uses=[use("dust", "Dust it", "shelf_dust", (0.98, 1.42, WEST + 0.5), touch=(0.55, 0.74, 1.75), holds="cloth")],
)
STUDY_STAND = (1.12, 2.20 + 0.24 + GAP, SOUTH)
STUDY_SEAT, STUDY_SEAT0 = (0.97, 0.46, 2.20, WEST), (1.12, 0.46, 2.28, SOUTH)
thing(
    "desk_chair",
    "Desk chair",
    "chair",
    "study",
    (1.02, 2.20),
    WEST,
    (0.54, 0.86, 0.54),
    uses=[
        use("sit", "Sit down", "chair_sit", STUDY_STAND, STUDY_SEAT, seat0=STUDY_SEAT0),
        use("study", "Study", "desk_study", STUDY_STAND, STUDY_SEAT, seat0=STUDY_SEAT0, touch=(0.50, 0.75, 2.42), holds="pen"),
    ],
    parts=[part("draw", "chair", UP, (1.02, 0, 2.20), 0, 1, ("Draw out", "Push in"))],
    proxy=[(0, 0.43, 0.02, 0.46, 0.06, 0.46, 0.03), (0, 0.68, -0.21, 0.42, 0.34, 0.05, 0.02)],
)
thing(
    "laptop",
    "Laptop",
    "laptop",
    "study",
    (0.42, 2.12),
    EAST,
    (0.32, 0.22, 0.23),
    y=0.74,
    block=False,
    on="desk",
    uses=[use("work", "Work on the laptop", "desk_type", STUDY_STAND, STUDY_SEAT, seat0=STUDY_SEAT0, touch=(0.48, 0.76, 2.12))],
    parts=[part("lid", "hinge", (0, 0, 1), (0.32, 0.755, 2.12), 0, 1.92)],
)
thing("notebook", "Notebook", "book", "study", (0.46, 2.50), EAST - 0.12, (0.15, 0.015, 0.21), y=0.74, small=True, block=False, on="desk")
thing(
    "lamp_desk",
    "Desk lamp",
    "lamp",
    "study",
    (0.20, 1.70),
    EAST - 0.5,
    (0.20, 0.48, 0.40),
    y=0.74,
    block=False,
    on="desk",
    parts=[part("light", "switch", None, (0.32, 1.1, 1.78), 0, 1, ("Switch on", "Switch off"))],
)
thing(
    "shelf_study",
    "Shelf",
    "shelf",
    "study",
    (1.40, 3.88),
    NORTH,
    (1.08, 1.56, 0.33),
    uses=[use("take", "Take a book", "shelf_take", (1.40, 3.42, SOUTH), touch=(1.40, 1.25, 3.78), holds="book")],
)
thing(
    "curtain_study_l",
    "Curtain",
    "curtain",
    "study",
    (0.07, 1.22),
    EAST,
    (0.46, 2.42, 0.12),
    block=False,
    parts=[part("draw", "slide", (0, 0, 1), (0.07, 1.2, 1.02), 0, 0.74, ("Draw", "Open"))],
)
thing(
    "curtain_study_r",
    "Curtain",
    "curtain",
    "study",
    (0.07, 3.18),
    EAST,
    (0.46, 2.42, 0.12),
    block=False,
    parts=[part("draw", "slide", (0, 0, -1), (0.07, 1.2, 3.38), 0, 0.74, ("Draw", "Open"))],
)
thing(
    "rug_study",
    "Rug",
    "rug",
    "study",
    (1.95, 2.20),
    SOUTH,
    (1.90, 0.012, 1.40),
    block=False,
    uses=[use("exercise", "Exercise", "exercise", (2.10, 2.30, SOUTH))],
)
thing(
    "lamp_study",
    "Ceiling lamp",
    "lamp",
    "study",
    (1.70, 2.05),
    SOUTH,
    (0.46, 0.16, 0.46),
    y=2.44,
    block=False,
    parts=[part("light", "switch", None, (1.70, 2.48, 2.05), 0, 1, ("Switch on", "Switch off"))],
)
thing("ukulele", "Ukulele", "ukulele", "study", (2.95, 0.16), SOUTH, (0.20, 0.60, 0.08), y=0.0, block=False)
thing(
    "switch_study",
    "Light switch",
    "switch",
    "study",
    (3.345, 2.95),
    WEST,
    (0.08, 0.08, 0.012),
    y=1.06,
    block=False,
    uses=[use("press", "Switch the light", "switch_press", (2.95, 2.90, EAST), touch=(3.34, 1.10, 2.95))],
    parts=[part("light", "switch", None, (3.34, 1.10, 2.95), 0, 1, ("Switch on", "Switch off"))],
)

# ---------------------------------------------------------------- bathroom
thing(
    "bathtub",
    "Bath",
    "bath",
    "bath",
    (4.32, 0.42),
    SOUTH,
    (1.74, 0.55, 0.78),
    parts=[
        part("tap", "tap", None, (3.62, 0.75, 0.42), 0, 1, ("Turn on", "Turn off")),
        part("shower", "tap", None, (4.30, 2.09, 0.42), 0, 1, ("Shower on", "Shower off")),
    ],
    uses=[use("sit", "Sit on the edge", "edge_sit", (4.45, 0.81 + GAP, SOUTH), (4.45, 0.55, 0.76, SOUTH))],
    proxy=[
        (0, 0.275, 0.34, 1.74, 0.55, 0.10, 0.02),
        (0, 0.275, -0.34, 1.74, 0.55, 0.10, 0.02),
        (-0.82, 0.275, 0, 0.10, 0.55, 0.78, 0.02),
        (0.82, 0.275, 0, 0.10, 0.55, 0.78, 0.02),
        (0, 0.08, 0, 1.60, 0.16, 0.66, 0.02),
    ],
)
thing(
    "toilet",
    "Toilet",
    "toilet",
    "bath",
    (3.73, 1.36),
    EAST,
    (0.37, 0.42, 0.55),
    parts=[
        part("lid", "hinge", (0, 0, 1), (3.52, 0.42, 1.36), 0, 1.55),
        part("flush", "tap", None, (3.47, 1.0, 1.36), 0, 1, ("Flush", "Flush"), back=2.6),
    ],
)
thing(
    "basin",
    "Washbasin",
    "basin",
    "bath",
    (3.69, 2.30),
    EAST,
    (0.90, 0.85, 0.47),
    parts=[
        part("tap", "tap", None, (3.53, 1.0, 2.30), 0, 1, ("Turn on", "Turn off")),
        part("drawer", "slide", (1, 0, 0), (3.92, 0.60, 2.30), 0, 0.30),
    ],
    uses=[
        use("wash", "Wash hands", "sink_wash", (4.19, 2.30, WEST), touch=(3.72, 0.92, 2.30)),
        use("teeth", "Brush teeth", "teeth_brush", (4.10, 2.40, WEST), touch=(3.60, 0.95, 2.60), holds="toothbrush"),
    ],
)
thing("mirror_bath", "Mirror", "mirror", "bath", (3.465, 2.30), EAST, (0.90, 0.85, 0.03), y=1.12, block=False)
thing(
    "washer",
    "Washing machine",
    "washer",
    "bath",
    (5.05, 1.30),
    WEST,
    (0.60, 0.85, 0.58),
    parts=[part("door", "hinge", UP, (4.76, 0.45, 1.52), 0, 1.9), part("run", "switch", None, (4.76, 0.78, 1.30), 0, 1, ("Start", "Stop"))],
    uses=[use("load", "Do the washing", "drawer_low", (4.32, 1.30, EAST), touch=(4.76, 0.45, 1.30))],
)
thing("basket", "Laundry basket", "basket", "bath", (3.64, 1.70), EAST, (0.26, 0.30, 0.26), y=0.0, block=False)
thing("duck", "Rubber duck", "duck", "bath", (5.02, 0.10), SOUTH - 0.6, (0.08, 0.09, 0.10), y=0.55, small=True, block=False, on="bathtub")
thing(
    "switch_bath",
    "Light switch",
    "switch",
    "bath",
    (5.345, 1.82),
    WEST,
    (0.08, 0.08, 0.012),
    y=1.06,
    block=False,
    uses=[use("press", "Switch the light", "switch_press", (4.98, 1.98, EAST + 0.2), touch=(5.34, 1.10, 1.82))],
    parts=[part("light", "switch", None, (5.34, 1.10, 1.82), 0, 1, ("Switch on", "Switch off"))],
)

# ---------------------------------------------------------------- entrance
thing(
    "shoe_bench",
    "Shoe bench",
    "bench",
    "entrance",
    (6.49, 1.60),
    WEST,
    (0.95, 0.46, 0.32),
    uses=[use("shoes", "Put on shoes", "bench_shoes", (6.33 - GAP, 1.60, WEST), (6.48, 0.46, 1.60, WEST), touch=(6.10, 0.08, 1.60))],
    proxy=[(0, 0.23, 0, 0.95, 0.46, 0.32, 0.02)],
)
thing(
    "coats",
    "Coat hooks",
    "hooks",
    "entrance",
    (6.58, 1.69),
    WEST,
    (1.20, 1.00, 0.14),
    y=0.80,
    block=False,
    uses=[use("coat", "Take the coat", "coat_take", (6.07, 1.19, EAST), touch=(6.56, 1.62, 1.19))],
)
thing("coat", "Coat", "coat", "entrance", (6.566, 1.69), WEST, (0.38, 0.68, 0.12), y=1.02, small=True, block=False, on="coats")
thing("doormat", "Doormat", "rug", "entrance", (6.05, 0.42), SOUTH, (0.75, 0.015, 0.45), block=False)
thing(
    "vacuum",
    "Vacuum cleaner",
    "vacuum",
    "entrance",
    (6.55, 2.62),
    WEST,
    (0.25, 1.12, 0.20),
    uses=[use("vacuum", "Vacuum", "vacuum_clean", (6.72, 6.00, SOUTH), fetch=(6.16, 2.62, EAST), touch=(6.50, 1.00, 2.62), holds="vacuum")],
)
thing("picture_entrance", "Picture", "picture", "entrance", (5.465, 1.20), EAST, (0.50, 0.70, 0.02), y=1.25, block=False)

# ---------------------------------------------------------------- balcony
thing(
    "railing",
    "Railing",
    "railing",
    "balcony",
    (6.70, 9.42),
    NORTH,
    (3.60, 1.05, 0.05),
    uses=[use("look", "Look at the view", "rail_lean", (6.70, 9.42 - 0.025 - GAP, SOUTH), touch=(6.70, 1.05, 9.42))],
)
thing("plant_balcony", "Olive tree", "plant", "balcony", (8.12, 8.98), WEST, (0.55, 1.30, 0.55))
thing(
    "stool",
    "Stool",
    "chair",
    "balcony",
    (5.35, 8.95),
    EAST,
    (0.44, 0.46, 0.44),
    uses=[use("sit", "Sit down", "chair_sit", (5.57 + GAP, 8.95, EAST), (5.40, 0.46, 8.95, EAST))],
    proxy=[(0, 0.23, 0, 0.42, 0.46, 0.42, 0.03)],
)

# ---------------------------------------------------------------- doors: hinge (plan u, v), swing, from which side they are opened
DOORS = [
    # opening, title, room of the leaf, hinge, open angle, stand, handle
    ("door_front", "Front door", "entrance", (5.60, 0.0), -1.55, (6.10, 0.62, NORTH), (6.45, 1.02, 0.02)),
    ("door_bath", "Bathroom door", "bath", (5.35, 2.815), 1.50, (5.86, 2.40, WEST), (5.46, 1.02, 2.05)),
    ("door_bedroom", "Bedroom door", "bedroom", (3.35, 4.285), -1.50, (3.86, 4.72, WEST), (3.46, 1.02, 5.05)),
    ("door_study", "Study door", "study", (3.35, 3.965), 1.50, (3.86, 3.52, WEST), (3.46, 1.02, 3.20)),
]

# ---------------------------------------------------------------- more lamps, windows that open, and a use for every movement
thing(
    "lamp_kitchen",
    "Ceiling lamp",
    "lamp",
    "kitchen",
    (7.55, 1.70),
    SOUTH,
    (0.36, 0.14, 0.36),
    y=2.46,
    block=False,
    parts=[part("light", "switch", None, (7.55, 2.50, 1.70), 0, 1, ("Switch on", "Switch off"))],
)
thing(
    "lamp_bath",
    "Ceiling lamp",
    "lamp",
    "bath",
    (4.42, 1.85),
    SOUTH,
    (0.34, 0.14, 0.34),
    y=2.46,
    block=False,
    parts=[part("light", "switch", None, (4.42, 2.50, 1.85), 0, 1, ("Switch on", "Switch off"))],
)
thing(
    "lamp_entrance",
    "Ceiling lamp",
    "lamp",
    "entrance",
    (6.05, 1.60),
    SOUTH,
    (0.34, 0.14, 0.34),
    y=2.46,
    block=False,
    parts=[part("light", "switch", None, (6.05, 2.50, 1.60), 0, 1, ("Switch on", "Switch off"))],
)
# which lamps a switch on the wall works
SWITCHES = dict(
    switch_hall=("dining_lamp", "fan"),
    switch_kitchen=("lamp_kitchen",),
    switch_bedroom=("lamp_bedroom",),
    switch_study=("lamp_study",),
    switch_bath=("lamp_bath",),
)
window(
    "window_bedroom",
    "Window",
    "bedroom",
    (1.70, 8.125),
    NORTH,
    1.60,
    1.80,
    0.45,
    uses=[
        use("open", "Open the window", "window_open", (1.56, 7.57, SOUTH), touch=(1.70, HANDLE, 7.99)),
        use("close", "Close the window", "window_close", (1.56, 7.57, SOUTH), touch=(1.70, HANDLE, 7.99)),
        use("clean", "Clean the window", "window_clean", (1.70, 7.57, SOUTH), touch=(1.70, 1.30, 8.0), holds="cloth"),
        use("look", "Look out", "window_look", (1.70, 7.57, SOUTH)),
    ],
)
window("window_study", "Window", "study", (-0.125, 2.20), EAST, 1.60, 1.35, 0.90)
window("window_kitchen", "Window", "kitchen", (7.60, -0.125), SOUTH, 1.20, 0.98, 1.12)
thing("towel_rail", "Towel rail", "rail", "bath", (3.52, 2.90), EAST, (0.27, 0.02, 0.10), y=1.04, block=False)
thing(
    "towel",
    "Towel",
    "towel",
    "bath",
    (3.52, 2.90),
    EAST,
    (0.21, 0.55, 0.10),
    y=0.52,
    block=False,
    uses=[
        use("take", "Take the towel", "towel_take", (4.05, 2.72, WEST + 0.30), touch=(3.60, 1.05, 2.88), holds="towel"),
        use("dry", "Dry the hair", "towel_dry", (4.22, 2.66, WEST + 0.30), holds="towel"),
    ],
)


SIT, TV_SEAT = (SOFA + GAP, 6.50, EAST), (SOFA - 0.38, 0.43, 6.50, EAST)
more(
    "sofa",
    *[
        use(d, l, k, SIT, TV_SEAT, holds=h)
        for d, l, k, h in (
            ("look", "Look around", "sofa_look", None),
            ("phone", "Use the phone", "sofa_phone", "phone"),
            ("laugh", "Laugh", "sofa_laugh", None),
            ("wave", "Wave", "sofa_wave", None),
            ("cushion", "Hug a cushion", "cushion_hug", "cushion_a"),
        )
    ],
)
more("tv", use("remote", "Change the channel", "tv_remote", SIT, TV_SEAT, holds="remote"))
more("ukulele", use("play", "Play the ukulele", "ukulele_play", SIT, TV_SEAT, fetch=(2.95, 0.62, NORTH), holds="ukulele"))
RUG = (6.45, 6.50, EAST)
more(
    "rug",
    use("calm", "Meditate", "floor_calm", (6.40, 6.50, EAST), (6.40, 0.012, 6.50, EAST)),
    use("toes", "Touch the toes", "stretch_down", RUG),
    use("tree", "Yoga: tree", "yoga_tree", RUG),
    use("warrior", "Yoga: warrior", "yoga_warrior", RUG),
    use("dance", "Dance a little", "dance_easy", RUG),
    use("groove", "Groove", "dance_groove", RUG),
    use("jump", "Jump", "jump", RUG),
    use("joy", "Jump for joy", "jump_joy", RUG),
    use("box", "Carry a box", "carry", (6.45, 7.10, NORTH), holds="box"),
)
more("rug_study", use("lunge", "Lunges", "exercise_lunge", (2.10, 2.30, SOUTH)), use("jog", "Jog on the spot", "exercise_jog", (2.10, 2.30, SOUTH)))
more(
    "desk_chair",
    *[
        use(d, l, k, STUDY_STAND, STUDY_SEAT, seat0=STUDY_SEAT0, holds=h)
        for d, l, k, h in (
            ("write", "Write", "desk_write", "pen"),
            ("think", "Think", "desk_think", None),
            ("yawn", "Yawn and stretch", "desk_yawn", None),
        )
    ],
)
for q in ("chair_nw", "chair_ne", "chair_sw", "chair_se"):
    u = next(t for t in THINGS if t["id"] == q)["uses"][1]
    more(q, dict(u, do="drink", label="Drink", clip="chair_drink", holds="cup_kitchen", touch=None))
for q, far in (("lie", ""), ("lie_far", "_far")):
    u = next(k for k in next(t for t in THINGS if t["id"] == "bed")["uses"] if k["do"] == q)
    more(
        "bed",
        *[
            dict(u, do=d + far, label=l, clip=k, holds=h)
            for d, l, k, h in (
                ("side", "Sleep on the side", "sleep_side", None),
                ("restless", "Turn over in sleep", "sleep_restless", None),
                ("wake", "Wake up", "sleep_stretch", None),
                ("cover", "Pull up the blanket", "blanket_up", "blanket"),
                ("uncover", "Throw the blanket off", "blanket_off", "blanket"),
            )
        ][: 5 if not far else 3],
    )
u = next(k for k in next(t for t in THINGS if t["id"] == "bed")["uses"] if k["do"] == "lie")
more("alarm", dict(u, do="stop", label="Switch off the alarm", clip="bed_alarm"))
more(
    "bed",
    use("fold", "Fold the blanket back", "bed_fold", (1.35, NORTH_EDGE - GAP, SOUTH), touch=(1.35, 0.58, 5.90), holds="blanket"),
    use("pillow", "Shake the pillow", "pillow_shake", (0.68, NORTH_EDGE - GAP, SOUTH), touch=(0.39, 0.555, 5.692), holds="pillow"),
    use("bounce", "Jump on the bed", "bed_bounce", (2.42, 6.40, WEST), (1.20, 0.52, 6.40, EAST)),
)
more(
    "worktop_n",
    use("cupboard", "Look into the cupboard", "cupboard_low", (6.99, 1.02, NORTH), touch=(7.24, 0.60, 0.62)),
    use("tap", "Turn the tap", "tap_turn", (7.62, 0.805, NORTH + 0.40), touch=(7.66, 1.0, 0.10)),
    use("drawer", "Open the drawer", "drawer_open", (8.08, 1.05, NORTH), touch=(8.20, 0.76, 0.62)),
)
more(
    "worktop_e",
    use("oven", "Look into the oven", "oven_open", (7.93, 1.40, EAST), touch=(8.37, 0.76, 1.40)),
    use("drawer", "Open the low drawer", "drawer_low", (7.93, 1.88, EAST), touch=(8.37, 0.38, 2.00)),
    use("wipe", "Clean the worktop", "counter_wipe", (8.11, 1.80, EAST), touch=(8.60, 0.925, 1.80), holds="cloth"),
)
more("cupboards", use("open", "Open the wall cupboard", "cupboard_open", (8.20, 1.52, EAST), touch=(8.62, 1.52, 1.42)))
more("coffee_table", use("wipe", "Clean the low table", "low_wipe", (5.90, 6.50, WEST), touch=(5.45, 0.395, 6.50), holds="cloth"))
more("bookshelf", use("put", "Put a book back", "shelf_put", (4.75, 3.72, NORTH), touch=(4.75, 1.28, 3.30), holds="book"))
more("shelf_study", use("put", "Put a book back", "shelf_put", (1.40, 3.42, SOUTH), touch=(1.40, 1.28, 3.78), holds="book"))
more("dining_table", use("set", "Set the table", "table_set", (6.42, DINING, EAST), touch=(6.84, 0.77, DINING), holds="plate"))
more("fruit", use("eat", "Eat an apple", "eat_apple", (8.08, 1.10, NORTH + 0.55), holds="apple"))
more("cup_kitchen", use("drink", "Drink", "drink", (7.10, 0.95, NORTH), holds="cup_kitchen"))
more("broom", use("mop", "Mop the floor", "mop_floor", (7.55, 1.75, SOUTH), fetch=(7.22, 2.62, WEST), touch=(6.84, 1.10, 2.62), holds="mop"))
more("lamp_bed_n", use("switch", "Switch the lamp", "lamp_touch", (0.74, 5.30, WEST + 0.10), touch=(0.30, 0.80, 5.27)))
more("lamp_bed_s", use("switch", "Switch the lamp", "lamp_touch", (0.72, 7.60, WEST), touch=(0.30, 0.80, 7.53)))
more("lamp_desk", use("switch", "Switch the lamp", "lamp_touch", (1.05, 1.30, WEST + 0.60), touch=(0.55, 1.00, 1.70)))
more("floor_lamp", use("switch", "Switch the floor lamp", "lamp_tall", (4.50, 7.75, WEST + 0.05), touch=(3.77, 1.25, 7.82)))
more("fan", use("hot", "Cool down", "fan_self", (6.45, 6.50, EAST)))
for q, mid in (("curtain_hall_l", 6.70), ("curtain_bed_l", 1.70)):
    more(
        q,
        use("open", "Open the curtains", "curtains_open", (mid, 7.54, SOUTH), touch=(mid, 1.45, 7.92)),
        use("close", "Close the curtains", "curtains_close", (mid, 7.54, SOUTH), touch=(mid, 1.45, 7.92)),
    )
more(
    "mirror",
    use("hair", "Brush hair", "hair_brush", (2.62, 6.40, EAST), holds="brush"),
    use("spin", "Turn around", "dress_spin", (2.56, 6.40, EAST)),
    use("smooth", "Smooth the clothes", "dress_smooth", (2.62, 6.40, EAST)),
    use("pose", "Pose", "pose_hip", (2.62, 6.40, EAST)),
)
more("coats", use("jacket", "Look at the coat", "coat_look", (6.116, 1.69, EAST), touch=(6.566, 1.61, 1.69), holds="coat"))
for name, on, do in (("coat", "coats", "jacket"), ("pillow", "bed", "pillow")):  # the same when one points at the thing itself
    more(name, next(u for t in THINGS if t["id"] == on for u in t["uses"] if u["do"] == do))
more("railing", use("breathe", "Breathe deeply", "breathe", (6.70, 9.42 - 0.025 - GAP, SOUTH)))
more(
    "basin",
    use("hands", "Wash hands well", "hands_wash", (4.19, 2.30, WEST)),
    use("face", "Wash the face", "face_wash", (4.19, 2.30, WEST)),
    use("tap", "Turn the tap", "tap_turn", (4.03, 2.26, WEST), touch=(3.59, 1.0, 2.30)),
)
more(
    "toilet",
    use("sit", "Sit down", "toilet_sit", (4.17, 1.36, EAST), (3.75, 0.42, 1.36, EAST)),
    use("flush", "Flush", "toilet_flush", (4.14, 1.42, WEST), touch=(3.47, 1.0, 1.36)),
    use("lid", "Close the lid", "toilet_lid", (4.17, 1.44, WEST), touch=(3.75, 0.80, 1.36)),
)
more("washer", use("open", "Look into the washing machine", "washer_open", (4.34, 1.40, EAST), touch=(4.76, 0.52, 1.30)))
TUB_FLOOR, OUTSIDE, UNDER = 0.125, (4.30, 1.07, NORTH), (4.30, 0.42, NORTH)
for d, l, k in (("shower", "Take a shower", "shower_soap"), ("hair", "Wash hair", "shower_hair"), ("water", "Enjoy the water", "shower_face")):
    more("bathtub", dict(use(d, l, k, UNDER), step=dict(clip="tub_step", stand=OUTSIDE, y=TUB_FLOOR)))
more(
    "bathtub",
    dict(
        use("bathe", "Take a bath", "bath_lie", (4.38, 0.42, WEST), (4.63, TUB_FLOOR, 0.42, EAST), lie=True),  # the feet to the tap
        step=dict(clip="tub_step", stand=(4.38, 1.07, NORTH), y=TUB_FLOOR),
    ),
    use("clean", "Clean the bath", "tub_scrub", (4.45, 1.07, NORTH), touch=(4.45, 0.50, 0.62), holds="cloth"),
)

# which part of the thing that is, where the name of the clip does not say it
PARTS = {
    ("worktop_n", "cupboard"): "cupboard_a",
    ("worktop_n", "drawer"): "drawer_a",
    ("worktop_e", "drawer"): "drawer_d",
    ("worktop_e", "oven"): "oven",
    ("worktop_e", "cook"): "hob",
    ("cupboards", "open"): "b",
    ("wardrobe", "open"): "right",
    ("fridge", "open"): "door",
    ("washer", "open"): "door",
    ("washer", "load"): "door",
    ("toilet", "flush"): "flush",
    ("toilet", "lid"): "lid",
    ("toilet", "sit"): "lid",
    ("bathtub", "shower"): "shower",
    ("bathtub", "hair"): "shower",
    ("bathtub", "water"): "shower",
    ("bathtub", "bathe"): "tap",
    ("tv", "watch"): "power",
    ("tv", "remote"): "power",
    # some uses move a part of something else
    ("alarm", "stop"): ("bed", "blanket"),
    ("book_bed", "read"): ("bed", "blanket"),
    ("laptop", "work"): ("desk_chair", "draw"),
}

# glass doors that slide: opening, title, room, how far; where one stands to open it and where the hand goes; where one stands to look out
SLIDERS = [("door_balcony", "Balcony door", "hall", 0.92, (6.42, 7.62, SOUTH), (6.27, 1.05, 8.03), (7.75, 7.60, SOUTH))]

# what a part is called where the thing has several
PART_NAMES = {
    ("tv", "power"): "TV",
    ("tv", "channel"): "TV channel",
    ("fan", "spin"): "Fan",
    ("fan", "light"): "Lamp of the fan",
    ("worktop_n", "tap"): "Kitchen tap",
    ("worktop_n", "under_sink"): "Cupboard under the sink",
    ("worktop_n", "cupboard_a"): "Cupboard",
    ("worktop_n", "drawer_a"): "Upper drawer",
    ("worktop_n", "drawer_b"): "Lower drawer",
    ("worktop_e", "oven"): "Oven",
    ("worktop_e", "hob"): "Hob",
    ("worktop_e", "drawer_c"): "Upper drawer",
    ("worktop_e", "drawer_d"): "Lower drawer",
    ("cupboards", "a"): "Left wall cupboard",
    ("cupboards", "b"): "Right wall cupboard",
    ("fridge", "door"): "Fridge",
    ("fridge", "freezer"): "Freezer",
    ("wardrobe", "left"): "Wardrobe, left door",
    ("wardrobe", "right"): "Wardrobe, right door",
    ("bathtub", "tap"): "Bath tap",
    ("bathtub", "shower"): "Shower",
    ("toilet", "lid"): "Toilet lid",
    ("toilet", "flush"): "Flush",
    ("basin", "tap"): "Basin tap",
    ("basin", "drawer"): "Basin drawer",
    ("washer", "door"): "Washing machine door",
    ("washer", "run"): "Washing machine",
    ("desk", "drawer"): "Desk drawer",
    ("bedside_n", "drawer"): "Bedside drawer",
    ("bedside_s", "drawer"): "Bedside drawer",
}

# how things stand when somebody comes in
AT_FIRST = {"door_bath.leaf": 1, "door_bedroom.leaf": 1, "door_study.leaf": 1, "lamp_bath.light": 1, "lamp_entrance.light": 1}

# where water comes out (the end of the tap), how deep it falls and how warm it is; the shower: its width comes before that; the bath: middle,
# half sizes at two heights of the water; the towel: where the open one touches whoever dries their hair with it, and how far it reaches
WATER = dict(
    taps=[
        ("worktop_n", "tap", (7.60, 1.086, 0.275), 0.744, 42),
        ("basin", "tap", (3.655, 0.954, 2.30), 0.792, 36),
        ("bathtub", "tap", (3.595, 0.708, 0.42), 0.127, 38),
    ],
    shower=("bathtub", "shower", (4.30, 2.088, 0.42), 0.108, 38),
    bath=dict(thing="bathtub", tap=2, at=(4.32, 0.42), half=((0.715, 0.285), (0.765, 0.305)), high=(0.16, 0.33), empty=0.126, full=0.43),
    towel=dict(thing="towel", at=(0.0, 0.04, 0.0), reach=0.16),
)

# lamp, where the light is (u, height, v), radius of the shade, how much goes up, down and through the shade, colour, strength
LAMPS = [
    ("dining_lamp", 7.55, 1.72, DINING, 0.10, 0.15, 1.0, 0.10, (1.0, 0.74, 0.46), 1.5),
    ("floor_lamp", 3.62, 1.42, 7.84, 0.10, 0.9, 0.9, 0.45, (1.0, 0.70, 0.42), 0.9),
    ("fan", 6.00, 2.24, 6.50, 0.10, 0.05, 1.0, 0.8, (1.0, 0.78, 0.52), 1.5),
    ("lamp_kitchen", 7.55, 2.42, 1.70, 0.16, 0.10, 1.0, 0.8, (1.0, 0.82, 0.60), 1.5),
    ("lamp_bedroom", 1.75, 2.40, 6.10, 0.20, 0.10, 1.0, 0.8, (1.0, 0.76, 0.50), 1.3),
    ("lamp_bed_n", 0.16, 0.80, 5.27, 0.07, 0.9, 0.9, 0.45, (1.0, 0.66, 0.38), 0.42),
    ("lamp_bed_s", 0.16, 0.80, 7.53, 0.07, 0.9, 0.9, 0.45, (1.0, 0.66, 0.38), 0.42),
    ("lamp_study", 1.70, 2.40, 2.05, 0.20, 0.10, 1.0, 0.8, (1.0, 0.80, 0.56), 1.4),
    ("lamp_desk", 0.27, 1.08, 1.80, 0.04, 0.0, 1.0, 0.05, (1.0, 0.74, 0.48), 0.60),
    ("lamp_bath", 4.42, 2.42, 1.85, 0.15, 0.10, 1.0, 0.8, (1.0, 0.86, 0.68), 1.3),
    ("lamp_entrance", 6.05, 2.42, 1.60, 0.15, 0.10, 1.0, 0.8, (1.0, 0.78, 0.52), 1.0),
]

# windows as sources of daylight: opening, middle, half width along, half height, axis it runs along, the way into the room
PORTALS = [
    ("door_balcony", 6.70, 1.13, 8.25, 1.45, 1.10, "u", (0, 0, -1)),
    ("window_bedroom", 1.70, 1.35, 8.25, 0.74, 0.86, "u", (0, 0, -1)),
    ("window_study", -0.25, 1.575, 2.20, 0.74, 0.63, "v", (1, 0, 0)),
    ("window_kitchen", 7.60, 1.61, -0.25, 0.55, 0.46, "u", (0, 0, 1)),
]

# pictures on the walls: name, room, width, height, which one (0 hills, 1 eucalyptus, 2 village), width of the mount, where, turn
PICTURES = [
    ("picture_hall", "hall", 1.10, 0.80, 0, 0.07, (3.46, 1.25, 6.50), EAST),
    ("picture_bed", "bedroom", 0.72, 0.92, 1, 0.08, (0.012, 1.28, 6.40), EAST),
]
