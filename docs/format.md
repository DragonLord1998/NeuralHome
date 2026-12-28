# The files of a home

A home is two files and a folder of pictures: `home/<name>.json`, the plan; `home/<name>.bin`, the mesh with its light; `home/surface/*.webp`, the surfaces.

Metres everywhere, y up, right-handed. An angle of 0 looks along +z and grows towards +x. The floor is at y = 0.

## The plan: `<name>.json`

| Key | Content |
|---|---|
| `format` | `"neural-home 1"` |
| `mesh` | file with the mesh |
| `ceiling` | height of the rooms |
| `start` | `[x, z, angle]`: where a visitor begins |
| `first` | parts that are not at 0 when it is loaded: `{ "door_bath.leaf": 1 }` |
| `rooms` | `id`, `name`, `box` `[x0, z0, x1, z1]`, `lights` (lamps for the evening), `window` (number of the window most daylight comes from), `outdoor` |
| `windows` | openings daylight comes through: `id`, `at` (middle), `half` (half its width as a way along the wall), `high` (half its height) |
| `walls` | `[x0, z0, x1, z1, height, thickness]`, the pieces between the openings |
| `openings` | `id`, `kind` (`door`, `slider`, `window`, `wide` for no door at all), `at` `[x, z]`, `along` (`x` or `z`), `wide`, `sill`, `top`, `thick` |
| `water` | `taps`: `thing`, `part`, `at` (where it comes out), `low` (where it lands), `warmth` (degrees Celsius at first); `shower`: `thing`, `part`, `at`, `wide`, `warmth`; `bath`: `thing`, `tap` (number of the tap that fills it), `at`, `half` (half its size at the bottom and at the rim), `high` (their heights), `empty`, `full`; `towel`: `thing`, and in its open form `at` and `reach`, the place and size of what rubs |
| `grips` | how things are held, see below |
| `walk` | the walking grid |
| `things` | everything that stands there |

**The walking grid**: `cell` (size of a cell), `x0`, `z0` (corner), `nx`, `nz`, `radius`, and `free`: bits in base64, cell `iz * nx + ix`, lowest bit of a byte first. 1 means that somebody of this radius can stand in the middle of the cell. Doors count as open.

**A thing**: `id`, `name`, `kind`, `room`, `at` (its foot), `turn`, `size` (width, height, depth seen from its front), and where it applies `on` (what it stands on), `small` (can be picked up), `lamps` (what a switch switches), `cover` (beds: colour of the blanket, height of the mattress), and:

- `parts`, what moves: `id`, `kind`, `name`, `labels` (what to do at 0, what to do at 1), `pivot`, `axis`, `from`, `to`, `back` (seconds after which it goes back by itself). A `hinge` turns right-handed round `axis` through `pivot` by `from` to `to` radians; a `slide` moves along it by that many metres; `switch` and `tap` are on or off; a `chair` is drawn from the table; a `blanket` is made (0), folded back (1) or over whoever lies there (2).
- `uses`, what a person can do: `do` (its name), `label`, `clip` (name of a movement), `stand` `[x, z, angle]` of the feet before it starts. `seat` `[x, y, z, angle]`: the lowest point of the hips and the way one looks; with `lie` the middle of the back (in the bath the hips) and the way from feet to head. A seat is always behind whoever stands there; a movement that lies down on a bed or a sofa turns to the side by itself. `seat0`: where one sits down on a chair that has been drawn out; chair and person then go to `seat` together. `touch`: where the hand goes. `holds`: a tool, `fetch` `[x, z, angle]`: where one gets it. `step`: a movement that comes first, such as stepping into the bath: its `clip`, its `stand`, and the height `y` of the floor it ends on.
- `acts` of a use, what moves meanwhile: `[thing, part, phase, from, to, where]`. `phase` is `once`, or `in`, `loop` and `out` for uses that last as long as one likes; `from` and `to` are seconds; `where` is the place of the part afterwards, `null` for the other way round.
- `boxes`, for collisions: `[x, y, z, width, height, depth, angle, rounding]`, x, y, z the middle, width across the angle, depth along it. A small tree has two, pot and trunk: its leaves stop nobody.

**A grip** says how a thing lies in the hand. Its key is the name of the thing or its kind, and may have a clip behind it for one movement alone: `"book"`, `"book sofa_read"`. `python/neuralhome/held.py` turns it into a matrix and bends the fingers. Places in a hand are metres from the wrist, for somebody 1.7 m tall: along the fingers, out of the palm, towards the thumb. That way one grip is right for both hands and for every character.

| Key | |
|---|---|
| `hand` | `"r"`, `"l"` or `"both"`: then the middle between two hands counts |
| `at`, `of` | the place in the hand, and the place of the thing that comes to it, in the thing's own frame |
| `up`, `front` | where its top and its front look, as directions of the hand |
| `stays` | what the thing does by itself. Nothing: it is firm in the hand. `"upright"`: it stands straight and turns with the hand. `"level"`: its front may rise and sink, but it does not roll. `"reads"`: it looks to the eyes. `"floor"`: a stick that stands on the floor; `foot` is the height of its lowest point, `reach` how far above that it is held |
| `upper`, `runs` | a stick for two hands: `upper` has the `at`, `runs` and `fingers` of the hand that is higher, and `runs` says which way the stick goes through a hand, upwards. The arms bring both hands to it |
| `tips`, `rim` | a cup: how many degrees it tips at the lips, and its rim (x, y, z, radius) |
| `open` | it is used in its open form: the part `open` of the mesh is shown instead of the thing |
| `wide`, `palms` | a thing between two hands: metres from one palm to the other. The arms bring each hand to its side. `palms`: where the palm on the side of -x looks, as a direction of the thing; the other one is its mirror image |
| `across`, `ahead` | a thing that goes along with both hands, however they tilt it: the way from the left palm to the right one, and where the fingers point, as directions of the thing |
| `taken` | `"loop"`: the movement reaches for it at first and lets go of it at the end, so it is in the hands during its middle part only |
| `plays` | for a thing in one hand: the place where the other hand plays it |
| `before` | what was different in this grip for older movements. While the hands are at the thing, the version that fits them better is taken: for two hands the one that turns them less, otherwise the one with the other hand closer to `plays` |
| `fingers` | thumb: over the palm, away from the fingers, bent; then index, middle, ring and little finger: bent at the knuckle, and at the joints further out. Radians, counted from a straight finger |

The clips are names only. This repository holds no movements; NeuralMotion does.

## The mesh: `<name>.bin`

Raw deflate. Unpacked: the length of the header (uint32), the header as JSON, then arrays, all little-endian. `python/neuralhome/mesh.py` reads it in 40 lines.

| Array | Per point | Meaning |
|---|---|---|
| `pos` | 4 x uint16 | place, 0 to 65535 from -`spread` to `spread` metres; the fourth: material (lowest byte) |
| `nrm` | 4 x int8 | normal; the fourth is 127 on flat pieces that have a picture of their light |
| `uv` | 2 x int16 | metres on the surface, -32767 to 32767 from -`wide` to `wide` |
| `col` | 4 x uint8 | colour (sRGB); the fourth: how soft it is there, 0 to 250: how far a seat gives way under somebody, and what is above 0 of a cushion or of cloth counts as soft in the hand |
| `day` | uint32 | daylight, three times 10 bits; on flat pieces the place in the light picture, two times 16 bits |
| `lamp` | 4 x uint8 | light of the four lamps that matter in this room |
| `tri` | 3 x uint16 per triangle | numbers of points, counted from the first point of the part |
| `sheet_day`, `sheet_lamp` | | the light picture of walls and floors, `sheet` points wide and high, in the same two encodings |
| `probe_day`, `probe_lamp` | uint8 | light in the air, on a grid, from six sides (+x, -x, +y, -y, +z, -z): red, green, blue, and one number for each lamp |

Light is kept as the square root of its strength; the strongest value stands for `day` or `lamp` of the header. Each lamp was worked out alone, at full strength, without colour: the picture is the sum of the lamps that are on, times their colours.

The header:

- `groups`: a row for each part: room, thing, part, first point, first index, number of indices of its solid and of its clear triangles, then the lowest and the highest corner of its box. Parts are drawn as they are at 0. The room `props` holds what appears only in somebody's hand, each in its own frame: tools such as a brush, and as part `open` the open form of a thing, such as a book that is read. A part of a thing with the name of one of these tools, such as `knife` of the chopping board, is that tool at its place, and it is not drawn while the tool is held. The part `screen` of a bath is its glass with the frame; it is not drawn for an eye above the bath. The part `front` of the balcony's `room` is the outside of the house; it is not drawn while one looks at the home as a model.
- `arrays`: name, type, first byte (after the header), length.
- `lamps`: `id`, `at`, `colour`. `slots`: which four of them matter in each room.
- `probe`: `n` (places along x, y, z), `at` (the first), `step`.
- `materials`: `name`, `kind` (0 plain, 1 glass, 2 mirror, 3 television, 4 screen, 5 lamp shade, 6 bulb, 7 hot plate, 8 water, 9 view, 10 thin cloth and leaves), `size` (metres per repeat of the picture, 0 if it is shown once), `tint`, `rough`, `metal`, `bump`, `sheen`, `big` and `layer` (which picture of `layers`).
- `pictures`: `views` (what lies outside, day and evening), `shows` (what is on television).
- `tones`: the colour of every one of these pictures on the whole, for a page that cannot get it.
