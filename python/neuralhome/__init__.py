"""The plan of a home for characters: ways, uses, boxes; somebody who lives there; and a reader for the mesh. Nothing but numpy is needed."""

from .day import Day
from .errand import Broken, Errand
from .flat import Flat, Track
from .held import Held
from .mesh import Mesh
from .movements import LATER, needs
from .resident import Resident
from .water import Water

__all__ = ["LATER", "Broken", "Day", "Errand", "Flat", "Held", "Mesh", "Resident", "Track", "Water", "needs"]
