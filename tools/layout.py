"""The layout that is being built: tools/layouts/<name>.py. make.py chooses it; on its own a script takes the flat."""

import importlib
import os

globals().update(vars(importlib.import_module("layouts." + os.environ.get("LAYOUT", "flat"))))
