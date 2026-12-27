"""Which movements the use of a thing needs, and what each of them has to fit: a seat is as high as it is, a tap where it is. Whoever makes or
keeps movements (NeuralMotion, a folder of files) finds the right one by such a wish."""

import math

TAKE = "lamp_touch"  # with this movement one takes something that stands about, and puts it back
LOW = 0.45  # metres: what lies lower is picked up
LATER = object()  # instead of a movement: it is still on its way, ask again


def seen_from(stand, place):
    """a place in the room as somebody sees it who stands there: metres to the left, up, ahead"""
    (x, z, a), (px, py, pz) = stand, place[:3]
    dx, dz = px - x, pz - z
    return [round(dx * math.cos(a) - dz * math.sin(a), 2), round(py, 2), round(dx * math.sin(a) + dz * math.cos(a), 2)]


def wanted(clip, stand, seat=None, touch=None, lie=False, **more):
    """a wish: the name of a movement and what it has to fit. more: other options of its rule"""
    w = dict(clip=clip, **more)
    if seat:
        w["seat"] = seen_from(stand, seat)
        if lie:
            w["head"] = "left" if math.sin(seat[3] - stand[2]) > 0 else "right"
    if touch:
        w["touch"] = seen_from(stand, touch)
    return w


def needs(u):
    """all the movements for a use of the home (`Flat.use`), one after the other: [(part of the errand, wish), ...]"""
    out = []
    if s := u.get("step"):  # over the edge of the bath and back. The floor there is raised by the Resident (`lift`), so the step itself goes level
        out += [("over", wanted(s["clip"], s["stand"], up=0.0)), ("back", wanted(s["clip"], s["stand"], up=0.0, reverse=True))]
    if f := u.get("fetch"):
        at = u.get("touch") or [f[0] + 0.45 * math.sin(f[2]), 1.0, f[1] + 0.45 * math.cos(f[2])]
        out.append(("take", wanted("pick_up" if at[1] < LOW else TAKE, f, touch=at)))
    out.append(
        ("main", wanted(u["clip"], u["stand"], u.get("seat0") or u.get("seat"), None if u.get("fetch") else u.get("touch"), u.get("lie", False)))
    )
    return out
