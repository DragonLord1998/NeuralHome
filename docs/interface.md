# The home on a page

`src/home.js` is a plain ES module without dependencies. It draws into a render pass that you open, so that a character, clothes or anything else can be in the same picture.

```js
import { createHome } from './src/home.js';

const home = await createHome(device, { format, depth: 'depth24plus', samples: 4 });

// once a picture
const encoder = device.createCommandEncoder();
home.prepare(encoder, frame); // time goes on by frame.dt; shadows are drawn
const pass = encoder.beginRenderPass(/* your colour and depth textures; clear depth to 1 */);
home.draw(pass, frame);
pass.end();
```

## createHome(device, options)

| Option | Meaning | If left out |
|---|---|---|
| `format` | of the colour texture. For formats that end in `-srgb` light is written as it is, for all others ready for the screen | the browser's preferred format |
| `depth` | format of the depth texture; compared with less-equal, near is 0 | `depth24plus` |
| `samples` | 4 or 1 | 4 |
| `base` | address of the folder with the data | `home/` beside `src/` |
| `plan` | which home: `<plan>.json` | `flat` |
| `progress` | `(done, all) => {}` while it loads | |

## A picture

`frame = { dt, view, casters, light }`

- `dt`: seconds since the last picture. 0 draws the same moment again.
- `view`: 16 numbers, column by column, from the room to the screen, depth 0 to 1. `perspective` in `src/math.js` makes one. Everything else about the camera is worked out from it.
- `casters`: functions that draw others into a shadow picture: `(pass, { matrix, format, size }) => {}`; `matrix` leads from the room into the shadow, `format` is `depth32float`, one sample, no colour. May be left out.
- `light.to`: the way towards the light the shadow is thrown by. If left out, the home takes the direction most light comes from at that place.

Glass and water have to be drawn after everything solid. With somebody in the room draw in this order; `draw` does both parts at once:

```js
home.drawSolid(pass);
character.draw(pass, frame);
home.drawClear(pass);
```

`home.destroy()` gives all memory of the graphics card back.

## Using things

| | |
|---|---|
| `home.pick(from, direction)` | what a ray meets: `{ thing, name, kind, room, part, at, far }` or `null`. `thing` is `'room'` for walls and floors; `part` is the part a finger there means, or `null` |
| `home.use(thing, part)` | a door, lamp, tap or drawer goes the other way round. Things that belong together follow: both wings of a window, both curtains, the lamps of a switch |
| `home.use(thing, part, to)` | goes to 0 (shut, off) or 1 (open, on) or anything between |
| `home.use(thing, action)` | what a person does there, by the name in the plan (`'cook'`, `'sit'`): plays what moves meanwhile and returns the use with `stop()`. `home.perform` is the same for actions that share their name with a part |
| `home.phase(thing, action, phase)` | for those who drive the movement themselves: what moves in `'once'`, or in `'in'`, `'loop'` and `'out'` |
| `home.set(thing, part, to, { now, seconds })` | one part alone, at once or in so many seconds |
| `home.at(thing, part)` | where it is at this moment, 0 to 1 |
| `home.state` | how everything stands: `{ 'fridge.door': 0, ..., day: 1, bath: 0.18 }`; `home.restore(state)` brings it back |
| `home.evening(on, lamps)` | evening or day; the lamps go with it unless `lamps` is false |
| `home.on(event, f)` | `'part'` `{ thing, part, to }`, `'still'` `{ thing, part, at }`, `'use'` `{ thing, do, phase }`, `'day'` `{ to }`, `'surfaces'` `{}`. Returns a function that ends it |
| `home.plan`, `home.things`, `home.rooms` | the plan, see [format.md](format.md) |
| `home.ways.way([x, z], [x, z])` | places to walk along, or `null`; also `near`, `seen`, `slide` |
| `home.roomOf([x, y, z])` | the room of a place |

## Somebody in the home

- `home.lightAt([x, y, z])` gives `{ to, colour, around }`: a surface that looks along `n` gets `around + colour * max(0, dot(n, to))`. It knows lamps, daylight and drawn curtains.
- `home.person({ hips: [x, y, z], chest, neck, head, thigh_l, ... })` tells where somebody is, by the roles of the Neural series; `null` when nobody is there. Call it in every picture, before `home.prepare`. Cushions and mattresses give way, drops run off, and it gets a little darker where they touch things. Roles that are missing are left out.
- Whoever lies down needs nothing more than `home.phase('bed', 'lie', 'in')`, `'loop'` and `'out'` at the right moments, or `home.use('bed', 'lie')`: the blanket opens while they lie down, covers them up to the chest and opens again before they get up, and a loose cushion comes under the head. A cushion that is carried stays in the hand.
- `home.surfaces`: what hair or anything loose can come to lie on, rows of `x, y, z, width, height, depth, turn`. The boxes of the plan are for bodies, which sink in a little; these are as high as the cloth one sees, and a cushion under somebody's head is among them. The event `'surfaces'` says that they have changed.
- `home.carry('mug', matrix)` shows something that is held: `home.carriable` lists small things that lie nowhere, and every thing of the plan can be carried too. `matrix`: 12 numbers, three rows, from the frame of the thing to the room. `home.carry(name, null)` puts it back.
- `home.grab(from, direction)` takes hold of a blanket: `{ move(from, direction), drop() }`, or `null`.
- `home.outside = [x, y, z]`: the camera looks at the home from outside, as at a model, and this is its middle. Walls and lamps in the way are left out. `null` ends it.

## The eye of a visitor

`src/eye.js` goes round whoever is there, stays inside the rooms, and finds by itself a place from which it sees them well: when they begin something, when furniture or a door hides them, and from above when they fall. A visitor can turn it at any time. The home does not need it, any other `view` will do.

```js
import { Eye } from './src/eye.js';

const eye = new Eye(home, width / height);

// once a picture
home.person(places); // the roles hips, head, chest, thigh_l, thigh_r, shin_l, shin_r, foot_l and foot_r, as far as there are
eye.step(dt, low); // low: they fall, lie on the floor or get up
const { matrix, eye: from } = eye.view(width / height);
home.prepare(encoder, { dt, view: matrix });
```

| | |
|---|---|
| `eye.watch(thing, action, phase)` | what they do now, with the words of `home.phase`. In `'in'` and `'once'` it goes to a place from which it will see that. Any other phase: they are on the way, or do nothing |
| `eye.turn(dx, dy)` | the visitor turns it, in radians. It stays like that until they are hidden or begin something new |
| `eye.closer(k)` | k times as close. From further than 6.5 m the home is seen from outside, like a model; `home.outside` is set for that |
| `eye.leave(on)` | outside or in again; `eye.left = (on) => {}` hears of it |
| `eye.asideTo`, `eye.upTo` | the part of the picture that something of the page covers, at the side and from below: 0.27 for a sheet over the lower quarter. Whoever is there stands in the middle of the rest |
| `eye.view(aspect)` | `{ matrix, eye, ahead, right, above, high }`: the matrix for `home.prepare`, where it is, and its axes. `Eye.ray(view, x, y)` is the way into the picture at a point, x and y from -1 to 1, for `home.pick` |
| `eye.enter(home)` | into another home |

While somebody lies on the floor the eye is 1.2 to 1.6 m high. When they fall it keeps its height and rises from there, also when they roll against a wall. Only where there is no room above them on the side a visitor has just turned it to, for example in a curtain, it is lower for up to a second.
