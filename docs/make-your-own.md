# Make your own home

A home begins as a **layout**: a Python file in `tools/layouts` with rooms, walls, openings, things and what can be done with them, in metres, as on an architect's drawing. `layouts/cabin.py` is a complete one with a single room (150 lines); `layouts/flat.py` is the two-bedroom flat; `layouts/kit.py` explains the words they are written in.

```
pip install numpy scipy numba warp-lang pillow
python tools/make.py cabin --rays 64
python serve.py          # then open http://localhost:8000/?home=cabin
```

This is how the cabin in `home` was made; without a graphics card by NVIDIA it took 12 minutes on a laptop with an Intel Core i3-8130U that was busy with other work (7 minutes of processor time). 512 rays, the usual number, leave less grain and take longer.

## Your own room

1. Copy `layouts/cabin.py` to `layouts/mine.py`. Change `ROOMS`, `WALLS` and `OPENINGS`; walls are given by their middle line.
2. `LAYOUT=mine python tools/plan.py --show` writes `home/mine.json` at once and prints the walking grid: `.` free, `#` blocked, `o` a place where somebody stands to use a thing. Move things until every `o` lies next to free floor.
3. Place things with `thing(...)`. `kind` and `look` say which piece of furniture is drawn: the lists `LOOKS` and `KINDS` in `meshes.py`.
4. `python tools/make.py mine` does everything, light included.
5. After a small change `python tools/make.py mine --keep` works out light only for points that are new. `--again lamp_desk` does a thing again whose surroundings have changed.

## The steps

| File | What it does |
|---|---|
| `plan.py` | layout -> `home/<name>.json`: rooms, walls, walking grid, uses, collision boxes |
| `meshes.py` | layout -> triangles, with `shell.py` (walls, doors, windows), `furnish_*.py` (furniture), `shapes.py` (rounded boxes, turned and bent shapes) and `drape.py` (cloth that falls over things) |
| `bake.py` | light: the sky and the sun through every window, and every lamp on its own, with three bounces |
| `mend.py`, `taken.py`, `even.py` | light for points that lie hidden inside of something, for the places of things that can be taken away, and for narrow edges |
| `pack.py` | triangles and light -> `home/<name>.bin` |
| `surface.py` | a photograph of a surface -> a picture for `home/surface` |

`python tools/bake.py build/mine/meshes.npz --look picture.png x y z tx ty tz` draws one picture by ray tracing, from the first place towards the second, to check a room without the page.

## A new piece of furniture

Write a function that takes the thing (`t["size"]`: width, height, depth) and returns `{"": shape}`; parts that move come beside it under the name they have in the layout, drawn closed: `{"": body, "door": door}`. The front looks to +z, the foot is at y = 0. Add it to `LOOKS` in `meshes.py`. The functions in `shapes.py` do most of the work; `furnish_kitchen.fridge` is a good one to read first.

## Something to hold

A thing with `holds` in one of its uses needs a grip, or it hangs in the hand anyhow: a line in `layouts/grips.py`, the same for every home. [format.md](format.md) explains the words. `python/tests/test_held.py` puts each thing into recorded hands and says how many millimetres every finger is away from it, or inside of it.

## Limits of the page

One home can have 12 lamps (4 matter in one room), 8 windows, 4 taps, one shower and one bath, 65,536 points in one part, and has to fit between -`SPREAD` and `SPREAD` metres.
