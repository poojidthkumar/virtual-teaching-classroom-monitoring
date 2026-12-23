/*
 * 3D virtual teacher for the lesson preview box (M2-K05).
 * A stylised teacher built from simple Three.js shapes with a hologram shader.
 *
 *   const teacher = createTeacher(canvas, { reducedMotion });
 *   teacher.setState("idle" | "speaking" | "listening");
 *   teacher.setHologram(true);   // only the teacher, on pure black, for the hologram fan
 *
 * Kept light for lab PCs: no shadows or textures, at most 30 frames a second, and
 * no drawing while the canvas is not visible. If drawing is slow, the resolution
 * drops first and then the frame rate, so the rest of the page stays quick.
 */
import * as THREE from "./vendor/three.learnx.min.js";

const COLORS = {
  skin: 0xd99a6c, hair: 0x2a2035, blazer: 0x4f52d8, shirt: 0xf4f7ff, accent: 0x22d3ee,
  frame: 0x1b1f3a, eye: 0x17142a, white: 0xffffff, mouth: 0x7a2b3a, lips: 0xb8595a,
};

const VERTEX = `
  varying vec3 vNormalV; varying vec3 vViewPos; varying vec3 vLocal; varying float vWorldY;
  void main() {
    vLocal = position;
    vec4 world = modelMatrix * vec4(position, 1.0);
    vWorldY = world.y;
    vec4 view = viewMatrix * world;
    vViewPos = view.xyz;
    vNormalV = normalize(normalMatrix * normal);
    gl_Position = projectionMatrix * view;
  }`;

/* Soft two-light shading, a cyan rim and moving scan lines. uSuit paints the blazer front. */
const FRAGMENT = `
  uniform vec3 uColor; uniform vec3 uShirt; uniform vec3 uAccent; uniform float uTime; uniform float uSuit;
  varying vec3 vNormalV; varying vec3 vViewPos; varying vec3 vLocal; varying float vWorldY;
  void main() {
    vec3 n = normalize(vNormalV);
    vec3 v = normalize(-vViewPos);
    vec3 base = uColor;
    if (uSuit > 0.5 && vLocal.z > 0.0) {
      float x = abs(vLocal.x);
      float open = (vLocal.y - 0.62) * 0.36;               // the V of the blazer
      if (x < open) base = uShirt;
      else if (x < open + 0.035 && vLocal.y > 0.62) base = uColor * 0.62;   // lapel edge
      if (vLocal.y < 0.6 && length(vec2(x, mod(vLocal.y, 0.13) - 0.06)) < 0.017) base = uAccent;   // buttons
    }
    float key = max(dot(n, normalize(vec3(0.5, 0.7, 0.8))), 0.0);
    float fill = max(dot(n, normalize(vec3(-0.8, 0.1, 0.5))), 0.0);
    vec3 color = base * (0.42 + 0.68 * key + 0.24 * fill);
    float rim = pow(1.0 - max(dot(n, v), 0.0), 2.6);
    color += uAccent * rim * 0.75;
    float scan = 0.94 + 0.06 * sin(vWorldY * 150.0 - uTime * 5.0);
    float sweep = smoothstep(0.06, 0.0, abs(fract(vWorldY * 0.4 - uTime * 0.11) - 0.5) );
    color = color * scan + uAccent * sweep * 0.10;
    gl_FragColor = vec4(color, smoothstep(0.02, 0.42, vWorldY));   // fades into the light beam
    #include <colorspace_fragment>
  }`;

export function createTeacher(canvas, { reducedMotion = false } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "low-power" });
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 30);
  const time = { value: 0 };
  const materials = new Map();

  function material(color, suit = false) {
    const id = `${color}:${suit}`;
    if (!materials.has(id)) {
      materials.set(id, new THREE.ShaderMaterial({
        vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true,
        uniforms: {
          uColor: { value: new THREE.Color(color) }, uShirt: { value: new THREE.Color(COLORS.shirt) },
          uAccent: { value: new THREE.Color(COLORS.accent) }, uTime: time, uSuit: { value: suit ? 1 : 0 },
        },
      }));
    }
    return materials.get(id);
  }

  function add(parent, geometry, color, [x, y, z] = [0, 0, 0], [sx, sy, sz] = [1, 1, 1]) {
    const mesh = new THREE.Mesh(geometry, material(color));
    mesh.position.set(x, y, z);
    mesh.scale.set(sx, sy, sz);
    parent.add(mesh);
    return mesh;
  }
  const sphere = (r, seg = 24) => new THREE.SphereGeometry(r, seg, Math.round(seg * 0.75));

  /* ---- Body ---- */
  const body = new THREE.Group();
  scene.add(body);
  const outline = [[0.27, 0], [0.265, 0.18], [0.245, 0.36], [0.262, 0.56], [0.3, 0.74], [0.312, 0.86],
    [0.285, 0.95], [0.2, 1.01], [0.1, 1.045], [0.0, 1.05]];
  const torso = new THREE.Mesh(
    new THREE.LatheGeometry(outline.map(([r, y]) => new THREE.Vector2(r, y)), 40), material(COLORS.blazer, true));
  torso.scale.z = 0.62;
  body.add(torso);

  /* ---- Head ---- */
  const head = new THREE.Group();
  head.position.set(0, 1.1, 0);
  body.add(head);
  add(body, new THREE.CylinderGeometry(0.07, 0.085, 0.2, 20), COLORS.skin, [0, 1.07, 0]);
  const skull = sphere(0.2, 40);
  const pos = skull.attributes.position;
  for (let i = 0; i < pos.count; i++) {           // narrow the jaw below the eyes
    const y = pos.getY(i);
    if (y < 0) { const k = 1 + y * 1.15; pos.setX(i, pos.getX(i) * k); pos.setZ(i, pos.getZ(i) * (1 + y * 0.45)); }
  }
  skull.computeVertexNormals();
  add(head, skull, COLORS.skin, [0, 0.23, 0], [0.92, 1.14, 0.96]);
  for (const side of [-1, 1]) {
    add(head, sphere(0.036, 14), COLORS.skin, [side * 0.183, 0.215, -0.005], [0.55, 1.15, 0.85]);
    add(head, sphere(0.012, 10), COLORS.accent, [side * 0.193, 0.165, 0.005]);     // earring
  }
  /* Hair: a cap tilted back, side parts and a bun */
  const cap = new THREE.Mesh(new THREE.SphereGeometry(0.213, 36, 20, 0, Math.PI * 2, 0, Math.PI * 0.53), material(COLORS.hair));
  cap.position.set(0, 0.25, -0.018);
  cap.scale.set(0.97, 1.12, 1.0);
  cap.rotation.x = -0.52;
  head.add(cap);
  add(head, sphere(0.2, 28), COLORS.hair, [0, 0.2, -0.055], [0.93, 1.02, 0.86]);
  add(head, sphere(0.088, 24), COLORS.hair, [0, 0.47, -0.1], [1.05, 0.92, 1]);
  const fringe = add(head, sphere(0.12, 22), COLORS.hair, [-0.055, 0.395, 0.098], [1.1, 0.42, 0.62]);
  fringe.rotation.z = 0.36;

  const eyes = [];
  const brows = [];
  for (const side of [-1, 1]) {
    const eye = new THREE.Group();
    eye.position.set(side * 0.07, 0.235, 0.172);
    add(eye, sphere(0.027, 18), COLORS.white, [0, 0, 0], [1.15, 0.85, 0.5]);
    add(eye, sphere(0.0165, 16), COLORS.eye, [0, 0, 0.009], [1, 1, 0.5]);
    add(eye, sphere(0.005, 8), COLORS.white, [0.006, 0.007, 0.018]);
    head.add(eye);
    eyes.push(eye);
    const rim = add(head, new THREE.TorusGeometry(0.05, 0.0055, 8, 28), COLORS.frame, [side * 0.072, 0.232, 0.193]);
    rim.rotation.y = side * 0.2;
    const brow = add(head, new THREE.CapsuleGeometry(0.0065, 0.05, 4, 8), COLORS.hair, [side * 0.072, 0.302, 0.182]);
    brow.rotation.z = Math.PI / 2 - side * 0.03;
    brows.push(brow);
  }
  const bridge = add(head, new THREE.CapsuleGeometry(0.005, 0.03, 4, 8), COLORS.frame, [0, 0.238, 0.203]);
  bridge.rotation.z = Math.PI / 2;
  add(head, sphere(0.021, 14), COLORS.skin, [0, 0.18, 0.192], [0.8, 1.2, 0.8]);     // nose
  const lips = add(head, sphere(0.04, 18), COLORS.lips, [0, 0.112, 0.158], [1, 0.3, 0.42]);
  const mouth = add(head, sphere(0.032, 18), COLORS.mouth, [0, 0.112, 0.168], [1, 0.05, 0.4]);

  const smile = add(head, new THREE.TorusGeometry(0.062, 0.0065, 8, 24, 1.5), COLORS.lips, [0, 0.168, 0.158]);
  smile.rotation.z = Math.PI * 1.5 - 0.75;
  smile.rotation.x = 0.12;

  /* ---- Arms: shoulder -> elbow -> hand ---- */
  function arm(side) {
    const shoulder = new THREE.Group();
    shoulder.position.set(side * 0.285, 0.88, 0);
    body.add(shoulder);
    add(shoulder, sphere(0.078, 18), COLORS.blazer);
    add(shoulder, new THREE.CapsuleGeometry(0.062, 0.23, 6, 16), COLORS.blazer, [0, -0.155, 0]);
    const elbow = new THREE.Group();
    elbow.position.y = -0.32;
    shoulder.add(elbow);
    add(elbow, new THREE.CapsuleGeometry(0.053, 0.2, 6, 16), COLORS.blazer, [0, -0.115, 0]);
    add(elbow, new THREE.CylinderGeometry(0.05, 0.05, 0.03, 18), COLORS.shirt, [0, -0.255, 0]);
    const hand = new THREE.Group();
    hand.position.y = -0.3;
    elbow.add(hand);
    add(hand, sphere(0.047, 16), COLORS.skin, [0, -0.005, 0], [0.95, 1.1, 0.55]);
    for (let f = 0; f < 4; f++) {
      const finger = add(hand, new THREE.CapsuleGeometry(0.0105, 0.05, 4, 8), COLORS.skin, [(f - 1.5) * 0.022, -0.068, 0]);
      finger.rotation.z = (f - 1.5) * 0.1;
    }
    const thumb = add(hand, new THREE.CapsuleGeometry(0.012, 0.036, 4, 8), COLORS.skin, [-side * 0.05, -0.02, 0.01]);
    thumb.rotation.z = -side * 0.75;
    return { side, shoulder, elbow, hand };
  }
  const right = arm(-1);   // the teacher's right arm, on the left of the picture
  const left = arm(1);

  /* Poses: [shoulder x, shoulder z (outwards), elbow x, elbow z, hand z] for each arm */
  const REST = { r: [-0.12, 0.13, -0.3, 0, 0], l: [-0.12, 0.13, -0.3, 0, 0] };
  const GESTURES = [
    { r: [-0.45, 0.2, -1.55, -0.25, 0.1], l: [-0.45, 0.2, -1.45, -0.2, 0.1] },   // both hands open
    { r: [-0.5, 0.42, -2.05, 0.2, 0], l: [-0.2, 0.14, -0.7, 0, 0] },            // right hand raised
    { r: [-0.25, 0.14, -0.9, -0.1, 0], l: [-0.6, 0.45, -1.25, 0.3, -0.2] },     // shows the slide
    { r: [-0.55, 0.05, -1.5, -0.55, 0], l: [-0.55, 0.05, -1.4, -0.55, 0] },     // hands together
  ];
  const LISTENING = { r: [-0.55, 0.05, -1.35, -0.6, 0], l: [-0.55, 0.34, -2.35, -0.3, 0] };

  function applyArm(a, pose, k) {
    const to = (obj, axis, value) => { obj.rotation[axis] += (value - obj.rotation[axis]) * k; };
    to(a.shoulder, "x", pose[0]);
    to(a.shoulder, "z", a.side * pose[1]);
    to(a.elbow, "x", pose[2]);
    to(a.elbow, "z", a.side * pose[3]);
    to(a.hand, "z", a.side * pose[4]);
  }

  /* ---- Projector base, beam and dust, hidden in hologram mode ---- */
  const stage = new THREE.Group();
  scene.add(stage);
  const glow = (color, opacity) => new THREE.MeshBasicMaterial({
    color, opacity, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
  });
  const rings = [[0.5, 0.515, 0.9], [0.4, 0.404, 0.5], [0.58, 0.584, 0.35]].map(([inner, outer, opacity]) => {
    const ring = new THREE.Mesh(new THREE.RingGeometry(inner, outer, 72), glow(COLORS.accent, opacity));
    ring.rotation.x = -Math.PI / 2;
    stage.add(ring);
    return ring;
  });
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.78, 0.45, 1.5, 48, 1, true), new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    uniforms: { uAccent: { value: new THREE.Color(COLORS.accent) } },
    vertexShader: "varying float h; void main(){ h = uv.y; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }",
    fragmentShader: "uniform vec3 uAccent; varying float h; void main(){ gl_FragColor = vec4(uAccent, 0.16 * pow(1.0 - h, 2.2)); }",
  }));
  beam.position.y = 0.75;
  beam.renderOrder = -1;
  stage.add(beam);
  const dustGeometry = new THREE.BufferGeometry();
  const dustPoints = [];
  for (let i = 0; i < 70; i++) {
    const angle = i * 2.4;
    const radius = 0.42 + 0.4 * ((i * 0.618) % 1);
    dustPoints.push(Math.cos(angle) * radius, ((i * 0.377) % 1) * 1.7, Math.sin(angle) * radius);
  }
  dustGeometry.setAttribute("position", new THREE.Float32BufferAttribute(dustPoints, 3));
  const dust = new THREE.Points(dustGeometry, new THREE.PointsMaterial({
    color: 0x8be9ff, size: 0.012, transparent: true, opacity: 0.6, blending: THREE.AdditiveBlending, depthWrite: false,
  }));
  stage.add(dust);

  /* ---- State and drawing ---- */
  let state = "idle";
  let gesture = 0;
  let hologram = false;
  let visible = true;
  let frame = 0;
  let last = 0;
  let pixelRatio = Math.min(window.devicePixelRatio || 1, 1.5);
  let slowFrames = 0;
  let frameGap = 1000 / 30;     // milliseconds between two pictures
  let nextBlink = 2.5;
  let mouthOpen = 0;

  function resize() {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    if (!width || !height) return;
    renderer.setPixelRatio(pixelRatio);
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    // The whole figure stays in view on wide and on tall screens.
    const distance = Math.max(3.55, 2.75 / camera.aspect);
    // On a wide preview the teacher stands left of centre and the slide is on the right.
    const shift = !hologram && camera.aspect > 1.35 ? 0.24 * camera.aspect : 0;
    camera.position.set(shift, 1.02, distance);
    camera.lookAt(shift, 0.86, 0);
    camera.updateProjectionMatrix();
  }

  function pose(t, k) {
    const speaking = state === "speaking";
    const target = state === "listening" ? LISTENING : speaking ? GESTURES[gesture % GESTURES.length] : REST;
    applyArm(right, target.r, k);
    applyArm(left, target.l, k);
    if (speaking) {
      right.elbow.rotation.x += Math.sin(t * 2.3) * 0.006;
      left.elbow.rotation.x += Math.sin(t * 1.9 + 1) * 0.006;
    }
    const breathe = Math.sin(t * 1.5);
    torso.scale.x = 1 + breathe * 0.006;
    body.position.y = breathe * 0.004;
    body.rotation.y = Math.sin(t * 0.45) * 0.05;
    const tilt = state === "listening" ? 0.13 : Math.sin(t * 0.7) * 0.02;
    const nod = speaking ? Math.sin(t * 2.6) * 0.03 : Math.sin(t * 0.9) * 0.012;
    head.rotation.z += (tilt - head.rotation.z) * k;
    head.rotation.x += (nod - head.rotation.x) * k;
    head.rotation.y += ((speaking ? Math.sin(t * 0.8) * 0.16 : Math.sin(t * 0.4) * 0.07) - head.rotation.y) * k;

    // The mouth follows a speech-like rhythm. Real lip sync is Module 3 (M3-G04).
    const talk = speaking ? Math.max(0, 0.45 + 0.4 * Math.sin(t * 13) + 0.25 * Math.sin(t * 7.3 + 1)) : 0;
    mouthOpen += (talk - mouthOpen) * Math.min(1, k * 4);
    mouth.scale.y = 0.05 + mouthOpen * 0.5;
    mouth.scale.x = 1 - mouthOpen * 0.18;
    lips.scale.y = 0.3 + mouthOpen * 0.42;
    const closed = mouthOpen < 0.06 && !speaking;      // a smile while not talking
    smile.visible = closed;
    lips.visible = mouth.visible = !closed;

    if (t > nextBlink + 0.16) nextBlink = t + 2.4 + (Math.sin(t * 9) + 1) * 1.4;
    const lid = t > nextBlink ? Math.max(0.1, Math.abs((t - nextBlink) / 0.08 - 1)) : 1;
    for (const eye of eyes) eye.scale.y = Math.min(1, lid);
    const lift = state === "listening" ? 0.012 : speaking ? Math.max(0, Math.sin(t * 1.1)) * 0.008 : 0;
    for (const brow of brows) brow.position.y = 0.302 + lift;

    rings[0].scale.setScalar(1 + Math.sin(t * 2) * 0.012);
    dust.rotation.y = t * 0.06;
    time.value = t;
  }

  function draw(now) {
    frame = 0;
    if (!visible) return;
    const delta = last ? now - last : frameGap;
    if (last && delta < frameGap - 4) { schedule(); return; }
    last = now;
    const begun = performance.now();
    pose(now / 1000, 1 - Math.exp(-Math.min(delta, 100) / 220));
    renderer.render(scene, camera);
    // Slow computer: late pictures, or pictures that keep the processor busy.
    const busy = performance.now() - begun;
    const slow = busy > 22 || (delta > frameGap * 1.6 && delta < 1000);
    slowFrames = slow ? slowFrames + 1 : Math.max(0, slowFrames - 0.5);
    if (slowFrames > 6) {
      slowFrames = 0;
      if (pixelRatio > 0.6) { pixelRatio *= 0.7; resize(); } else frameGap = Math.min(125, frameGap * 1.5);
    }
    schedule();
  }
  function schedule() {
    if (!frame && visible && !reducedMotion) frame = requestAnimationFrame(draw);
  }
  /* One still picture, used when the system asks for reduced motion. */
  function still() {
    pose(1, 1);
    renderer.render(scene, camera);
  }
  function refresh() {
    resize();
    if (reducedMotion) still(); else schedule();
  }

  let onScreen = true;
  function updateVisibility() {
    visible = onScreen && !document.hidden;
    last = 0;
    schedule();
  }
  const sizeWatch = new ResizeObserver(refresh);
  sizeWatch.observe(canvas);
  const screenWatch = new IntersectionObserver(([entry]) => { onScreen = entry.isIntersecting; updateVisibility(); });
  screenWatch.observe(canvas);
  document.addEventListener("visibilitychange", updateVisibility);

  pose(1, 1);
  refresh();

  return {
    setState(next) { state = next; if (reducedMotion) still(); },
    nextGesture() { gesture += 1; if (reducedMotion) still(); },
    setHologram(on) { hologram = on; stage.visible = !on; refresh(); },
    get quality() { return { pixelRatio, framesPerSecond: Math.round(1000 / frameGap) }; },
  };
}
