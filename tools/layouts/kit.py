"""The words a layout is written in: rooms, walls, openings, things, their moving parts and what can be done with them.

A layout is written in plan coordinates (u to the east, v to the south, metres), as on an architect's drawing.
Angles: 0 looks to the south (+v), growing towards the east (+u)."""

from math import pi

SOUTH, EAST, NORTH, WEST = 0.0, pi / 2, pi, -pi / 2
UP = (0, 1, 0)
CEILING = 2.6
INNER, OUTER = 0.10, 0.25  # thickness of the walls
RADIUS = 0.22  # of a person on the walking grid
GAP = 0.26  # from the front edge of a seat to the middle of the feet
HANDLE = 1.42  # height of the handle of a window
THINGS = []


def use(do, label, clip, stand, seat=None, seat0=None, lie=False, touch=None, fetch=None, holds=None):
    """One thing a person can do. clip: name of the movement for it. seat0: where one sits down when the chair is drawn out first; the
    chair then moves with the person to `seat`."""
    return dict(do=do, label=label, clip=clip, stand=stand, seat=seat, seat0=seat0, lie=lie, touch=touch, fetch=fetch, holds=holds)


def part(name, kind, axis, pivot, a, b, label=("Open", "Close"), title=None, back=None):
    """Something that moves: hinge (radians round the axis), slide (metres along it), switch, tap, chair (drawn from the table), blanket
    (0 made, 1 folded back, 2 over whoever lies there). Pivot in the plan with height. back: seconds after which it goes back by itself."""
    return dict(id=name, kind=kind, axis=axis, pivot=pivot, a=a, b=b, label=label, title=title, back=back)


def thing(name, title, kind, room, at, turn, size, uses=(), parts=(), proxy=(), block=True, on=None, y=0.0, small=False, look=None, cover=None):
    """at: middle of its foot in the plan. size: width, height, depth seen from its front. block: one has to walk round it.
    on: what it stands on. small: can be picked up. proxy: boxes for collisions, in the thing's own frame:
    (x, y, z of the middle, w, h, d, rounding), y up from its foot, z to its front; without them plan.py takes its size. look: which piece of furniture is
    drawn (meshes.py). cover: only beds: colour of the blanket (light, not sRGB) and height of the mattress it lies on."""
    THINGS.append(
        dict(
            id=name,
            name=title,
            kind=kind,
            room=room,
            at=at,
            y=y,
            turn=turn,
            size=size,
            uses=list(uses),
            parts=list(parts),
            proxy=list(proxy),
            block=block,
            on=on,
            small=small,
            look=look or name,
            cover=cover,
        )
    )


def more(name, *uses):
    """further uses for a thing that is already there"""
    next(t for t in THINGS if t["id"] == name)["uses"] += uses


def window(name, title, room, at, turn, wide, high, y, uses=()):
    """two wings, hung at the outer edges, that open into the room. The wall is .25 thick, the wings lie .06 behind its inner face"""
    from math import cos, sin

    c, s = round(cos(turn), 6), round(sin(turn), 6)
    edge = lambda x, z: (at[0] + c * x + s * z, y + high / 2, at[1] - s * x + c * z)
    thing(
        name,
        title,
        "window",
        room,
        at,
        turn,
        (wide, high, 0.25),
        y=y,
        block=False,
        uses=uses,
        parts=[
            part("left", "hinge", UP, edge(-wide / 2 + 0.018, 0.065), 0, -1.75),
            part("right", "hinge", UP, edge(wide / 2 - 0.018, 0.065), 0, 1.75),
        ],
    )


# What moves while a clip runs: phase of the clip, from second, to second, where the part then is (0 shut, 1 open; None: the other way round),
# and which part, if it is not the one the thing is used by. Phases: "once", or "in", "loop" (as long as one likes) and "out"
ACTS = dict(
    door_open=[("once", 1.8, 2.9, 1)],
    door_close=[("once", 1.1, 2.4, 0)],
    door_slide=[("once", 1.4, 2.6, 1)],
    window_open=[("once", 1.8, 3.4, 1)],
    window_close=[("once", 1.1, 2.4, 0)],
    curtains_open=[("once", 1.2, 2.5, 0)],
    curtains_close=[("once", 1.2, 2.5, 1)],
    cupboard_open=[("once", 1.6, 2.6, 1), ("once", 3.4, 4.7, 0)],
    cupboard_low=[("once", 2.5, 3.5, 1), ("once", 4.4, 5.7, 0)],
    drawer_open=[("once", 1.4, 2.3, 1), ("once", 3.4, 4.5, 0)],
    drawer_low=[("once", 2.4, 3.5, 1), ("once", 4.5, 5.7, 0)],
    oven_open=[("once", 2.1, 3.3, 1), ("once", 4.4, 5.8, 0)],
    washer_open=[("in", 2.7, 3.7, 1), ("out", 0.5, 1.6, 0)],
    washer_load=[("once", 1.6, 2.6, 1), ("once", 5.2, 6.2, 0)],
    fridge_open=[("in", 1.6, 2.8, 1), ("out", 0.4, 1.5, 0)],
    wardrobe_open=[("in", 1.4, 2.5, 1), ("out", 0.3, 1.5, 0)],
    switch_press=[("once", 1.0, 1.1, None)],
    lamp_touch=[("once", 1.8, 1.9, None)],
    lamp_tall=[("once", 1.7, 1.8, None)],
    tap_turn=[("once", 1.7, 2.0, None)],
    toilet_flush=[("once", 1.8, 1.9, 1)],
    toilet_lid=[("once", 1.4, 2.3, None)],
    hands_wash=[("loop", 0.5, 0.8, 1), ("out", 0, 0.3, 0)],
    sink_wash=[("loop", 0.5, 0.8, 1), ("out", 0, 0.3, 0)],
    face_wash=[("loop", 0.5, 0.8, 1), ("out", 0, 0.3, 0)],
    shower_soap=[("loop", 0, 0.3, 1), ("out", 0, 0.3, 0)],
    shower_hair=[("loop", 0, 0.3, 1), ("out", 0, 0.3, 0)],
    shower_face=[("loop", 0, 0.3, 1), ("out", 0, 0.3, 0)],
    bath_lie=[("in", 0.2, 0.6, 1)],
    toilet_sit=[("in", 0, 0.8, 1)],
    stove_cook=[("loop", 0.3, 0.5, 1), ("out", 0, 0.2, 0)],
    tv_remote=[("loop", 0.5, 0.6, 1), ("loop", 1.5, 1.6, None, "channel")],
    sofa_tv=[("loop", 0.5, 0.6, 1)],
    # blankets
    bed_make=[("once", 0.5, 4.0, 0)],
    bed_fold=[("once", 0.5, 2.1, 1)],
    blanket_up=[("in", 0, 1.2, 1), ("loop", 0, 1.8, 2)],
    blanket_off=[("in", 0, 1.2, 2), ("loop", 0, 1.6, 1)],
    bed_sleep=[("in", 0, 1.2, 1), ("loop", 0, 1.8, 2), ("out", 0, 1.2, 1)],
    bed_read=[("in", 0, 1.2, 1), ("loop", 0, 1.8, 2), ("out", 0, 1.2, 1)],
    bed_alarm=[("in", 0, 1.2, 1), ("loop", 0, 1.8, 2), ("out", 0, 1.2, 1)],
    sleep_side=[("in", 0, 1.2, 1), ("loop", 0, 1.8, 2), ("out", 0, 1.2, 1)],
    sleep_restless=[("in", 0, 1.2, 1), ("loop", 0, 1.8, 2), ("out", 0, 1.2, 1)],
    sleep_stretch=[("in", 0, 1.2, 1), ("loop", 0, 1.8, 2), ("out", 0, 1.2, 1)],
    # chairs are drawn out, go to the table with whoever sits on them, and come back
    chair_sit=[("in", 0, 0.8, 1, "draw"), ("loop", 0, 1.0, 0, "draw"), ("out", 0, 1.0, 1, "draw")],
    chair_eat=[("in", 0, 0.8, 1, "draw"), ("loop", 0, 1.0, 0, "draw"), ("out", 0, 1.0, 1, "draw")],
    chair_drink=[("in", 0, 0.8, 1, "draw"), ("loop", 0, 1.0, 0, "draw"), ("out", 0, 1.0, 1, "draw")],
    desk_study=[("in", 0, 0.8, 1, "draw"), ("loop", 0, 1.0, 0, "draw"), ("out", 0, 1.0, 1, "draw")],
    desk_write=[("in", 0, 0.8, 1, "draw"), ("loop", 0, 1.0, 0, "draw"), ("out", 0, 1.0, 1, "draw")],
    desk_think=[("in", 0, 0.8, 1, "draw"), ("loop", 0, 1.0, 0, "draw"), ("out", 0, 1.0, 1, "draw")],
    desk_yawn=[("in", 0, 0.8, 1, "draw"), ("loop", 0, 1.0, 0, "draw"), ("out", 0, 1.0, 1, "draw")],
    desk_type=[("in", 0.8, 1.7, 1, "laptop.lid"), ("in", 0, 0.8, 1, "draw"), ("loop", 0, 1.0, 0, "draw"), ("out", 0, 1.0, 1, "draw")],
)
