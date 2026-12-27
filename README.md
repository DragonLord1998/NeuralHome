# NeuralHome

A furnished flat where everything can be used: doors, lamps, taps, drawers, beds and more.

It runs in the browser with WebGPU, needs no build step and no packages, and works without any character. For the characters of the Neural series it also holds what they need to live in it: what can be used and how, where one stands and sits, boxes for collisions, and a way finder.

```
git clone https://github.com/DragonLord1998/NeuralHome
cd NeuralHome
python serve.py
```

Open `http://localhost:8000` in a browser with WebGPU. Drag to look round, tap the floor to walk, tap a thing to use it; `W A S D` and the arrow keys walk too, the wheel or two fingers zoom. A blanket can be pulled. "Things" lists everything in the room that can be switched or opened, also for the keyboard. `?home=cabin` shows a second, small home.

## What works

- [x] A two-bedroom flat with living room, kitchen, bathroom, entrance and balcony: 93 things, 159 uses
- [x] Lamps, doors, windows, curtains, drawers, cupboards, oven, fridge, television and taps that work, and water that flows and fills the bath
- [x] Beds, sofas, blankets and cushions that give way
- [x] Every thing says how it is used: where one stands and sits, which movement belongs to it, what moves meanwhile
- [x] A simple file format and the tools for your own rooms, with a small second home as an example
- [ ] A character that uses all of it. That happens in [NeuralStudio](https://github.com/DragonLord1998/NeuralStudio)

## Use it in your own page

`src/home.js` draws into a render pass that you open, so that others can be in the same picture:

```js
import { createHome } from './src/home.js';

const home = await createHome(device, { format, depth: 'depth24plus', samples: 4 });
home.prepare(encoder, { dt, view }); // before the render pass
home.draw(pass); // in it

const hit = home.pick(eye, direction); // { thing: 'fridge', part: 'door', ... }
if (hit?.part) home.use(hit.thing, hit.part);
home.on('part', ({ thing, part, to }) => console.log(thing, part, to));
```

All of it: [docs/interface.md](docs/interface.md). `demo/demo.js` uses nothing else.

## Use it from Python

Only numpy is needed: `pip install ./python`

```python
from neuralhome import Flat

flat = Flat("home/flat.json")
cook = flat.use("worktop_e", "cook")  # stand, clip, touch, what moves meanwhile
way = flat.way(flat.start[:2], cook["stand"][:2])  # places to walk along: rows of x, z
boxes = flat.boxes(near=cook["stand"][:2])  # x, y, z, width, height, depth, angle, rounding
```

`flat.uses` lists everything that can be done, `Track` follows a way with rounded corners, `Mesh` reads the triangles.

## Make your own room

`python tools/make.py cabin` builds the small home from its layout, a Python file of 130 lines. [docs/make-your-own.md](docs/make-your-own.md) shows how to go on from there, [docs/format.md](docs/format.md) explains the files. The light is worked out beforehand, by day and for every lamp on its own; that takes a graphics card by NVIDIA for a whole flat, and an ordinary processor for one room.

## Tests

```
python -m unittest discover python/tests     # ways, boxes, uses, mesh
node --test tests/ways.test.mjs              # the page and Python find the same ways
npm install playwright && npx playwright install chromium
node tests/page.js                           # uses the flat in a browser
```

MEASURED

## Still open

OPEN

## The Neural series

Seven repos that fit together. Each one is meant to work alone, and all of them will share one character format and one motion format.

| Repo | What it does |
| --- | --- |
| [NeuralCharacterEngine](https://github.com/DragonLord1998/NeuralCharacterEngine) | Loads a character and moves it: balance, pushes, falls, getting up, blending, gaze, touch |
| [NeuralBody](https://github.com/DragonLord1998/NeuralBody) | Soft tissue, muscles, tendons, ribs and lungs, and how much blood and sweat reach the skin |
| [NeuralShaders](https://github.com/DragonLord1998/NeuralShaders) | How a character looks: skin, eyes, lips, nails, hair, sweat and wetness |
| [NeuralMotion](https://github.com/DragonLord1998/NeuralMotion) | Turns text into animations that are cleaned, looped and ready to blend |
| [NeuralCloth](https://github.com/DragonLord1998/NeuralCloth) | Cuts, sews and simulates clothes: fabrics, zips, buttons, belts, straps, elastic |
| **NeuralHome** (you are here) | A furnished flat where a character can use everything |
| [NeuralStudio](https://github.com/DragonLord1998/NeuralStudio) | Puts all parts together in one app |

## Characters

This repo holds no character and no movements. The uses name a movement for each thing (`clip`), which NeuralMotion or anyone else can fill.

## Licence

The code, the plans and the meshes are under the [Apache License 2.0](LICENSE).

The surfaces are photographs from [Poly Haven](https://polyhaven.com), which are free of any conditions ([CC0](https://polyhaven.com/license)). The rugs, paintings, book covers, kitchen tiles, the cushion fabric, the pictures on the television and the view from the windows were made with an image generator for this project. [home/CREDITS.md](home/CREDITS.md) lists every file.

The page uses no library. The tools and tests use these, none of which is part of this repo: [NumPy](https://numpy.org) (BSD), [SciPy](https://scipy.org) (BSD), [Numba](https://numba.pydata.org) (BSD), [Warp](https://github.com/NVIDIA/warp) by NVIDIA (Apache 2.0), [Pillow](https://python-pillow.org) (MIT-CMU), [Playwright](https://playwright.dev) (Apache 2.0).
