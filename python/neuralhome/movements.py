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


def slid(stand, seat0, seat, u=1.0):
    """Where the feet of somebody stand, and which way they look, when the chair they sit on has gone from seat0 to seat; u: this part of the way.
    They keep their place to the chair"""
    dx, dz, turn = stand[0] - seat0[0], stand[1] - seat0[2], math.remainder(seat[3] - seat0[3], 2 * math.pi) * u
    c, s = math.cos(turn), math.sin(turn)
    return seat0[0] + (seat[0] - seat0[0]) * u + dx * c + dz * s, seat0[2] + (seat[2] - seat0[2]) * u - dx * s + dz * c, stand[2] + turn


def wanted(clip, stand, seat=None, touch=None, lie=False, **more):
    """a wish: the name of a movement and what it has to fit. more: other options of its rule"""
    w = dict(clip=clip, **more)
    if seat:
        w["seat"] = seen_from(stand, seat)
        if lie and abs(across := math.sin(seat[3] - stand[2])) > 0.5:  # not in the bath, where one lies down straight back
            w["head"] = "left" if across > 0 else "right"
    if touch:
        w["touch"] = seen_from(stand, touch)
    return w


def needs(u):
    """all the movements for a use of the home (`Flat.use`), one after the other: [(part of the errand, wish), ...]"""
    out, seat = [], u.get("seat0") or u.get("seat")
    if s := u.get("step"):  # over the edge of the bath and back. The floor there is raised by the Resident (`lift`), so the step itself goes level
        out += [("over", wanted(s["clip"], s["stand"], up=0.0)), ("back", wanted(s["clip"], s["stand"], up=0.0, reverse=True))]
    if f := u.get("fetch"):
        at = u.get("touch") or [f[0] + 0.45 * math.sin(f[2]), 1.0, f[1] + 0.45 * math.cos(f[2])]
        out.append(("take", wanted("pick_up" if at[1] < LOW else TAKE, f, touch=at)))
    if s and seat:  # heights count from the floor under the feet
        seat = [seat[0], seat[1] - s["y"], *seat[2:]]
    main = wanted(u["clip"], u["stand"], seat, lie=u.get("lie", False))
    if u.get("touch") and not f:
        moves = u.get("seat0") and u.get("seat")  # the hand only gets to work when the chair is at the table
        main["touch"] = seen_from(slid(u["stand"], u["seat0"], u["seat"]) if moves else u["stand"], u["touch"])
    out.append(("main", main))
    return out
