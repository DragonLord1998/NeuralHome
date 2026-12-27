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
| `water` | `taps`: `thing`, `part`, `at` (where it comes out), `low` (where it lands); `shower`: `thing`, `part`, `at`, `wide`; `bath`: `thing`, `tap` (number of the tap that fills it), `at`, `half` (half its size at the bottom and at the rim), `high` (their heights), `empty`, `full` |
| `walk` | the walking grid |
| `things` | everything that stands there |

**The walking grid**: `cell` (size of a cell), `x0`, `z0` (corner), `nx`, `nz`, `radius`, and `free`: bits in base64, cell `iz * nx + ix`, lowest bit of a byte first. 1 means that somebody of this radius can stand in the middle of the cell. Doors count as open.

**A thing**: `id`, `name`, `kind`, `room`, `at` (its foot), `turn`, `size` (width, height, depth seen from its front), and where it applies `on` (what it stands on), `small` (can be picked up), `lamps` (what a switch switches), `cover` (beds: colour of the blanket, height of the mattress), and:

- `parts`, what moves: `id`, `kind`, `name`, `labels` (what to do at 0, what to do at 1), `pivot`, `axis`, `from`, `to`, `back` (seconds after which it goes back by itself). A `hinge` turns right-handed round `axis` through `pivot` by `from` to `to` radians; a `slide` moves along it by that many metres; `switch` and `tap` are on or off; a `chair` is drawn from the table; a `blanket` is made (0), folded back (1) or over whoever lies there (2).
- `uses`, what a person can do: `do` (its name), `label`, `clip` (name of a movement), `stand` `[x, z, angle]` of the feet before it starts. `seat` `[x, y, z, angle]`: the lowest point of the hips and the way one looks; with `lie` the middle of the back and the way from feet to head. `seat0`: where one sits down on a chair that has been drawn out; chair and person then go to `seat` together. `touch`: where the hand goes. `holds`: a tool, `fetch` `[x, z, angle]`: where one gets it. `step`: a movement that comes first, such as stepping into the bath: its `clip`, its `stand`, and the height `y` of the floor it ends on.
- `acts` of a use, what moves meanwhile: `[thing, part, phase, from, to, where]`. `phase` is `once`, or `in`, `loop` and `out` for uses that last as long as one likes; `from` and `to` are seconds; `where` is the place of the part afterwards, `null` for the other way round.
- `boxes`, for collisions: `[x, y, z, width, height, depth, angle, rounding]`, x, y, z the middle, width across the angle, depth along it. A small tree has two, pot and trunk: its leaves stop nobody.

The clips are names only. This repository holds no movements; NeuralMotion does.

## The mesh: `<name>.bin`

Raw deflate. Unpacked: the length of the header (uint32), the header as JSON, then arrays, all little-endian. `python/neuralhome/mesh.py` reads it in 40 lines.

| Array | Per point | Meaning |
|---|---|---|
| `pos` | 4 x uint16 | place, 0 to 65535 from -`spread` to `spread` metres; the fourth: material (lowest byte) |
| `nrm` | 4 x int8 | normal; the fourth is 127 on flat pieces that have a picture of their light |
| `uv` | 2 x int16 | metres on the surface, -32767 to 32767 from -`wide` to `wide` |
| `col` | 4 x uint8 | colour (sRGB); the fourth: how far it gives way when somebody sits on it |
| `day` | uint32 | daylight, three times 10 bits; on flat pieces the place in the light picture, two times 16 bits |
| `lamp` | 4 x uint8 | light of the four lamps that matter in this room |
| `tri` | 3 x uint16 per triangle | numbers of points, counted from the first point of the part |
| `sheet_day`, `sheet_lamp` | | the light picture of walls and floors, `sheet` points wide and high, in the same two encodings |
| `probe_day`, `probe_lamp` | uint8 | light in the air, on a grid, from six sides (+x, -x, +y, -y, +z, -z): red, green, blue, and one number for each lamp |

Light is kept as the square root of its strength; the strongest value stands for `day` or `lamp` of the header. Each lamp was worked out alone, at full strength, without colour: the picture is the sum of the lamps that are on, times their colours.

The header:

- `groups`: a row for each part: room, thing, part, first point, first index, number of indices of its solid and of its clear triangles, then the lowest and the highest corner of its box. Parts are drawn as they are at 0.
- `arrays`: name, type, first byte (after the header), length.
- `lamps`: `id`, `at`, `colour`. `slots`: which four of them matter in each room.
- `probe`: `n` (places along x, y, z), `at` (the first), `step`.
- `materials`: `name`, `kind` (0 plain, 1 glass, 2 mirror, 3 television, 4 screen, 5 lamp shade, 6 bulb, 7 hot plate, 8 water, 9 view, 10 thin cloth and leaves), `size` (metres per repeat of the picture, 0 if it is shown once), `tint`, `rough`, `metal`, `bump`, `sheen`, `big` and `layer` (which picture of `layers`).
- `pictures`: `views` (what lies outside, day and evening), `shows` (what is on television).
