# NeuralHome

A furnished flat where everything can be used: doors, lamps, taps, drawers, beds and more.

**[Open the demo](https://dragonlord1998.github.io/NeuralHome/)**. Walk through the flat, tap things to use them, change to the evening, or look at everything from above. [`?home=cabin`](https://dragonlord1998.github.io/NeuralHome/?home=cabin) shows the small cabin. It runs in the browser and needs WebGPU: a current Chrome, Edge, Safari or Firefox; on an iPad or iPhone, system version 26 or later. Nothing is installed.

[![The flat from above as evening comes and the lamps go on, the living room with its fan, and the kitchen with a tap, a drawer and a cupboard in use](docs/demo.gif)](https://dragonlord1998.github.io/NeuralHome/)

It runs in the browser with WebGPU, needs no build step and no packages, and works without any character. For the characters of the Neural series it also holds what they need to live in it: what can be used and how, where one stands and sits, boxes for collisions, and a way finder.

```
git clone https://github.com/DragonLord1998/NeuralHome
cd NeuralHome
python serve.py
```

Open `http://localhost:8000` in a browser with WebGPU. Drag to look round, tap the floor to walk, tap a thing to use it; `W A S D` and the arrow keys walk too, the wheel or two fingers zoom. A blanket can be pulled. "Things" lists everything in the room that can be switched or opened, also for the keyboard. `?home=cabin` shows a second, small home.

**Where it stands (29 December 2026):** works, online: a furnished flat, a small cabin, and an empty bright room to look at somebody. What is done, in progress and next: [Roadmap.md](Roadmap.md).

## Completed

- [x] A two-bedroom flat with living room, kitchen, bathroom, entrance and balcony: 96 things, 160 uses
- [x] Lamps, doors, windows, curtains, drawers, cupboards, oven, fridge, television and taps that work, and water that flows and fills the bath
- [x] Beds, sofas, blankets and cushions that give way; a blanket opens for whoever lies down and covers them, and a cushion comes under the head
- [x] An eye that goes round somebody, stays in the rooms, sees what they do, and looks down at whoever lies on the floor; it steps back when a panel covers half of a phone
- [x] Boxes to bump into for whatever is heavy or stands on the floor, the trunks of the small trees too; leaves, curtains and cushions give way
- [x] Every thing says how it is used: where one stands and sits, which movement belongs to it, what moves meanwhile
- [x] A simple file format and the tools for your own rooms, with a small second home as an example
- [x] Somebody who lives there: walks to a thing through doors that open in time, uses it, gets up again, and finds something to do when left alone (Python, for any character)
- [x] Cup, book, phone, towel, broom and 18 other things lie in the hand that holds them, and the fingers close round them (Python, for any character with fingers)
- [x] Water as others can use it: where it runs, how warm, how high it stands; a stream ends at a hand, the bath rises when somebody gets in

## Planned

In progress:

- [ ] Soft tissue that answers to carried things, walls and soft seats; the numbers for it are there, NeuralBody does the rest

Next:

- [ ] Whoever falls over the television cabinet lies on the plant or pushes it away, not right through it
- [ ] Small things on a table move when somebody falls onto them
- [ ] Light that follows an open door or drawer
- [ ] A window and a curtain that keep out of each other's way

The full list, brought up to date with every change: [Roadmap.md](Roadmap.md).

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

## From a web page, while it runs

Everything here is also at `https://dragonlord1998.github.io/NeuralHome/`, as it lies in this folder, a minute after every change. A page can load it from there without a copy or a build: `import { createHome } from 'https://dragonlord1998.github.io/NeuralHome/src/home.js'`, with `base: 'https://dragonlord1998.github.io/NeuralHome/home/'`. `browser.json` says what there is to load. [NeuralStudio](https://github.com/DragonLord1998/NeuralStudio) takes its parts that way.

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

Somebody who lives in it needs a character that can walk and play movements:

```python
from neuralhome import Resident

resident = Resident(flat, character, load, tell)  # load finds movements, tell hears what happens
resident.use("sofa", "sit")  # walks there, sits down, and gets up before anything else is done
resident.live(True)  # left alone, does what there is to do
resident.step(1 / 30)  # in every moment, before the character's own step
```

`Held` puts what they use into their hands, `Water` says where water runs for those who have no page. [docs/character.md](docs/character.md) shows both, and lists the few things the character has to offer. The `Engine` of [NeuralCharacterEngine](https://github.com/DragonLord1998/NeuralCharacterEngine) does; none of it is imported here.

## Make your own room

`home/studio.json` is a bright room without furniture in the way, for a page that wants to show somebody or their clothes (`layouts/studio.py`, 60 lines).

`python tools/make.py cabin --rays 64` builds the small home from its layout, a Python file of 150 lines. [docs/make-your-own.md](docs/make-your-own.md) shows how to go on from there, [docs/format.md](docs/format.md) explains the files. The light is worked out beforehand, by day and for every lamp on its own; an ordinary processor is enough for one room, for a whole flat a graphics card by NVIDIA helps a lot.

## Tests

```
python -m unittest discover python/tests     # ways, boxes, uses, mesh, somebody who uses everything, and things in recorded hands
node --test tests/ways.test.mjs              # the page and Python find the same ways
node --test tests/lying.test.mjs             # blanket and cushion of somebody who lies down
node --test tests/eye.test.mjs               # what a visitor sees, also of twenty recorded falls
node --test tests/water.test.mjs             # streams, bath and towel; Python says the same
node --test tests/light.test.mjs             # the light on somebody who is there
node --test tests/seen.test.mjs              # rooms behind walls are not drawn, and nothing that can be seen is left out
node --test tests/walls.test.mjs             # the front of the house is closed, and no two walls or kitchen boards lie in one plane
node --test tests/drawing.test.mjs           # nothing is lost by the ways that save time while drawing
node --test tests/held.test.mjs              # what somebody holds is there once: at its place or in the hand
node --test tests/touch.test.mjs             # what a body can touch: walls, soft seats and what is in the hands
node --test tests/hug.test.mjs               # a cushion gives way to the arms round it
node --test tests/load.test.mjs              # a server that is busy, silent or has not got a file
npm install playwright && npx playwright install chromium
node tests/page.js                           # uses the flat in a browser
```

The tests in JavaScript call Python too. `PYTHON` says which one, if it is not `python3`; it needs NumPy, SciPy and Numba.

Measured on a small laptop (Intel Core i3-8130U with its own UHD 620 graphics, Chromium 1260 of Playwright, Linux):

| | |
|---|---|
| To load | 5.6 MB for the flat and 5.9 MB of pictures |
| Until the page can be used, files on the same computer | 3 to 4 s |
| A picture of the living room, 960 x 600, smoothed four times | 9 ms |
| Page test | 68 checks, 49 s |
| Python tests | 45 tests, 48 s; every way between all places where something is used |

## Still open

- Tried in Chromium on Linux only, with a mouse and with simulated touch. Safari, Firefox and real phones have not been tried.
- The light is worked out beforehand. A door or a drawer that moves keeps the light of its old place (what somebody holds does not), and an open fridge or oven does not light the room.
- The cabin was lit with few rays (64 for each point), and its walls look a little blotchy.
- Mirrors show the window, the lamps and the brightness of the room, but neither furniture nor people.
- Only what stands within about 1.5 m of one person throws a moving shadow.
- The view outside is one picture and its mirror image, side by side; from the balcony one can see where they meet.
- An open window and a drawn curtain go through each other.
- There is no sound.
- The way finder knows the doors as open. The demo and `Resident` open them on the way; whoever uses `way` alone has to do the same.

## The Neural series

Seven repos that fit together. Each one is meant to work alone, and all of them will share one character format and one motion format.

| Repo | What it does | Demo |
| --- | --- | --- |
| [NeuralCharacterEngine](https://github.com/DragonLord1998/NeuralCharacterEngine) | Loads a character and moves it: balance, pushes, falls, getting up, blending, gaze, touch | [open](https://dragonlord1998.github.io/NeuralCharacterEngine/) |
| [NeuralBody](https://github.com/DragonLord1998/NeuralBody) | Soft tissue, muscles, tendons, ribs and lungs, and how much blood and sweat reach the skin | [open](https://dragonlord1998.github.io/NeuralBody/) |
| [NeuralShaders](https://github.com/DragonLord1998/NeuralShaders) | How a character looks: skin, eyes, lips, nails, hair, sweat and wetness | [open](https://dragonlord1998.github.io/NeuralShaders/) |
| [NeuralMotion](https://github.com/DragonLord1998/NeuralMotion) | Turns text into animations that are cleaned, looped and ready to blend | [open](https://dragonlord1998.github.io/NeuralMotion/) |
| [NeuralCloth](https://github.com/DragonLord1998/NeuralCloth) | Cuts, sews and simulates clothes: fabrics, zips, buttons, belts, straps, elastic | [open](https://dragonlord1998.github.io/NeuralCloth/) |
| **NeuralHome** (you are here) | A furnished flat where a character can use everything | [open](https://dragonlord1998.github.io/NeuralHome/) |
| [NeuralStudio](https://github.com/DragonLord1998/NeuralStudio) | Puts all parts together in one app | [open](https://dragonlord1998.github.io/NeuralStudio/) |

## Characters

This repo holds no character and no movements. The uses name a movement for each thing (`clip`), which NeuralMotion or anyone else can fill.

## Licence

The code, the plans and the meshes are under the [Apache License 2.0](LICENSE).

The surfaces are photographs from [Poly Haven](https://polyhaven.com), which are free of any conditions ([CC0](https://polyhaven.com/license)). The rugs, paintings, book covers, kitchen tiles, the cushion fabric, the pictures on the television and the view from the windows were made with an image generator for this project. [home/CREDITS.md](home/CREDITS.md) lists every file.

The page uses no library. The tools and tests use these, none of which is part of this repo: [NumPy](https://numpy.org) (BSD), [SciPy](https://scipy.org) (BSD), [Numba](https://numba.pydata.org) (BSD), [Warp](https://github.com/NVIDIA/warp) by NVIDIA (Apache 2.0), [Pillow](https://python-pillow.org) (MIT-CMU), [Playwright](https://playwright.dev) (Apache 2.0).
