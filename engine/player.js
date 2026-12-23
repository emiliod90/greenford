// The walker: keys, mouse, camera, and not walking through walls.
import * as THREE from 'three';
import { makeKit } from './kit.js';
const R = .32, H = 1.75, up = new THREE.Vector3(0, 1, 0);
export function makePlayer(scene, camera, dom, world) {
  const body = makeKit({}).person('#c8452f', '#24303a'); scene.add(body);
  const pos = body.position, vel = new THREE.Vector3(), keys = {}; let yaw = 0, pitch = -.12, grounded = false, fly = false, dist = 4.2, step = 0;
  addEventListener('keydown', e => { if (e.metaKey || e.ctrlKey) return; keys[e.code] = true; if (e.repeat) return; if (e.code == 'KeyF') { fly = !fly; vel.set(0, 0, 0); } if (e.code == 'KeyV') dist = dist ? 0 : 4.2; if (e.code == 'Space') e.preventDefault(); });
  addEventListener('keyup', e => keys[e.code] = false); addEventListener('blur', () => { for (const k in keys) keys[k] = false; });
  dom.addEventListener('mousemove', e => { if (document.pointerLockElement != dom) return; yaw -= e.movementX * .0023; pitch = Math.max(-1.45, Math.min(1.2, pitch - e.movementY * .0023)); });
  const seg = new THREE.Line3(), box = new THREE.Box3(), a = new THREE.Vector3(), b = new THREE.Vector3(), dir = new THREE.Vector3(), ray = new THREE.Ray();
  function collide(solids) { // push the walker's capsule out of anything it touches
    seg.start.set(pos.x, pos.y + R, pos.z); seg.end.set(pos.x, pos.y + H - R, pos.z); const y0 = seg.start.y;
    for (const s of solids) s.shapecast({
      intersectsBounds: q => { box.makeEmpty().expandByPoint(seg.start).expandByPoint(seg.end).expandByScalar(R); return q.intersectsBox(box); },
      intersectsTriangle: t => { const d = t.closestPointToSegment(seg, a, b); if (d < R && d > 1e-6) { dir.copy(b).sub(a).multiplyScalar((R - d) / d); seg.start.add(dir); seg.end.add(dir); } },
    });
    dir.set(seg.start.x - pos.x, seg.start.y - y0, seg.start.z - pos.z); pos.add(dir); return dir.y > 1e-4 && dir.y > Math.hypot(dir.x, dir.z) * .5;
  }
  return {
    pos, get facing() { return ((-yaw * 180 / Math.PI) % 360 + 360) % 360; }, get flying() { return fly; }, keys,
    put(x, z, facing = 0) { pos.set(x, 1.2, z); vel.set(0, 0, 0); yaw = -facing * Math.PI / 180; fly = false; },
    update(dt) {
      const f = (keys.KeyW || keys.ArrowUp ? 1 : 0) - (keys.KeyS || keys.ArrowDown ? 1 : 0), r = (keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0), run = keys.ShiftLeft || keys.ShiftRight;
      const speed = fly ? (run ? 90 : 25) : run ? 6.5 : 2.4, move = new THREE.Vector3(r, 0, -f); if (move.lengthSq()) move.normalize().applyAxisAngle(up, yaw).multiplyScalar(speed);
      if (fly) { pos.addScaledVector(move, dt); pos.y = Math.max(0, pos.y + ((keys.Space ? 1 : 0) - (keys.KeyC ? 1 : 0)) * speed * .6 * dt); grounded = false; }
      else {
        if (keys.Space && grounded) { vel.y = 4.6; grounded = false; }
        const n = Math.max(1, Math.ceil(dt * 60 * (run ? 2 : 1))), h = dt / n; box.setFromCenterAndSize(pos, new THREE.Vector3(6, 8, 6)); const solids = world.solids(box); let onFloor = false;
        for (let i = 0; i < n; i++) { vel.y -= 14 * h; pos.addScaledVector(move, h); pos.y += vel.y * h; if (collide(solids)) { onFloor = true; vel.y = Math.max(0, vel.y); } if (pos.y < 0) { pos.y = 0; vel.y = 0; onFloor = true; } }
        grounded = onFloor;
      }
      const v = Math.hypot(move.x, move.z); if (v) { const want = Math.atan2(move.x, move.z); let d = want - body.rotation.y; d = Math.atan2(Math.sin(d), Math.cos(d)); body.rotation.y += d * Math.min(1, dt * 12); step += dt * v * 2.2; }
      body.userData.legs.forEach((l, i) => l.rotation.x = v && !fly ? Math.sin(step + i * Math.PI) * .5 : 0); body.visible = dist > 0;
      camera.rotation.set(pitch, yaw, 0, 'YXZ'); const eye = new THREE.Vector3(pos.x, pos.y + 1.62, pos.z), back = new THREE.Vector3(0, 0, 1).applyEuler(camera.rotation); let d = dist;
      if (d) { ray.set(eye, back); box.makeEmpty().expandByPoint(eye).expandByPoint(b.copy(eye).addScaledVector(back, d)).expandByScalar(.2); for (const s of world.solids(box)) { const hit = s.raycastFirst(ray, THREE.DoubleSide); if (hit && hit.distance - .25 < d) d = Math.max(.3, hit.distance - .25); } }
      camera.position.copy(eye).addScaledVector(back, d); camera.position.y = Math.max(.2, camera.position.y);
    },
  };
}
