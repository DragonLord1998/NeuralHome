"""How things are held, the same in every home. Places in a hand are metres from the wrist, for somebody 1.7 m tall: along the fingers, out
of the palm, towards the thumb; directions are given in the same three axes. docs/format.md explains the words.

A name with the name of a movement behind it counts only while that movement goes on."""


def fingers(thumb, *others):
    """thumb: over the palm, away from the fingers, bent. The others: at the knuckle and at the two joints further out; radians, from straight"""
    others = list(others) + [others[-1]] * (4 - len(others))
    return [list(thumb), *(list(f) for f in others)]


GRIPS = {
    # by its handle; at the lips it tips
    "cup": dict(
        hand="r",
        of=[0.06, 0.045, 0],
        at=[0.083, 0.06, -0.007],
        up=[-0.236, 0.173, 0.956],
        front=[-0.886, 0.465, -0.043],
        stays="upright",
        tips=35,
        rim=[0, 0.085, 0, 0.04],
        fingers=fingers([0.8, 0.2, 0.2], [1.2, 0.9], [0.856, 1.278], [0.857, 1.259], [0.827, 1.221]),
    ),
    "phone": dict(
        hand="r",
        of=[0, -0.03, 0.008],
        at=[0.087, 0.027, -0.005],
        up=[-0.752, 0.001, -0.662],
        front=[0, 1, 0],
        fingers=fingers([-0.2, 0, -0.2], [0.09, 0.2], [-0.05, 0.9], [0.23, 0.9]),
    ),
    "remote": dict(
        hand="r",
        of=[0, -0.03, 0.006],
        at=[0.083, 0.032, -0.002],
        up=[-0.569, -0.428, -0.702],
        front=[-0.265, 0.905, -0.338],
        fingers=fingers([-0.06, -0.07, 0.151], [0.196, 1.04], [0.435, 1.144], [0.654, 1.418], [0.62, 1.263]),
    ),
    "brush": dict(
        hand="r",
        of=[0, 0.035, 0.02],
        at=[0.088, 0.046, -0.002],
        up=[-0.439, -0.496, -0.746],
        front=[0.012, 0.82, -0.565],
        fingers=fingers([0.501, 0.32, -0.103], [1.228, 0.925], [0.969, 1.05], [1.037, 1.334], [0.993, 1.208]),
    ),
    "toothbrush": dict(
        hand="r",
        of=[0, -0.01, 0.02],
        at=[0.092, 0.053, 0.055],
        up=[-0.518, -0.144, 0.814],
        front=[0.276, 0.876, 0.345],
        fingers=fingers([0.718, 0.064, -0.183], [0.416, 1.012], [0.309, 0.904], [0.438, 0.955], [0.521, 1.031]),
    ),
    "pen": dict(
        hand="r",
        of=[0, -0.02, 0.021],
        at=[0.104, 0.063, 0.007],
        up=[-0.523, -0.567, 0.635],
        front=[-0.532, 0.763, 0.281],
        fingers=fingers([0.669, 0.009, -0.148], [0.721, 1.301], [0.695, 0.86], [0.699, 0.888], [0.699, 0.921]),
    ),
    "spoon": dict(
        hand="r",
        of=[0, 0.03, 0.022],
        at=[0.089, 0.01, 0.088],
        up=[-0.08, -0.551, 0.831],
        front=[0.49, -0.683, -0.408],
        fingers=fingers([-0.207, -0.096, -0.182], [0.664, 1.032], [0.678, 1.048], [0.586, 1.022], [0.571, 1.035]),
    ),
    "knife": dict(
        hand="r",
        of=[0, 0.025, 0.02],
        at=[0.094, 0.058, -0.001],
        up=[-0.545, -0.664, -0.501],
        front=[0.778, -0.594, -0.153],
        fingers=fingers([1.015, 0.588, -0.167], [1.272, 0.319], [0.786, 0.861], [1.022, 1.235], [1.059, 1.065]),
    ),
    # flat under the hand
    "cloth": dict(hand="r", of=[0, 0, 0.003], at=[0.09, 0.022, 0], up=[-1, 0, 0], front=[0, 1, 0], fingers=fingers([-0.2, 0, -0.6], [0.1, 0.1])),
    "plate": dict(
        hand="r",
        of=[0, 0.012, -0.115],
        at=[0.086, 0.046, 0.026],
        up=[0, 0, 1],
        front=[1, 0, 0],
        stays="upright",
        fingers=fingers([0.294, 0.251, -0.379], [0.45, 0.339], [0.459, 0.405], [0.362, 0.281], [0.205, 0.22]),
    ),
    "apple": dict(
        hand="r",
        of=[0, 0, 0.035],
        at=[0.082, 0.052, 0.007],
        up=[-1, 0, 0],
        front=[0, 1, 0],
        fingers=fingers([0.392, 0.405, 0.069], [0.214, 1.237], [0.745, 0.796], [0.987, 1.085], [1.057, 1.262]),
    ),
    # out of the shelf, by its back
    "book": dict(
        hand="r",
        of=[0.011, 0, 0.105],
        at=[0.08, 0.03, 0.004],
        up=[0, 0, 1],
        front=[-1, 0, 0],
        fingers=fingers([1.2, 0.5, 0.2], [0.1, 0.2], [0.05, 0.3], [0.15, 0.2], [0.2, 0.3]),
    ),
    # open, on both palms
    "book sofa_read": dict(
        hand="both",
        of=[0, 0.06, 0.037],
        at=[0.075, 0.026, 0],
        stays="reads",
        open=True,
        wide=0.175,
        palms=[0.45, 0, 0.89],
        fingers=fingers([-0.2, 0, -0.6], [0.1, 0.1]),
    ),
    # before: in older movements the palms look away, and it leans on the backs of the hands
    "book bed_read": dict(
        hand="both",
        of=[0, 0.06, 0.037],
        at=[0.075, 0.026, 0],
        stays="reads",
        open=True,
        wide=0.175,
        palms=[0.45, 0, 0.89],
        fingers=fingers([-0.2, 0, -0.6], [0.1, 0.1]),
        before=dict(at=[0.075, -0.013, 0.016], palms=[0.1, -0.15, -0.98], fingers=fingers([0.7, 0.2, 0], [0.45, 0])),
    ),
    "kettle": dict(
        hand="r",
        of=[0, 0.19, 0.1],
        at=[0.086, 0.033, 0.011],
        up=[0, 0, 1],
        front=[-1, 0, 0],
        stays="level",
        fingers=fingers([0.915, 0.376, -0.502], [-0.037, 1.507], [-0.039, 1.267], [0.791, 1.17], [0.77, 1.23]),
    ),
    "can": dict(
        hand="r",
        of=[0, 0.14, -0.124],
        at=[0.102, 0.057, 0],
        up=[0, 0, 1],
        front=[1, 0, 0],
        stays="level",
        fingers=fingers([0, 0, -0.2], [0.7, 0.6], [1.3, 1.1], [1.2, 0.6], [0.7, 0.45]),
    ),
    # by its upper edge
    "towel": dict(
        hand="r",
        of=[0, 0.5, 0],
        at=[0.089, 0.056, 0.001],
        front=[0, 1, 0],
        stays="upright",
        fingers=fingers([0.5, -0.2, 0], [0.521, 0.773], [0.415, 0.712], [0.594, 0.668], [0.684, 0.639]),
    ),
    # over the hair, between two hands
    "towel towel_dry": dict(
        hand="both",
        of=[0, 0, 0],
        at=[0.075, 0.026, 0],
        stays="upright",
        open=True,
        wide=0.252,
        fingers=fingers([1, -0.2, -0.4], [0.2, 0.9], [0.6, 0], [0.5, 0], [0.2, 0.3]),
    ),
    # the upper hand lies on its end
    "broom": dict(
        hand="both",
        at=[0.078, 0.037, 0],
        runs=[-0.3, -0.15, 0.94],
        stays="floor",
        foot=0,
        reach=1.405,
        fingers=fingers([-0.4, 0.6, -0.2], [1.1, 1.1], [0.8, 1.2], [0.9, 0.8], [0.8, 0.2]),
        upper=dict(at=[0.084, 0.042, 0], runs=[-0.15, -0.87, 0.45], fingers=fingers([0.6, 0, 0.2], [0.9, 1.3], [0.6, 1.2], [1.2, 0.5], [1.4, 0.2])),
    ),
    "mop": dict(
        hand="both",
        at=[0.078, 0.037, 0],
        runs=[-0.3, -0.15, 0.94],
        stays="floor",
        foot=-0.8,
        reach=1.405,
        fingers=fingers([-0.4, 0.6, -0.2], [1.1, 1.1], [0.8, 1.2], [0.9, 0.8], [0.8, 0.2]),
        upper=dict(at=[0.084, 0.042, 0], runs=[-0.15, -0.87, 0.45], fingers=fingers([0.6, 0, 0.2], [0.9, 1.3], [0.6, 1.2], [1.2, 0.5], [1.4, 0.2])),
    ),
    "vacuum": dict(
        hand="r",
        at=[0.077, 0.05, 0.002],
        stays="floor",
        foot=0,
        reach=1.04,
        fingers=fingers([0.213, -0.774, -0.064], [1.335, 1.052], [0.847, 0.836], [0.806, 0.706], [0.466, 0.989]),
    ),
    # the left hand is at the neck
    "ukulele": dict(
        hand="l",
        of=[0, 0.46, 0.045],
        at=[0.085, 0.034, 0],
        up=[0, 0, 1],
        front=[0.87, -0.5, 0],
        plays=[0, 0.158, 0.04],
        fingers=fingers([-0.2, 0, -0.3], [1.3, 0.3], [1.3, 0.3], [1.3, 0.15], [1.0, 0.3]),
        before=dict(
            at=[0.103, 0.062, 0.02],
            up=[-0.72, -0.129, 0.676],
            front=[0.448, -0.838, 0.289],
            fingers=fingers([0.903, 0.011, -0.17], [1.078, 1.255], [0.494, 0.286], [0.662, 0.297], [0.394, 0.368]),
        ),
    ),
    "box": dict(
        hand="both", of=[0, 0, 0.12], at=[0.075, 0.026, 0], stays="upright", wide=0.3, palms=[1, 0, 0], fingers=fingers([-0.2, 0, -0.6], [0.1, 0.1])
    ),
    # by its shoulders, off the hook
    "coat": dict(
        hand="both",
        taken="loop",
        of=[0, 0.59, 0],
        at=[0.075, 0.03, 0],
        front=[-1, 0, 0],
        stays="upright",
        wide=0.36,
        fingers=[[0.5, -0.5, -0.1], [0.9, 0.6], [1.2, 0.4], [0.6, 0.85], [0.6, 0.85]],
    ),
    # by both corners of its near side
    "pillow": dict(
        hand="both",
        taken="loop",
        of=[0.303, 0.2, 0],
        at=[0.075, 0.026, 0],
        across=[0.01, 0.904, -0.428],
        ahead=[-0.946, -0.288, -0.147],
        wide=0.38,
        fingers=[[1.1, -0.5, 0.1], [0, 0.25], [0, 0.25], [0.2, 0.15], [0.3, 0.3]],
    ),
    # pressed to the chest
    "cushion": dict(
        hand="both",
        of=[0, 0.2, 0.1],
        at=[0.08, 0.01, 0],
        up=[0, 0.17, 1],
        front=[0, -1, 0],
        fingers=fingers([-0.2, 0, 0], [0.5, 0.6], [0.45, 0.6], [0.3, 0.6], [0.3, 0.5]),
    ),
}
