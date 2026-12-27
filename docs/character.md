# Somebody who lives here

`neuralhome.Resident` knows what one does in a home: walk to a thing through doors that open in time, use it, get up again before anything else is done, and find something to do when left alone. It moves no bones. A character does that; which one does not matter, as long as it offers the few things below.

```python
from neuralhome import Flat, Resident

flat = Flat("home/flat.json")
resident = Resident(flat, character, load, tell)
character.place(*flat.start)

resident.use("sofa", "sit")  # thing and what as in the plan
while True:
    resident.step(1 / 30)  # what they want
    character.step(1 / 30)  # what the body does
```

| | |
|---|---|
| `use(thing, what)` | goes there and does it. `ValueError` if there is no such use, or no movement for it |
| `walk((x, z))` | to the free place closest to that |
| `stop()` | comes to an end with what they do |
| `live(on)` | left alone for 6 seconds, they do what there is to do, by day or in the `evening` (`resident.evening = True`): rest, cook, wash hands afterwards, sleep. Nobody takes a shower without being asked |
| `begin()` | back to the start, when something is stuck |
| `touched()` | say it when a visitor pushes or touches them: they wait again, and wake up. `resident.held = True` while a hand holds them |
| `surround()` | gives the character the boxes around it. Say it before a push; on the way and after a fall it happens by itself |
| `visitor = (x, y, z)` | where the eyes of a visitor are, `None` when nobody is there: closer than 4.5 m they look there now and then, seldom while they do something, never in their sleep |
| `freest(ways)` | of several directions `(x, y, z)` for a push the one with the most free floor, up to the 1.8 m that somebody needs who falls; of several alike the first |
| `parts[thing, part] = to` | a door, a tap or a lamp was moved by somebody else |
| `lift` | metres: the floor under the feet is so much higher than that of the room, in the bath. Whoever draws the character adds it, and takes it away from places that are given to the character |
| `asleep`, `errand` | how things are. `errand.use`, `errand.phase`, `errand.holds`: which use, how far, and the name of what is in the hand |

After a push nobody has to do anything: tap and shower are turned off, whoever stands in the bath climbs out, and whoever stands in a table steps out of it.

## What is in the hand

`Held` puts things into the hand and closes the fingers round them, for any character whose fingers are bones. The plan says how each thing is held (`grips` in [format.md](format.md)).

```python
from neuralhome import Held

held = Held(flat, character)
turns, places, shown = held.step(1 / 30, *resident.holding, turns, places)
```

Say it last, after everything else that moves the hands: `turns` and `places` come back with closed fingers, and for a broom, a box or an open book with both hands at it. `shown` is `None` or what `home.carry` needs in the page: `name`, `matrix`, `open`. A thing glides from its place into the hand and back in a third of a second. `character` has `roles` (names of the bones: `head`, `hips`, `upper_arm_r`, `forearm_r`, `hand_r`, `index_1_r` and so on), `parent`, `joints` (places in the common pose: upright, arms level to the sides, palms down) and `height`.

## Water without a page

`Water(flat)` says the same as `home.water()` in the page, see [interface.md](interface.md): `water.step(dt, resident.parts, places)`, then `water.now()`.

## What it tells

`tell` is called with names and values, ready to be sent to a page as they are:

| `t=` | |
|---|---|
| `"doing"` | `phase`, `thing`, `what`, `label`: `"go"` on the way, then `"once"`, or `"in"`, `"loop"` and `"out"`; `None` when it is over |
| `"act"` | `thing`, `what`, `phase`: for `home.phase(thing, what, phase)` in the page, which moves the tap, the blanket or the lid |
| `"part"` | `thing`, `part`, `to`, `seconds`: for `home.set`, a door on the way |
| `"after"` | `thing`: they have finished with it |
| `"asleep"` | `on` |
| `"note"` | `text`: why something did not work, for people |

## Movements

`load(wish)` finds a movement. A wish is a dict: `clip` is the name the plan gives it, `seat` and `touch` are places as seen by somebody who stands there (metres to the left, up, ahead); if a chair goes to the table with them, `touch` is as they see it from there. Heights count from the floor under their feet, also in the bath. `head` is `"left"` or `"right"` for whoever lies down across the way they stood, `reverse` asks for the way back. `needs(use)` lists all wishes of a use, so that movements can be made to measure beforehand. `load` answers with

- a movement: `seconds`, `fps`, `parts` with `loop: (first, last)` in frames for everything that goes on until somebody stops it, and `about` with `seat` or `touch: [{"at": ...}]`, the places it was made for. If they are a little different, the character stands a little elsewhere;
- `LATER`: it is on its way, ask again in the next moment;
- `None`: there is none.

## What a character has to offer

[NeuralCharacterEngine](https://github.com/DragonLord1998/NeuralCharacterEngine)'s `Engine` offers all of it. `python/tests/somebody.py` is the smallest one, a hundred lines without a body.

| | |
|---|---|
| `place(x, z, angle)` | stands there at once |
| `place_and_heading` | x, z, angle |
| `walk(points, facing)` | along these places, and then turns to that angle, or `None`. `walker.on` while it does |
| `play(movement, fade=seconds)` | begins it where the character stands. A movement with a `loop` stays in it until `play(None)`, which lets it go on to its end |
| `now` | what is playing, a new object every time, or `None`: `t` in seconds can be written, `leaving` says that `play(None)` was called |
| `spot` | x, z, angle: where the movement that is playing has its beginning. Can be written, so a chair takes them along to the table. In units of `rig.size` metres; metres if there is no `rig` |
| `then` | what it would play next; `None` is written into it when something was broken off |
| `look((x, y, z))` | looks at this place, or nowhere in particular with `None`. Only needed when `visitor` is set |
| `boxes(rows)` | what stands around: x, y, z of the middle, width, height, depth, angle |
| `state` | `"standing"` and `"led"` (by the hand) are asked for, everything else has any name |
| `busy`, `settling` | it is off balance, falls or gets up; it is still putting its feet side by side |
| `events` | of the last step, `[(name, details)]`: `"arrived"` with `{"short": metres}` that are missing, `"interrupted"`, `"done"` when a movement is over |
