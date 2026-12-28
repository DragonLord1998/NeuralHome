"""Makes the meshes from the layout: every thing at its place, sorted by room, part and material.

    python tools/meshes.py meshes.npz        what bake.py lights and pack.py packs for the page

LOOKS and KINDS say which function draws a thing: first the name in `look` (its id if the layout gives none), then its kind."""

import sys
import time

import numpy as np

import furnish_hall as H
import furnish_kitchen as K
import furnish_rooms as R
import layout as L
import shell
from materials import M, rgb

NAMES = list(M)
LOOKS = dict(
    rug=lambda t: H.rug(t, "rug_hall"),
    rug_bed=lambda t: H.rug(t, "rug_bed"),
    rug_study=lambda t: H.rug(t, "rug_study"),
    tv_board=R.tv_board,
    armchair=R.armchair,
    bookshelf=H.bookshelf,
    shelf_study=R.shelf_study,
    floor_lamp=H.floor_lamp,
    fan=H.ceiling_fan,
    coffee_table=H.coffee_table,
    dining_table=H.dining_table,
    desk_chair=R.desk_chair,
    stool=H.stool,
    worktop_n=K.worktop_n,
    worktop_e=K.worktop_e,
    cupboards=K.cupboards,
    mirror=R.mirror,
    mirror_bath=R.mirror_bath,
    cushion_a=H.sofa_cushion,
    cushion_b=H.sofa_cushion,
    watering_can=H.watering_can,
    blanket=H.blanket,
    doormat=H.doormat,
    shoe_bench=H.shoe_bench,
    coats=H.coats,
    coat=H.dark_coat,
    pillow=R.bed_cushion,
    vacuum=H.vacuum,
    picture_entrance=H.picture_entrance,
    railing=H.railing,
    alarm=R.alarm,
    board=K.board,
    fruit=K.fruit,
    pot=K.pot,
    kettle=K.kettle,
    broom=K.broom,
    laptop=R.laptop,
    ukulele=R.ukulele,
    duck=R.duck,
    basket=R.basket,
    towel=R.towel,
    towel_rail=R.towel_rail,
    toilet=R.toilet,
    basin=R.basin,
    bathtub=R.bathtub,
    washer=R.washer,
    fridge=K.fridge,
    desk=R.desk,
    wardrobe=R.wardrobe,
)
KINDS = dict(
    sofa=H.sofa,
    tv=H.tv,
    lamp=R.lamp,
    plant=R.plant,
    curtain=H.curtain,
    chair=H.dining_chair,
    switch=H.switch,
    cup=H.cup,
    book=H.one_book,
    bed=R.bed,
    bedside=R.bedside,
)


def makers():
    """(room, thing, part, Shape in the world)"""
    su, sv = L.SHIFT
    for room, *_ in L.ROOMS:
        yield room, "room", "", shell.room_shell(room).moved(-su, 0, -sv)
    yield L.ROOMS[0][0], "room", "", shell.thresholds().moved(-su, 0, -sv)
    if L.FACADE:
        yield L.OUTDOOR[0], "room", "front", shell.outside().moved(-su, 0, -sv)
    rooms = {o[0]: o[7] for o in L.OPENINGS}
    for name, part, s in shell.openings():
        if s.pieces:
            yield rooms[name], name, part, s.moved(-su, 0, -sv)
    for t in L.THINGS:
        if t["kind"] == "window":  # already part of the shell
            continue
        make = LOOKS.get(t["look"]) or KINDS[t["kind"]]
        u, v = t["at"]
        for part, s in make(t).items():
            if s.pieces:
                yield t["room"], t["id"], part, s.turned("y", t["turn"]).moved(u - su, t["y"], v - sv)
    for name, s in R.props().items():
        yield "props", *(name + ".").split(".")[:2], s
    for name, room, wide, high, which, mount, (u, y, v), turn in L.PICTURES:
        rect = ((0, 0, 0.333, 1), (0.333, 0, 0.667, 1), (0.667, 0, 1, 1))[which]
        s = H.picture_frame(wide, high, "art", rect, "oak", None, mount)
        yield room, name, "", s.turned("y", turn).moved(u - su, y, v - sv)


def main(to):
    t0 = time.time()
    out, groups, at = {k: [] for k in "v n uv c f m g flag flat".split()}, [], 0
    for room, thing, part, s in makers():
        if not s.pieces:  # a home without wide openings has no frames for them
            continue
        g = len(groups)
        groups.append((room, thing, part))
        for p in s.pieces:
            n = len(p["v"])
            c = p.get("c") or "#ffffff"
            out["v"].append(p["v"])
            out["n"].append(p["n"])
            out["uv"].append(p["uv"][:, :2] if len(p["uv"]) else np.zeros((n, 2)))
            out["c"].append(np.tile(rgb(c), (n, 1)))
            out["f"].append(p["f"] + at)
            out["m"].append(np.full(n, NAMES.index(p["m"])))
            out["g"].append(np.full(n, g))
            soft = np.round(np.broadcast_to(p.get("soft", 0.0), n) * 250).astype(int)  # 0 hard .. 250
            out["flag"].append(bool(p.get("inner")) | bool(p.get("two")) << 1 | bool(p.get("top")) << 2 | soft << 4)
            out["flat"].append(np.full(n, float(p.get("flat") or 0)))
            at += n
    a = {k: np.concatenate(q) for k, q in out.items()}
    bad = ~np.isfinite(a["v"]).all(1) | ~np.isfinite(a["n"]).all(1)
    a["n"] /= np.linalg.norm(a["n"], axis=1, keepdims=True) + 1e-12
    print(len(a["v"]), "points,", len(a["f"]), "triangles,", len(groups), "parts, not a number:", int(bad.sum()), f"in {time.time() - t0:.0f} s")
    by = {}
    tri = a["g"][a["f"][:, 0]]
    for g, n in zip(*np.unique(tri, return_counts=True)):
        by[groups[g][:2]] = by.get(groups[g][:2], 0) + n
    print("largest:", ", ".join(f"{k[1]} {n}" for k, n in sorted(by.items(), key=lambda q: -q[1])[:22]))
    np.savez_compressed(
        to,
        **{k: v.astype(np.float32) if v.dtype == np.float64 else v for k, v in a.items()},
        groups=np.array(groups),
        materials=np.array(NAMES),
    )


if __name__ == "__main__":
    main(sys.argv[1])
