// Plays clips one after another without a jump, lays faces over them and moves the animal so its feet stay put.
//   const a = new Actor(THREE, gltf, map); scene.add(a.root);
//   a.play(walk); a.face(happy); every frame: a.update(seconds)
// The clips inside the GLB files carry a bone called 'root' that moves through the world. The Actor moves a.root itself, so it holds that bone still:
// an animal can not be moved twice, not even if an AnimationMixer runs on the same model. For a mixer of your own, inPlace(clip) takes the way through the world out of a clip.
// Steady gaits share their phase (0 = the left hind foot lands), so walk, trot and run melt into each other step by step.
import { bind, play } from '../play.js';
const ease = u => u * u * (3 - 2 * u), key = (k, s) => { let i = 0; while (i < k.length - 2 && k[i + 1][0] <= s) i++; const a = k[i], b = k[i + 1] || a, u = b[0] > a[0] ? Math.min(1, Math.max(0, (s - a[0]) / (b[0] - a[0]))) : 0; return a.slice(1).map((v, n) => v + (b[n + 1] - v) * u); };
function toRest(rig, clip, w) { for (const n in rig.bones) { const r = rig.bones[n]; if (!clip.bones[n]) r.b.quaternion.slerp(r.rest, w); if (!clip.shift?.[n] && n !== 'body') r.b.position.lerp(r.at, w); } }
export class Actor {
  constructor(T, gltf, map) { this.T = T; this.root = new T.Group(); this.root.add(gltf.scene); this.rig = bind(T, gltf.scene, map); this.lids = gltf.asset.extras?.lids; this.stack = []; this.rootBone = gltf.scene.getObjectByName('root') || null; this.hold(); this.mood = null; this.moodW = 0; this.moodTo = 0; this.onend = null; }
  play(clip, { fade = .35, from = 0 } = {}) { const old = this.stack.at(-1), t = old && old.c.stride && clip.stride ? (old.t / old.c.seconds % 1) * clip.seconds : from; if (!old) fade = 0; this.stack.push({ c: clip, t, w: fade ? 0 : 1, fade }); if (this.stack.length > 3) this.stack.shift(); return this; }
  face(clip, weight = 1) { if (clip) { this.mood = clip; this.moodT = 0; } this.moodTo = clip ? weight : 0; return this; }
  hold() { if (this.rootBone) { this.rootBone.position.set(0, 0, 0); this.rootBone.quaternion.identity(); } }
  update(dt) {
    this.hold();
    const { rig, stack, root } = this; if (!stack.length) return; let v = 0, top = stack.at(-1), step = null; rig.reset();
    const gaits = stack.filter(s => s.c.stride); let cyc = 0, sum = 0; for (const s of gaits) { cyc += s.w / s.c.seconds; sum += s.w; }
    stack.forEach((s, i) => { s.w = s.fade ? Math.min(1, s.w + dt / s.fade) : 1; const before = s.t, w = i ? ease(s.w) : 1; s.t += s.c.stride && gaits.length > 1 && sum ? dt * s.c.seconds * cyc / sum : dt; if (!s.c.loop && s.t >= s.c.seconds) { if (!s.done && s === top) { s.done = true; s.ended = true; } s.t = s.c.seconds; }
      if (i) toRest(rig, s.c, w); play(rig, s.c, s.t, w); const sp = s.c.stride ? s.c.stride * rig.high / s.c.seconds : 0; v = v * (1 - w) + sp * w; if (s === top && s.c.travel) { const a = key(s.c.travel, before), b = key(s.c.travel, s.t); step = [b[0] - a[0], b[1] - a[1], b[2] - a[2], a[2]]; } });
    while (stack.length > 1 && stack.at(-1).w >= 1) stack.shift();
    if (step) { const [x, z, y, y0] = step, h = root.rotation.y - y0, H = rig.high; root.position.x += (Math.cos(h) * x + Math.sin(h) * z) * H; root.position.z += (-Math.sin(h) * x + Math.cos(h) * z) * H; root.rotation.y += y; } else { root.position.x += Math.sin(root.rotation.y) * v * dt; root.position.z += Math.cos(root.rotation.y) * v * dt; }
    this.moodW += Math.sign(this.moodTo - this.moodW) * Math.min(Math.abs(this.moodTo - this.moodW), dt / .35); if (this.mood && this.moodW > 0) { this.moodT += dt; play2(rig, this.mood, this.moodT, ease(this.moodW)); }
    if (top.ended) { top.ended = false; this.onend?.(top.c); }
  }
}
export function inPlace(clip) { const c = clip.clone(); c.tracks = c.tracks.filter(t => !/^root\./.test(t.name)); return c; }
// a face has no body track: play it without touching the body
function play2(rig, clip, t, w) { const b = rig.bones.body; rig.bones.body = null; play({ ...rig, bones: Object.fromEntries(Object.entries(rig.bones).filter(e => e[1])) }, clip, t, w); rig.bones.body = b; }
// the clips in animals/ were made for the first models. Their eyelids turned another way, and the horse's tail stood up at rest
export function oldClip(clip, lids, id) {
  const c = { ...clip, bones: { ...clip.bones } }, q = lids || {};
  for (const s of 'lr') { const n = 'lid_' + s, k = c.bones[n]; if (k && q[n]) { const [x, y, z] = q[n].axis; c.bones[n] = k.map(([t, a, b]) => { const u = Math.min(1, Math.max(Math.abs(a), Math.abs(b)) / .55) * q[n].close; return [t, x * u, y * u, z * u]; }); } }
  if (id === 'horse') for (const n of ['tail', 'tail_2', 'tail_3', 'tail_tip']) delete c.bones[n]; return c;
}
