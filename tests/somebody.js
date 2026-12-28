// For the tests: the joints of somebody who lies on their back on this seat, or `up` metres above it, by their roles
export function lying([x, y, z, a], up = 0) {
  const p = (ahead, side, high = 0.1) => [x + Math.sin(a) * ahead + Math.cos(a) * side, y + high + up, z + Math.cos(a) * ahead - Math.sin(a) * side],
    both = (role, ahead, side, high) => ({ [`${role}_l`]: p(ahead, side, high), [`${role}_r`]: p(ahead, -side, high) });
  return {
    ...{ hips: p(0, 0), spine: p(0.12, 0), chest: p(0.3, 0), neck: p(0.5, 0), head: p(0.6, 0, 0.12) },
    ...both('upper_arm', 0.42, 0.17),
    ...both('forearm', 0.18, 0.27, 0.06),
    ...both('hand', 0.0, 0.14, 0.27),
    ...both('thigh', -0.05, 0.09),
    ...both('shin', -0.45, 0.1, 0.07),
    ...both('foot', -0.83, 0.1, 0.05),
    ...both('toes', -0.9, 0.12, 0.17),
  };
}

// and of somebody who sits there, with both hands `ahead` metres before the hips and as high as `hand`
export function sitting([x, y, z, a], hand, ahead = 0.4) {
  const p = (far, side, high) => [x + Math.sin(a) * far + Math.cos(a) * side, high, z + Math.cos(a) * far - Math.sin(a) * side],
    both = (role, far, side, high) => ({ [`${role}_l`]: p(far, side, high), [`${role}_r`]: p(far, -side, high) });
  return {
    ...{ hips: p(0, 0, y + 0.1), spine: p(0, 0, y + 0.22), chest: p(0, 0, y + 0.4), neck: p(0.02, 0, y + 0.6), head: p(0.04, 0, y + 0.7) },
    ...both('upper_arm', 0, 0.17, y + 0.55),
    ...both('forearm', 0.1, 0.2, y + 0.32),
    ...both('hand', ahead, 0.1, hand),
    ...both('thigh', 0.05, 0.09, y + 0.09),
    ...both('shin', 0.47, 0.1, y + 0.06),
    ...both('foot', 0.45, 0.1, 0.08),
    ...both('toes', 0.58, 0.1, 0.03),
  };
}
