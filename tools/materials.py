"""The materials. file: a picture of home/surface (and <file>_rise.webp, its relief); size: metres per repeat, None for a picture that is
shown once; tint: sRGB colour the picture is multiplied with; tone: its mean colour, for the light that bounces off it;
rough, metal: 0 to 1; bump: strength of the relief; sheen: bright rim of cloth; big: 1024 instead of 512 points wide;
kind: how the page draws it. surface.py turns a photograph into such a picture."""


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))


def mat(file=None, size=1.0, tint="ffffff", tone=None, rough=0.6, metal=0.0, bump=1.0, sheen=0.0, kind="plain", big=False):
    return dict(
        file=file,
        size=size,
        tint=rgb(tint),
        tone=rgb(tone) if tone else None,
        rough=rough,
        metal=metal,
        bump=bump,
        sheen=sheen,
        kind=kind,
        big=big,
    )


M = dict(
    # plain colours; the colour itself comes with the points
    white=mat(rough=0.45),
    matt=mat(rough=0.85),
    paint=mat(rough=0.38),
    ceramic=mat(rough=0.08),
    plastic=mat(rough=0.35),
    rubber=mat(rough=0.75),
    chrome=mat(rough=0.12, metal=1),
    steel=mat(rough=0.32, metal=1),
    brass=mat(rough=0.25, metal=1),
    black=mat(rough=0.42),
    glossy=mat(rough=0.05),
    paper=mat(rough=0.9),
    # rooms
    wall=mat("wall", 1.6, tone="ffffff", rough=0.92, bump=0.35),
    ceiling=mat(rough=0.95, tint="f8f6f1"),
    floor=mat("floor", 1.55, tone="c39d74", rough=0.42, bump=0.6, big=True),
    tiles=mat("tiles", 1.8, tone="d6cfc4", rough=0.30, bump=0.5, big=True),
    wall_tiles=mat("wall_tiles", 1.3, tone="f1eee7", rough=0.12, bump=0.8, big=True),
    splash=mat("splash", 1.0, tone="f0ebe1", rough=0.10, bump=0.7),
    deck=mat("deck", 1.6, tone="a08468", rough=0.7, big=True),
    plaster_out=mat("plaster_out", 1.6, tone="e6dfd3", rough=0.95),
    # wood
    oak=mat("oak", 1.0, tone="c9a880", rough=0.45, bump=0.35, big=True),
    oak_light=mat("oak_light", 1.0, tone="d8bd98", rough=0.5, bump=0.35),
    walnut=mat("walnut", 1.0, tone="8a6348", rough=0.42, bump=0.35),
    # stone
    stone=mat("stone", 2.2, tone="e9e4da", rough=0.18, bump=0.0),
    # cloth
    boucle=mat("boucle", 0.55, tone="ddd2c1", rough=0.95, bump=1.0, sheen=0.35, big=True),
    linen=mat("linen", 0.42, tone="ffffff", rough=0.92, bump=0.8, sheen=0.25),
    curtain=mat("linen", 0.42, tone="ffffff", rough=0.92, bump=0.5, sheen=0.2, kind="thin"),
    velvet=mat("velvet", 0.5, tone="ffffff", rough=0.8, bump=0.6, sheen=0.8),
    knit=mat("knit", 0.30, tone="ffffff", rough=0.95, bump=1.0, sheen=0.4),
    waffle=mat("waffle", 0.34, tone="ffffff", rough=0.95, bump=1.0, sheen=0.3),
    terry=mat("terry", 0.30, tone="ffffff", rough=0.98, bump=1.0, sheen=0.4),
    wool=mat("wool", 0.30, tone="ffffff", rough=0.95, bump=0.8, sheen=0.3),
    jute=mat("jute", 0.30, tone="b79b72", rough=0.95, bump=1.0),
    printed=mat("printed", 0.45, tone=None, rough=0.92, sheen=0.25),
    leaf=mat(rough=0.45, kind="thin"),
    leather=mat("leather", 0.8, tone="ffffff", rough=0.45, bump=0.7),
    # pictures
    rug_hall=mat("rug_hall", None, rough=0.97, sheen=0.3, big=True),
    rug_bed=mat("rug_bed", None, rough=0.97, sheen=0.3, big=True),
    rug_study=mat("rug_study", None, rough=0.97, sheen=0.3),
    art=mat("art", None, rough=0.7, big=True),
    books=mat("books", None, rough=0.6),
    # special ones
    glass=mat(rough=0.03, kind="glass"),
    mirror=mat(rough=0.0, metal=1, kind="mirror"),
    screen=mat(rough=0.08, kind="tv"),
    laptop=mat(rough=0.1, kind="screen"),
    shade=mat("linen", 0.42, tone="ffffff", rough=0.9, kind="shade"),
    bulb=mat(kind="bulb"),
    hot=mat(kind="hot", rough=0.1),
    water=mat(kind="water", rough=0.02),
    view=mat(kind="view"),
)
