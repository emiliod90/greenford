// A bench, a lamp and a waving neighbour outside the station. Copy this file to start a new thing.
export default {
  at: [-104, -2],
  facing: 225,
  build(kit) {
    const neighbour = kit.person('turquoise', 'metal_dark', 1.6, .2);
    const thing = kit.group(kit.bench(), kit.lamp(-1.6, 0, 4), kit.sign('WELCOME', 1.4, .35, '#ffffff', '#1c3f94', 0, 1.35, -.2), neighbour);
    thing.userData.neighbour = neighbour;
    return thing;
  },
  update(thing, dt, { time }) {
    thing.userData.neighbour.rotation.y = Math.sin(time) * .4;
  },
};
