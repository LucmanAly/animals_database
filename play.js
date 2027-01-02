// Plays a clip of this library on any rigged animal in Three.js.
//   const rig = bind(THREE, model, map);      once, while the animal stands in its resting pose
//   play(rig, clip, seconds, weight);         every frame
// map: { library bone name: bone name in the model }, see maps/. Missing bones are skipped.
// Turns are about the animal's own axes in its resting pose: x to its left, y up, z forward. So the same clip fits different skeletons.
// clip.move (optional) shifts the body bone: 1 is the height of that bone above the ground.
// clip.shift (optional) { bone: [[time, x, y, z], ...] } slides other bones in the same measure, for shoulder blades, lips and breath.
// rig.reset() puts every mapped bone back to rest. Use it before play when clips with different bones follow each other.
export function bind(T, model, map) {
  model.updateMatrixWorld(true);
  const inv = model.matrixWorld.clone().invert(), root = model.getWorldQuaternion(new T.Quaternion()).invert(), rig = { T, bones: {}, high: 1 };
  for (const name in map) {
    const b = model.getObjectByName(T.PropertyBinding.sanitizeNodeName(map[name])); if (!b) continue;
    const p = root.clone().multiply(b.parent.getWorldQuaternion(new T.Quaternion())), m = inv.clone().multiply(b.parent.matrixWorld);
    rig.bones[name] = { b, rest: b.quaternion.clone(), at: b.position.clone(), p, back: p.clone().invert(), into: new T.Matrix3().setFromMatrix4(m).invert() };
    if (name === 'body') rig.high = b.getWorldPosition(new T.Vector3()).applyMatrix4(inv).y;
  }
  rig.reset = () => { for (const name in rig.bones) { const r = rig.bones[name]; r.b.quaternion.copy(r.rest); r.b.position.copy(r.at); } };
  return rig;
}
const at = (k, s) => { let i = 0; while (i < k.length - 2 && k[i + 1][0] <= s) i++; const a = k[i], c = k[i + 1] || a, u = c[0] > a[0] ? Math.min(1, Math.max(0, (s - a[0]) / (c[0] - a[0]))) : 0; return [1, 2, 3].map(n => a[n] + (c[n] - a[n]) * u); };
export function play(rig, clip, t, weight = 1) {
  const { T } = rig, s = clip.loop ? ((t % clip.seconds) + clip.seconds) % clip.seconds : Math.min(Math.max(t, 0), clip.seconds);
  for (const name in clip.bones) {
    const r = rig.bones[name]; if (!r) continue;
    const q = new T.Quaternion().setFromEuler(new T.Euler(...at(clip.bones[name], s)));
    r.b.quaternion.slerp(r.back.clone().multiply(q).multiply(r.p).multiply(r.rest), weight);
  }
  for (const name in clip.shift || {}) { const r = rig.bones[name]; if (r) r.b.position.lerp(new T.Vector3(...at(clip.shift[name], s)).multiplyScalar(rig.high).applyMatrix3(r.into).add(r.at), weight); }
  const r = rig.bones.body; if (r) { const v = clip.move ? new T.Vector3(...at(clip.move, s)).multiplyScalar(rig.high).applyMatrix3(r.into) : new T.Vector3(); r.b.position.lerp(v.add(r.at), weight); }
}
