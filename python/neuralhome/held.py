"""What somebody holds: where the thing is while hands and arms move, and how the fingers close round it.

The plan says for every thing how it is taken (`grips`, docs/format.md). The movement brings the hand, this puts the thing into it:

    held = Held(flat, character)
    turns, places, shown = held.step(dt, *resident.holding, turns, places)

turns and places are those of all bones, as everywhere in this series: turns count from the common pose, upright, arms level to the sides and
palms down. `shown` is for home.carry(name, matrix, open) in the page; the matrix has three rows and leads from the frame of the thing (its
foot at zero, its front to +z) to the room."""

import numpy as np

UP = np.array([0.0, 1.0, 0.0])
USUAL = 1.7  # metres: places in a hand are given for somebody so tall
FINGERS = ("thumb", "index", "middle", "ring", "little")
THUMB = np.array([0.76, -0.46, 0.46])  # where a thumb points that is not bent, with the palm down and the fingers to the left
SOFT = 0.35  # seconds until fingers have closed, or a thing lies differently in the hand
FURTHER = 1.1, 0.7  # how much more the second and the third joint of a finger bend than the first
NEAR = 1.0  # metres: from there a hand takes a thing out of its place, and puts it back
BETTER = 0.8, 0.15  # another grip is taken when it is so much better for so many seconds, and not while a hand only passes by
LOOK = 0.1  # seconds from one look at that to the next
AT_IT = 0.1, 0.2  # metres: one can see how a thing is held when two hands are as far apart as it is wide, or the other hand is where it plays
SIP = 0.16, 0.05  # metres between mouth and rim: a cup begins to tip, and is at the lips


def unit(v):
    return v / max(np.linalg.norm(v), 1e-9)


def ease(t):
    t = min(max(t, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def turned(axis, angle):
    """a turn round an axis"""
    x, y, z = unit(np.asarray(axis, float))
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + np.sin(angle) * K + (1 - np.cos(angle)) * K @ K


def between(A, B, u):
    """a turn on the way from one to another"""
    if u <= 0 or u >= 1:
        return A if u <= 0 else B
    D = B @ A.T
    axis = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]])
    angle = np.arctan2(np.linalg.norm(axis), np.trace(D) - 1)
    if np.linalg.norm(axis) < 1e-6:  # the same, or just the other way round
        return A if angle < 1 else (A if u < 0.5 else B)
    return turned(axis, angle * u) @ A


def least(a, b):
    """the smallest turn that brings one direction to another"""
    a, b = unit(a), unit(b)
    axis = np.cross(a, b)
    return turned(axis, np.arctan2(np.linalg.norm(axis), a @ b)) if np.linalg.norm(axis) > 1e-9 else np.eye(3)


def facing(across, ahead):
    """three directions, in columns: along the first one, as far ahead as that leaves, and across both"""
    X = unit(np.asarray(across, float))
    Z = unit(ahead - X * (X @ ahead))
    return np.stack([X, np.cross(Z, X), Z], 1)


def rows(R, at, of):
    """a matrix that turns by R and brings the point `of` to `at`"""
    return np.concatenate([R, (np.asarray(at) - R @ np.asarray(of, float))[:, None]], 1)


class Hand:
    """The axes of a hand are where its fingers point, where its palm looks, and where its thumb is."""

    def __init__(self, character, turns, places, side):
        j = character.roles[f"hand_{side}"]
        self.side, self.size, self.wrist, self.turn = side, character.height / USUAL, places[j], turns[j]
        out = 1.0 if side == "l" else -1.0
        self.axes = np.array([[out, 0, 0], [0, -1.0, 0], [0, 0, 1.0]]) @ turns[j].T  # in rows

    def way(self, v):
        """a direction of the hand in the room"""
        return np.asarray(v, float) @ self.axes

    def place(self, at):
        """a place in the hand, in metres from the wrist"""
        return self.wrist + self.way(at) * self.size


def palm(hand, R, grip, x):
    """the turn that lays a hand on its side of a thing: x is 1 on the side of +x, or -1"""
    return least(hand.way([0, 1, 0]), R @ (grip["palms"] * np.array([-x, 1, 1])))


ANYHOW = dict(hand="r", at=[0.075, 0.04, 0.0], of=[0.0, 0.0, 0.0], front=[0.0, 1.0, 0.0], stays="upright")


def grip_of(flat, name, clip=None):
    """how something is held: during this movement, or anyway"""
    grips, thing = flat.plan.get("grips", {}), flat.things.get(name)
    for key in (name, thing and thing["kind"]):
        for k in (f"{key} {clip}", key):
            if k in grips:
                return grips[k]
    return ANYHOW


def on_the_way(A, B, u):
    """a matrix between two"""
    return np.concatenate([between(A[:, :3], B[:, :3], u), A[:, 3:] * (1 - u) + B[:, 3:] * u], 1)


class Held:
    def __init__(self, flat, character):
        """character: with roles, parent, joints (in the common pose) and height, as a Character of NeuralCharacterEngine"""
        self.flat, self.character = flat, character
        self.name = self.grip = self.last = None  # what is held, how, and how it was held before
        self.better = self.since = 0.0  # seconds for which another grip has been better, and since the last look at that
        self.older = {}  # name of a grip: the one for older movements, see fitting()
        self.place = self.now = None  # where it lies when nobody has it, if that is near, and where it is
        self.shown, self.back = 0.0, False  # seconds since something changed; it is being put back
        self.fingers = {}  # bone: side, finger, joint
        self.straight = {}  # and the turn that makes the finger straight: in the common pose some hands are open, others a little closed
        for side in "lr":
            for f in FINGERS:
                line = [character.roles.get(f"{f}_{k}_{side}") for k in (1, 2, 3)]
                if None in line:
                    continue
                a, b, c = (np.asarray(character.joints[j], float) for j in line)
                to = THUMB * [1 if side == "l" else -1, 1, 1] if f == "thumb" else (b - a) * [1, 0, 1]
                for k, way in enumerate((b - a, c - b, c - b)):
                    self.fingers[line[k]] = side, f, k + 1
                    self.straight[line[k]] = least(way, to)

    def step(self, dt, name, clip, turns, places):
        """name: what is held, or None. clip: the movement it is held for, or None. Gives turns and places with the fingers closed round it, and
        what is to be shown: {"name", "matrix", "open"}, or None"""
        if name and (name != self.name or self.back):
            self.name, self.grip, self.last, self.back, self.shown = name, None, None, False, 0.0
            self.place = self.lies(name, turns, places)
        elif not name and self.name and not self.back:
            self.back, self.shown, self.place = True, 0.0, self.lies(self.name, turns, places)
            if self.place is None:
                self.name = None
        if not self.name:
            return turns, places, None
        self.shown += dt
        if self.back:
            u = ease(self.shown / SOFT)
            if u >= 1:
                self.name = None
                return turns, places, None
            turns, places = self.close(self.grip, turns, places, 1 - u)
            return turns, places, dict(name=self.name, matrix=on_the_way(self.now, self.place, u), open=False)
        grip = self.fitting(dt, grip_of(self.flat, name, clip), turns, places)
        if grip is not self.grip:
            self.last, self.grip, self.shown = self.grip, grip, dt
        u = ease(self.shown / SOFT)
        self.now = self.matrix(grip, turns, places)
        if u < 1 and (self.last or self.place is not None):
            before = self.matrix(self.last, turns, places) if self.last else self.place
            self.now = on_the_way(before, self.now, u)
        if self.last and u < 1:
            turns, places = self.close(self.last, turns, places, 1 - u)
        turns, places = self.comes(grip, self.now, turns, places, u)
        turns, places = self.close(grip, turns, places, u)
        return turns, places, dict(name=name, matrix=self.now, open=bool(grip.get("open")))

    def fitting(self, dt, grip, turns, places):
        """A movement may be older than the grip. Then `before` says what was different, and the one that fits the hands better is taken. That
        shows only while they are at the thing; before and afterwards it stays as it is"""
        if "before" not in grip:
            return grip
        old = self.older.setdefault(id(grip), {**grip, **grip["before"]})
        now, other = (old, grip) if self.grip is old else (grip, old)
        self.since += dt
        if self.since < LOOK:
            return now
        dt, self.since = self.since, 0.0
        a, b = self.misfit(now, turns, places), self.misfit(other, turns, places)
        there = a is not None and b is not None and ("plays" not in grip or b < AT_IT[1])
        self.better = self.better + dt if there and b < a * BETTER[0] else 0.0
        return other if self.better > BETTER[1] else now

    def misfit(self, grip, turns, places):
        """how far the hands are from where this grip wants them, or None if two hands are not at the thing"""
        hands = {s: Hand(self.character, turns, places, s) for s in "lr"}
        M = self.matrix(grip, turns, places)
        if "wide" in grip:  # how much they would have to turn
            at = [h.place(grip["at"]) for h in hands.values()]
            if abs(np.linalg.norm(at[0] - at[1]) - grip["wide"]) > AT_IT[0]:
                return None
            x = 1 if (at[0] - at[1]) @ M[:, 0] > 0 else -1
            return sum(float(np.linalg.norm(palm(h, M[:, :3], grip, k) - np.eye(3))) for h, k in zip(hands.values(), (x, -x)))
        other = hands["r" if grip["hand"] == "l" else "l"].place(ANYHOW["at"])
        return float(np.linalg.norm(other - M[:, :3] @ grip["plays"] - M[:, 3]))

    def lies(self, name, turns, places):
        """the matrix of a thing in its place, if a hand reaches it from here"""
        t = self.flat.things.get(name)
        if not t or min(np.linalg.norm(places[self.character.roles[f"hand_{s}"]] - t["at"]) for s in "lr") > NEAR:
            return None
        c, s = np.cos(t["turn"]), np.sin(t["turn"])
        return np.array([[c, 0, s, t["at"][0]], [0, 1, 0, t["at"][1]], [-s, 0, c, t["at"][2]]], float)

    # ---- the thing ----
    def matrix(self, grip, turns, places):
        c, stays = self.character, grip.get("stays")
        hands = [Hand(c, turns, places, s) for s in ("lr" if grip["hand"] == "both" else grip["hand"])]
        at = [h.place(self.sides(grip, turns, places)[h.side]["at"]) for h in hands]
        if stays == "floor":
            return self.stick(grip, turns, at)
        middle = sum(at) / len(at)
        up, front = (sum(h.way(grip[k]) for h in hands) if k in grip else None for k in ("up", "front"))
        if stays == "level":  # its front follows the hand, and it does not roll over
            Z = unit(front)
            X = unit(np.cross(UP, Z))
        elif stays == "upright":
            X = unit(at[0] - at[1]) * [1, 0, 1] if front is None else np.cross(UP, front)  # between the hands, or as they look
            X = unit(X)
            Z = np.cross(X, UP)
        elif "across" in grip:  # it goes along with both hands, however they tilt it
            own, now = facing(grip["across"], grip["ahead"]), facing(at[1] - at[0], sum(h.way([1, 0, 0]) for h in hands))
            return rows(now @ own.T, middle, grip["of"])
        elif stays == "reads":  # it looks to the eyes, its upper edge where the top of the head is
            Z = unit(self.eyes(turns, places) - middle)
            X = unit(np.cross(turns[c.roles["head"]] @ UP, Z))
        else:
            Y = unit(up)
            X = unit(np.cross(Y, front))
            Z = np.cross(X, Y)
        R = np.stack([X, np.cross(Z, X), Z], 1)
        if grip.get("tips"):
            R = self.sip(grip, R, middle, turns, places)
        return rows(R, middle, grip["of"])

    def eyes(self, turns, places):
        """the middle between them, guessed for somebody without eyes that move"""
        c = self.character
        if "eye_l" in c.roles and "eye_r" in c.roles:
            return (places[c.roles["eye_l"]] + places[c.roles["eye_r"]]) / 2
        return places[c.roles["head"]] + turns[c.roles["head"]] @ [0, 0.06, 0.07] * c.height / USUAL

    def sip(self, grip, R, at, turns, places):
        """close to the mouth a cup tips towards it"""
        c = self.character
        k = c.height / USUAL
        mouth = self.eyes(turns, places) + turns[c.roles["head"]] @ [0, -0.063 * k, 0.035 * k]
        rim = at + R @ (np.array(grip["rim"][:3]) - grip["of"])
        way = (mouth - rim) * [1, 0, 1]
        far = np.linalg.norm(mouth - rim) - grip["rim"][3]
        much = ease((SIP[0] * k - far) / (SIP[0] - SIP[1]))
        return turned(np.cross(UP, way), np.radians(grip["tips"]) * much) @ R if much and np.linalg.norm(way) > 0.01 else R

    def stick(self, grip, turns, at):
        """a broom stands on the floor. The upper hand holds it, and it leans to the lower one, or straight ahead"""
        low, top = min(at, key=lambda p: p[1]), max(at, key=lambda p: p[1])
        ahead = unit((turns[self.character.roles["hips"]] @ [0, 0, 1.0]) * [1, 0, 1])
        way = ahead if len(at) < 2 else unit((low - top) * [1, 0, 1])
        long = grip["reach"]  # from its lowest point to the hand
        out = np.sqrt(max(long**2 - top[1] ** 2, 0))
        Y = unit(np.array([0, min(top[1], long), 0]) - way * out)
        Z = unit(ahead - Y * (ahead @ Y))
        return rows(np.stack([np.cross(Y, Z), Y, Z], 1), top - Y * long, [0, grip["foot"], 0])

    def comes(self, grip, matrix, turns, places, much=1.0):
        """a movement rarely has both hands just where the thing is: they come to it. A stick runs through them, a book lies between them"""
        stick = grip.get("stays") == "floor" and "upper" in grip
        if not stick and "wide" not in grip:
            return turns, places
        R, own = matrix[:, :3], [0, grip["foot"], 0] if stick else grip["of"]
        origin, hands = R @ own + matrix[:, 3], self.sides(grip, turns, places)
        at = {side: Hand(self.character, turns, places, side).place(g["at"]) for side, g in hands.items()}
        line = R @ grip.get("across", [1, 0, 0])
        first = max(at, key=lambda side: at[side] @ line)  # which hand is where the thing has its +x
        for side, g in hands.items():
            hand = Hand(self.character, turns, places, side)
            if stick:
                to = origin + R[:, 1] * min((at[side] - origin) @ R[:, 1], grip["reach"])
                D = least(hand.way(g["runs"]), R[:, 1])
            else:
                x = 1 if side == first else -1
                to = origin + line * x * grip["wide"] / 2
                D = palm(hand, R, g, x) if "palms" in g else np.eye(3)
            D = between(np.eye(3), D, much)
            wrist = at[side] + (to - at[side]) * much - D @ (at[side] - hand.wrist)
            turns, places = self.arm(side, wrist, D @ hand.turn, turns, places)
        return turns, places

    def arm(self, side, wrist, turn, turns, places):
        """the hand is there, turned so; the elbow stays on the side where it is"""
        r = self.character.roles
        if f"upper_arm_{side}" not in r or f"forearm_{side}" not in r:
            return turns, places
        shoulder, elbow, hand = (r[f"{k}_{side}"] for k in ("upper_arm", "forearm", "hand"))
        S, E, W = places[shoulder], places[elbow], places[hand]
        a, b = np.linalg.norm(E - S), np.linalg.norm(W - E)
        u = unit(wrist - S)
        d = min(max(np.linalg.norm(wrist - S), abs(a - b) + 1e-3), a + b - 1e-3)
        along = (a * a + d * d - b * b) / (2 * d)
        out = unit((E - S) - u * ((E - S) @ u))
        E2 = S + u * along + out * np.sqrt(max(a * a - along * along, 0))
        return self.follow(
            {shoulder: least(E - S, E2 - S) @ turns[shoulder], elbow: least(W - E, S + u * d - E2) @ turns[elbow], hand: turn}, turns, places
        )

    def follow(self, new, turns, places):
        """some bones turn, and everything that hangs on them goes along"""
        c, was = self.character, turns
        turns, places, moved = np.array(turns, float), np.array(places, float), set()
        for j, p in enumerate(c.parent):  # a parent always comes before its children
            if p in moved:
                places[j] = places[p] + turns[p] @ (c.joints[j] - c.joints[p])
            if j in new:
                turns[j] = new[j]
            elif p in moved:
                turns[j] = turns[p] @ was[p].T @ was[j]
            if j in new or p in moved:
                moved.add(j)
        return turns, places

    # ---- the fingers ----
    def sides(self, grip, turns, places):
        """what of the grip is meant for which hand"""
        if grip["hand"] != "both":
            return {grip["hand"]: grip}
        if "upper" not in grip:
            return {"l": grip, "r": grip}
        l, r = (places[self.character.roles[f"hand_{s}"]][1] for s in "lr")
        return {"l": grip, "r": grip["upper"]} if l < r else {"r": grip, "l": grip["upper"]}

    def close(self, grip, turns, places, much=1.0):
        """the fingers lie round the thing as the grip says, whatever the movement does with them. Angles count from straight fingers"""
        bends, new = {side: g.get("fingers") for side, g in self.sides(grip, turns, places).items()}, {}
        along = {}  # how far each finger is bent so far
        for j, (side, f, k) in sorted(self.fingers.items(), key=lambda q: q[1][2]):
            if not bends.get(side):
                continue
            H, out = turns[self.character.roles[f"hand_{side}"]], 1.0 if side == "l" else -1.0
            bend = bends[side][FINGERS.index(f)]
            if f == "thumb":  # over the palm, away from the fingers, and round
                over, away, close = np.array(bend) * (1.0 if k == 1 else 0.6)
                v = np.array([over, -out * away, -out * close])
            else:
                first, more = bend
                v = np.array([0, 0, -out * (first if k == 1 else more * FURTHER[k - 2])])
            along[side, f] = along.get((side, f), np.eye(3)) @ turned(v, np.linalg.norm(v))
            new[j] = between(turns[j], H @ along[side, f] @ self.straight[j], much)
        return self.follow(new, turns, places) if new else (turns, places)
