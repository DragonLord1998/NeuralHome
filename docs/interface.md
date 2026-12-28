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

At most eight files are asked for at once. When a server is busy (429, 5xx) or does not answer, a file is asked for three more times within six seconds. A home needs its `.json` and `.bin`; without one of them `createHome` fails. For a picture that cannot be had a plain surface of the same tone is shown, and the console says so.

## A picture

`frame = { dt, view, casters, light }`

- `dt`: seconds since the last picture. 0 draws the same moment again.
- `view`: 16 numbers, column by column, from the room to the screen, depth 0 to 1. `perspective` in `src/math.js` makes one. Everything else about the camera is worked out from it.
- `casters`: functions that draw others into a shadow picture: `(pass, { matrix, format, size, hair }) => {}`; `matrix` leads from the room into the shadow, `format` is `depth32float`, one sample, no colour. They are called up to three times in a picture, with different matrices: from the light for the shadow, and from below for the dark right beside a foot, a hand or a back on the floor, a seat or a bed; it is gone 14 cm above the ground. With the hands on a table and the legs under it they are called from below once more, for what is above the table only. Those from below have `hair: false`: hair may be left out, which saves time. While somebody keeps still they are made only four times a second. May be left out.
- `light.to`: the way towards the light the shadow is thrown by. If left out, the home takes the direction most light comes from at that place.

Glass and water have to be drawn after everything solid. With somebody in the room draw in this order; `draw` does both parts at once:

```js
home.drawSolid(pass);
character.draw(pass, frame);
home.drawClear(pass);
```

`drawSolid` draws twice: first only how far away everything is, then the colour of what is seen. Whatever is drawn into the pass before it hides parts of the room and saves their time, too.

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

- `home.lightOn([x, y, z], dt)` is the light on whoever is there, `{ to, colour, around }`: a surface that looks along `n` gets `around + colour * max(0, dot(n, to))`. It knows lamps, daylight and drawn curtains. Say it once in every picture: it changes softly within half a second when a lamp goes on or they walk on.
- `home.person({ hips: [x, y, z], chest, neck, head, thigh_l, ... })` tells where somebody is, by the roles of the Neural series; `null` when nobody is there. Call it in every picture, before `home.prepare`. Cushions and mattresses give way, drops of the shower and the stream of a tap end at them, the bath rises, and it gets a little darker where they touch things. Roles that are missing are left out.
- Whoever lies down needs nothing more than `home.phase('bed', 'lie', 'in')`, `'loop'` and `'out'` at the right moments, or `home.use('bed', 'lie')`: the blanket opens while they lie down, covers them up to the chest and opens again before they get up, and a loose cushion comes under the head. A cushion that is carried stays in the hand, and gives way to the arms round it; for that `home.person` needs `forearm`, `hand`, `index_1`, `index_3`, `little_1` and `little_3` of both sides, and takes what there is.
- `home.surfaces`: what hair or anything loose can come to lie on, rows of `x, y, z, width, height, depth, turn`. The boxes of the plan are for bodies, which sink in a little; these are as high as the cloth one sees, and a cushion under somebody's head is among them. The event `'surfaces'` says that they have changed.
- `home.softness`: one number for each row of `home.surfaces`, in the same order, from 0, hard, to 1, as soft as a mattress. `home.dent([x, y, z])` is how many metres something wholly soft gives way at that point under whoever is there, so the top of a row lies at `y - home.dent([x, y, z]) * softness`. Both change with `home.surfaces`: read them together.
- `home.walls`: the walls, in rows of the same form as `home.surfaces`. Under a window a wall ends at the sill, and doors are not among them.
- `home.inHands`: what is held at the moment, a list of `{ name, matrix, box, soft }`. `matrix` is the one `home.carry` got, `box` is `x, y, z, width, height, depth`: the middle and the size of a box round the whole thing, in its own frame. `soft` is 1 for a cushion or for cloth, which gives way itself where it is pressed, and 0 for everything hard.
- `home.carry('mug', matrix)` shows something that is held: `home.carriable` lists small things that lie nowhere, and every thing of the plan can be carried too. `matrix`: 12 numbers, three rows, from the frame of the thing to the room. `home.carry(name, matrix, true)` shows it as it looks while it is used, if it has such a form: a book is open, a towel lies over somebody's hair. `home.carry(name, null)` puts it back. What lies ready at its place, such as the knife on the chopping board, is gone meanwhile. It has the light of the place where it is held.
- `home.grab(from, direction)` takes hold of a blanket: `{ move(from, direction), drop() }`, or `null`.
- What is right in front of the eye, closer than 4 cm, is not drawn, so that it does not fill the picture. For a bath, a table or a shelf the `boxes` of the plan count, not the room between them.
- `home.outside = [x, y, z]`: the camera looks at the home from outside, as at a model, and this is its middle. Walls and lamps in the way are left out. `null` ends it.

## Water

`home.water()` says what of it anybody can feel at this moment, in plain numbers that can be sent to a worker. Metres, y up, in the room, as everywhere here; litres a minute; degrees Celsius. When nothing runs, the lists are empty.

```js
{
  streams: [{ thing: 'bathtub', part: 'shower', from: [x, y, z], to: [x, y, z], radius: [0.108, 0.135], flow: 9, speed: 2.6, warmth: 38, meets: null }],
  still: [{ thing: 'bathtub', height: 0.43, floor: 0.126, outline: [[x, z], ...], warmth: 38 }],
  rubs: [{ thing: 'towel', at: [x, y, z], reach: 0.16, dry: 1 }],
}
```

- `streams`: what falls, as a straight line. `radius` is that of the whole stream where it comes out and where it ends; a shower gets wider. `speed`, in metres a second, is that at `from`. `to` is where it would end if nobody were there, so that whoever has a skin or a cloth can see for themselves where it stops. A place is hit when it is no further than `radius` from the line and nothing lies above it; it gets `flow / (pi * radius ** 2)`.
- `meets`: `{ role, at }`, where the home itself ends the stream and lets it splash, worked out roughly from the joints of `home.person`, or `null`.
- `still`: `outline` holds the corners at the height it has now, once round. A place is under water when it lies inside of that and between `floor` and `height`. The height rises when somebody gets in.
- `rubs`: a towel while somebody uses it (carried with `open`). It dries what is within `reach` of `at`. `dry` goes from 1 down to 0 as it takes up water, and slowly back on its rail.

`home.warm(thing, part, degrees)` sets how warm a tap or the shower runs. At first they are as warm as the plan says; that is a choice, nothing measured. The bath takes the warmth of what runs into it, and does not cool. It fills many times faster than its tap could, so that nobody has to wait.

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
| `eye.asideTo`, `eye.upTo` | the part of the picture that something of the page covers, at the side and from below: 0.27 for a sheet over the lower quarter. The eye turns until whoever is there stands in the middle of the rest, and where there is room behind it, it goes back until they fit into it from head to foot |
| `eye.view(aspect)` | `{ matrix, eye, ahead, right, above, high }`: the matrix for `home.prepare`, where it is, and its axes. `Eye.ray(view, x, y)` is the way into the picture at a point, x and y from -1 to 1, for `home.pick` |
| `eye.enter(home)` | into another home |

The face is always in the picture, with some room above it. Where a wall leaves no room to go further back, the eye looks a little past the middle of the figure: first the face counts, then the hips, the knees, and the feet last. At somebody in the bath it looks more steeply, over the edge. At a table it looks at the hands too, over the table, and not at the legs under it. It looks past cupboards that would hide a side of somebody. It does not go into the empty room inside a bath or under a table, and it avoids places where something large stands or hangs right in front of it.

While somebody lies on the floor the eye is 1.2 to 1.6 m high. When they fall it keeps its height and rises from there, also when they roll against a wall. Only where there is no room above them on the side a visitor has just turned it to, for example in a curtain, it is lower for up to a second.
