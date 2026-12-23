/*
 * 3D virtual teacher for the lesson preview box (M2-K05).
 * A cartoon teacher with wavy hair and a blue shirt, built from simple Three.js
 * shapes with a hologram shader.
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
  skin: 0xb0703f, hair: 0x261e24, shirt: 0x4a8df0, collar: 0x6ba6fb, button: 0xdbe9ff, accent: 0x22d3ee,
  eye: 0x24130c, white: 0xffffff, mouth: 0x5e2028, lips: 0xa85a4c, mark: 0xf5c518, pen: 0x1f2a6b, cap: 0xe04444,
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

/* Soft two-light shading, a cyan rim and moving scan lines. uFront paints the shirt front. */
const FRAGMENT = `
  uniform vec3 uColor; uniform vec3 uSkin; uniform vec3 uButton; uniform vec3 uAccent; uniform float uTime; uniform float uFront; uniform float uRim; uniform float uHair;
  varying vec3 vNormalV; varying vec3 vViewPos; varying vec3 vLocal; varying float vWorldY;
  void main() {
    vec3 n = normalize(vNormalV);
    vec3 v = normalize(-vViewPos);
    vec3 base = uColor;
    if (uFront > 0.5 && vLocal.z > 0.0) {
      float x = vLocal.x;
      float y = vLocal.y;
      if (abs(x) < (y - 0.86) * 0.42) base = uSkin;                                  // open collar
      else if (y < 0.88 && abs(x + 0.026) < 0.0025) base = uColor * 0.62;             // button strip edge
      if (y < 0.84 && length(vec2(x, mod(y, 0.16) - 0.08)) < 0.0125) base = uButton;  // buttons
      vec2 pocket = abs(vec2(x - 0.135, y - 0.62)) - vec2(0.062, 0.085);              // chest pocket
      float edge = max(pocket.x, pocket.y);
      if (edge < 0.0 && edge > -0.005) base = uColor * 0.6;
      if (edge < 0.0 && y > 0.683 && y < 0.688) base = uColor * 0.7;
    }
    if (uHair > 0.5) {                                                                // fine strands
      vec3 p = vLocal * 14.0;
      base *= 0.82 + 0.5 * pow(0.5 + 0.5 * sin(p.y * 9.0 + sin(p.x * 1.6 + p.z) * 3.2), 3.0);
    }
    float key = max(dot(n, normalize(vec3(0.5, 0.7, 0.8))), 0.0);
    float fill = max(dot(n, normalize(vec3(-0.8, 0.1, 0.5))), 0.0);
    vec3 color = base * (0.42 + 0.68 * key + 0.24 * fill);
    float rim = pow(1.0 - max(dot(n, v), 0.0), 2.6);
    color += uAccent * rim * uRim;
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

  function material(color, front = false) {
    const id = `${color}:${front}`;
    if (!materials.has(id)) {
      materials.set(id, new THREE.ShaderMaterial({
        vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true,
        uniforms: {
          uColor: { value: new THREE.Color(color) }, uSkin: { value: new THREE.Color(COLORS.skin) },
          uButton: { value: new THREE.Color(COLORS.button) },
          uAccent: { value: new THREE.Color(COLORS.accent) }, uTime: time, uFront: { value: front ? 1 : 0 },
          uRim: { value: color === COLORS.hair ? 0.2 : color === COLORS.skin ? 0.42 : 0.7 },
          uHair: { value: color === COLORS.hair ? 1 : 0 },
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
  const outline = [[0.27, 0], [0.268, 0.18], [0.264, 0.36], [0.28, 0.56], [0.31, 0.74], [0.322, 0.86],
    [0.292, 0.95], [0.2, 1.01], [0.1, 1.045], [0.0, 1.05]];
  const torso = new THREE.Mesh(
    new THREE.LatheGeometry(outline.map(([r, y]) => new THREE.Vector2(r, y)), 40), material(COLORS.shirt, true));
  torso.scale.z = 0.62;
  body.add(torso);

  /* Shirt collar: a band around the neck and two folded points */
  const band = add(body, new THREE.CylinderGeometry(0.098, 0.135, 0.085, 32, 1, true, 0.55, Math.PI * 2 - 1.1), COLORS.collar, [0, 1.045, -0.004]);
  band.material = band.material.clone();
  band.material.uniforms.uTime = time;
  band.material.side = THREE.DoubleSide;
  for (const side of [-1, 1]) {
    const point = new THREE.Shape();
    point.moveTo(0, 0);
    point.lineTo(side * 0.085, 0.035);
    point.lineTo(side * 0.098, -0.045);
    point.lineTo(side * 0.03, -0.125);
    point.closePath();
    const flap = add(body, new THREE.ExtrudeGeometry(point, { depth: 0.008, bevelEnabled: true, bevelSize: 0.004, bevelThickness: 0.004, bevelSegments: 2 }),
      COLORS.collar, [side * 0.028, 1.04, 0.142]);
    flap.rotation.set(-0.5, side * 0.42, 0);
  }
  /* Pen in the chest pocket */
  const pen = add(body, new THREE.CapsuleGeometry(0.0055, 0.1, 4, 8), COLORS.pen, [0.168, 0.68, 0.172]);
  pen.rotation.set(-0.12, 0, -0.08);
  add(body, new THREE.CapsuleGeometry(0.0065, 0.014, 4, 8), COLORS.cap, [0.1725, 0.737, 0.166]);

  /* ---- Head ---- */
  const head = new THREE.Group();
  head.position.set(0, 1.1, 0);
  body.add(head);
  add(body, new THREE.CylinderGeometry(0.076, 0.09, 0.2, 24), COLORS.skin, [0, 1.07, 0]);
  const skull = sphere(0.2, 40);
  const pos = skull.attributes.position;
  for (let i = 0; i < pos.count; i++) {           // narrow the jaw below the eyes
    const y = pos.getY(i);
    if (y < 0) { const k = 1 + y * 0.72; pos.setX(i, pos.getX(i) * k); pos.setZ(i, pos.getZ(i) * (1 + y * 0.4)); }
  }
  skull.computeVertexNormals();
  add(head, skull, COLORS.skin, [0, 0.23, 0], [0.92, 1.14, 0.96]);
  for (const side of [-1, 1]) {
    add(head, sphere(0.038, 14), COLORS.skin, [side * 0.186, 0.215, -0.005], [0.55, 1.2, 0.85]);
  }

  /* Hair: short sides and back, and a thick wavy top. The waves are pushed into a sphere. */
  function wavy(radius, depth, seed, segments = 26) {
    const shape = sphere(radius, segments);
    const at = shape.attributes.position;
    for (let i = 0; i < at.count; i++) {
      const [x, y, z] = [at.getX(i) / radius, at.getY(i) / radius, at.getZ(i) / radius];
      const swirl = Math.sin(x * 3 + z * 2.5 + seed) * 1.5;
      const wave = Math.sin(y * 6 + x * 8 + swirl) * 0.7 + Math.sin(z * 7 - x * 5 + swirl) * 0.3;
      const k = 1 + depth * wave;
      at.setXYZ(i, at.getX(i) * k, at.getY(i) * k, at.getZ(i) * k);
    }
    shape.computeVertexNormals();
    return shape;
  }
  add(head, sphere(0.2, 32), COLORS.hair, [0, 0.262, -0.035], [0.955, 1.03, 0.93]);                  // sides
  add(head, wavy(0.1, 0.06, 2), COLORS.hair, [0, 0.085, -0.115], [1.35, 0.95, 0.62]);                // nape
  add(head, wavy(0.2, 0.05, 0, 56), COLORS.hair, [0.004, 0.415, -0.015], [1.1, 0.64, 1.04]);         // top
  /* Thick locks swept up and to the side: [x, y, z, size, turn] */
  const locks = [[-0.165, 0.395, 0.085, 0.062, 1.0], [-0.115, 0.4, 0.14, 0.064, 0.75], [-0.045, 0.405, 0.17, 0.064, 0.45],
    [0.035, 0.41, 0.175, 0.064, 0.2], [0.105, 0.405, 0.148, 0.064, -0.35], [0.165, 0.395, 0.09, 0.062, -0.8],
    [-0.09, 0.475, 0.105, 0.07, 0.6], [0.0, 0.49, 0.115, 0.074, 0.25], [0.095, 0.48, 0.1, 0.07, -0.3]];
  locks.forEach(([x, y, z, size, turn], i) => {
    const lock = add(head, wavy(size, 0.045, i * 1.7), COLORS.hair, [x, y, z], [1.35, 0.72, 0.8]);
    lock.rotation.z = turn;
  });
  /* Two loose strands on the forehead */
  for (const [x, y, turn] of [[-0.08, 0.352, 2.2], [0.03, 0.356, 0.3]]) {
    const strand = add(head, new THREE.TorusGeometry(0.026, 0.0055, 8, 18, 2.6), COLORS.hair, [x, y, 0.178]);
    strand.rotation.z = turn;
  }

  const eyes = [];
  const brows = [];
  for (const side of [-1, 1]) {
    const eye = new THREE.Group();
    eye.position.set(side * 0.072, 0.232, 0.17);
    eye.scale.set(1.2, 1.2, 1);
    add(eye, sphere(0.026, 18), COLORS.white, [0, 0, 0], [1.25, 0.72, 0.5]);
    add(eye, sphere(0.0165, 16), COLORS.eye, [0, 0, 0.009], [1, 1, 0.5]);
    add(eye, sphere(0.0045, 8), COLORS.white, [0.006, 0.006, 0.018]);
    const lid = add(eye, new THREE.TorusGeometry(0.031, 0.0036, 6, 18, 2.2), COLORS.hair, [0, -0.0095, 0.0085]);   // lashes
    lid.rotation.z = (Math.PI - 2.2) / 2;
    head.add(eye);
    eyes.push(eye);
    const brow = add(head, new THREE.CapsuleGeometry(0.0085, 0.06, 4, 10), COLORS.hair, [side * 0.074, 0.295, 0.178], [1, 1, 0.6]);
    brow.rotation.z = Math.PI / 2 + side * 0.06;
    brows.push(brow);
    /* Moustache half */
    const half = add(head, new THREE.CapsuleGeometry(0.0085, 0.04, 4, 10), COLORS.hair, [side * 0.029, 0.139, 0.176], [1, 1, 0.55]);
    half.rotation.set(0, side * 0.2, Math.PI / 2 - side * 0.1);
  }
  add(head, sphere(0.023, 16), COLORS.skin, [0, 0.181, 0.187], [1.0, 0.95, 0.85]);                  // nose tip
  add(head, new THREE.CapsuleGeometry(0.0125, 0.05, 4, 10), COLORS.skin, [0, 0.213, 0.1795]);          // nose bridge
  const mark = add(head, new THREE.CapsuleGeometry(0.0042, 0.012, 4, 8), COLORS.mark, [0, 0.322, 0.184], [1.2, 1.2, 0.5]);
  mark.rotation.z = Math.PI / 2;
  const lips = add(head, sphere(0.04, 18), COLORS.lips, [0, 0.105, 0.157], [1, 0.3, 0.42]);
  const mouth = add(head, sphere(0.032, 18), COLORS.mouth, [0, 0.105, 0.167], [1, 0.05, 0.4]);
  const smile = add(head, new THREE.TorusGeometry(0.066, 0.0068, 8, 24, 1.35), COLORS.lips, [0, 0.168, 0.166]);
  smile.rotation.z = Math.PI * 1.5 - 0.675;
  smile.rotation.x = 0.12;

  /* ---- Arms: shoulder -> elbow -> hand ---- */
  function arm(side) {
    const shoulder = new THREE.Group();
    shoulder.position.set(side * 0.3, 0.88, 0);
    body.add(shoulder);
    add(shoulder, sphere(0.082, 18), COLORS.shirt);
    add(shoulder, new THREE.CylinderGeometry(0.08, 0.088, 0.2, 24), COLORS.shirt, [0, -0.1, 0]);        // short sleeve
    add(shoulder, new THREE.TorusGeometry(0.0865, 0.0045, 8, 28), COLORS.collar, [0, -0.19, 0]).rotation.x = Math.PI / 2;
    add(shoulder, new THREE.CapsuleGeometry(0.052, 0.22, 6, 16), COLORS.skin, [0, -0.19, 0]);
    const elbow = new THREE.Group();
    elbow.position.y = -0.32;
    shoulder.add(elbow);
    add(elbow, new THREE.CylinderGeometry(0.05, 0.034, 0.27, 20), COLORS.skin, [0, -0.135, 0]);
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
    for (const eye of eyes) eye.scale.y = 1.2 * Math.min(1, lid);
    const lift = state === "listening" ? 0.012 : speaking ? Math.max(0, Math.sin(t * 1.1)) * 0.008 : 0;
    for (const brow of brows) brow.position.y = 0.295 + lift;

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
