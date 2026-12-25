/*
 * 3D virtual teacher for the lesson preview box (M2-K05).
 * Three teachers built from simple Three.js shapes: a man, a woman and the man as a
 * figure of light ("hologram"). They share the same movements. A fourth, "photo", is a
 * still photo shown as a 3D hologram (photo-teacher.js).
 *
 *   const teacher = createTeacher(canvas, { reducedMotion });
 *   teacher.setState("idle" | "speaking" | "listening");
 *   teacher.say(sentence, char, { speed, voice });   // moves the lips and picks a gesture
 *   teacher.setCharacter("hologram" | "male" | "female" | "photo");
 *   teacher.setHologram(true);   // only the teacher, on pure black, for the hologram fan
 *
 * Kept light for lab PCs: no shadows or textures, at most 30 frames a second, and
 * no drawing while the canvas is not visible. If drawing is slow, the resolution
 * drops first and then the frame rate, so the rest of the page stays quick.
 */
import * as THREE from "./vendor/three.learnx.min.js";
import { gestureFor, mouthAt, REST_MOUTH } from "./speech.js";
import { buildPhotoTeacher } from "./photo-teacher.js";

const COLORS = {
  skin: 0xb0703f, hair: 0x261e24, shirt: 0x4a8df0, collar: 0x6ba6fb, button: 0xdbe9ff, accent: 0x22d3ee,
  eye: 0x1a0d08, iris: 0x5b331d, white: 0xffffff, mouth: 0x5e2028, lips: 0xa85a4c, mark: 0xf5c518, pen: 0x1f2a6b, cap: 0xe04444,
  kurta: 0xd6457f, scarf: 0xffb547, gold: 0xf2c14e, rose: 0xc9505f, bindi: 0xc81e3a,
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

const THIN = new Set([COLORS.collar, COLORS.lips, COLORS.rose, COLORS.mouth]);

/* Soft two-light shading, a cyan rim and moving scan lines. uFront paints the shirt front. */
const FRAGMENT = `
  uniform vec3 uColor; uniform vec3 uSkin; uniform vec3 uButton; uniform vec3 uAccent; uniform float uTime; uniform float uFront; uniform float uRim; uniform float uHair;
  uniform float uGloss; uniform float uCloth; uniform float uInside; uniform vec2 uGap; uniform float uReveal; uniform vec3 uScarf; uniform float uLight;
  varying vec3 vNormalV; varying vec3 vViewPos; varying vec3 vLocal; varying float vWorldY;
  void main() {
    vec3 n = normalize(vNormalV);
    vec3 v = normalize(-vViewPos);
    if (dot(n, v) < 0.0) n = -n;
    vec3 base = uColor;
    if (vWorldY > uReveal) discard;                                                   // still being projected
    if (uFront > 1.5) {                                                               // kurta: neckline, trim and scarf
      float x = vLocal.x;
      float y = vLocal.y;
      float neck = length(vec2(x * 1.35, y - 1.03));
      if (vLocal.z > 0.0) {
        if (neck < 0.15) base = uSkin;
        else if (neck < 0.172) base = uButton;
        else if (abs(x) < 0.03 && y > 0.62) base = (abs(x) > 0.024 || length(vec2(x, mod(y, 0.05) - 0.025)) < 0.008) ? uButton : uColor * 0.8;
      }
      float scarf = abs(x - 0.185 + (0.9 - y) * 0.05);
      if (scarf < 0.062) base = scarf > 0.052 || mod(y * 1.0, 0.09) < 0.01 ? uButton : uScarf;
    } else if (uFront > 0.5 && vLocal.z > 0.0) {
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
    if (uCloth > 0.5) base *= 1.0 - 0.06 * smoothstep(0.2, 1.0, sin(vLocal.y * 30.0 + sin(vLocal.x * 13.0 + vLocal.z * 9.0) * 2.4));   // folds
    if (uInside > 0.5) {                                                              // teeth and tongue
      if (uGap.x - uGap.y < 0.007) base = uColor;                                     // almost closed
      else if (vLocal.y > uGap.x - 0.0095) base = vec3(0.93, 0.92, 0.88);
      else if (vLocal.y < uGap.y + 0.0085) base = vec3(0.62, 0.22, 0.22);
    }
    float key = max(dot(n, normalize(vec3(0.5, 0.7, 0.8))), 0.0);
    float fill = max(dot(n, normalize(vec3(-0.8, 0.1, 0.5))), 0.0);
    vec3 color = base * (0.42 + 0.68 * key + 0.24 * fill);
    vec3 halfway = normalize(normalize(vec3(0.5, 0.7, 0.8)) + v);
    color += vec3(pow(max(dot(n, halfway), 0.0), 26.0) * uGloss);
    float rim = pow(1.0 - max(dot(n, v), 0.0), 2.6);
    color += uAccent * rim * uRim;
    float scan = 0.965 + 0.035 * sin(vWorldY * 150.0 - uTime * 5.0);
    float sweep = smoothstep(0.06, 0.0, abs(fract(vWorldY * 0.4 - uTime * 0.11) - 0.5) );
    color = color * scan + uAccent * sweep * 0.05;
    if (uLight > 0.5) {                                                               // figure of light
      float bright = dot(color, vec3(0.32, 0.53, 0.15));
      vec3 light = mix(vec3(0.0, 0.07, 0.22), vec3(0.62, 0.97, 1.0), smoothstep(0.02, 0.85, bright));
      color = mix(color, light, 0.95) * (0.84 + 0.16 * smoothstep(0.25, 0.45, abs(fract(vWorldY * 62.0 - uTime * 0.7) - 0.5) * 2.0));
      color += uAccent * rim * 0.75;
    }
    color += uAccent * smoothstep(0.07, 0.0, uReveal - vWorldY) * step(uReveal, 1.95) * 1.6;   // bright projection edge
    gl_FragColor = vec4(color, smoothstep(0.02, 0.42, vWorldY));   // fades into the light beam
    #include <colorspace_fragment>
  }`;

export function createTeacher(canvas, { reducedMotion = false, character = "male" } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "low-power" });
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 30);
  const time = { value: 0 };
  const materials = new Map();
  const reveal = { value: 0 };           // height up to which the figure is projected
  const gap = new THREE.Vector2();       // top and bottom of the mouth opening, for the teeth

  let ofLight = false;                   // the character being built is the figure of light

  function material(color, front = false) {
    const id = `${color}:${front}:${ofLight}`;
    if (!materials.has(id)) {
      materials.set(id, new THREE.ShaderMaterial({
        vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true,
        // Thin parts are seen from both sides. One pass keeps the drawing cheap.
        side: THIN.has(color) ? THREE.DoubleSide : THREE.FrontSide, forceSinglePass: true,
        uniforms: {
          uColor: { value: new THREE.Color(color) }, uSkin: { value: new THREE.Color(COLORS.skin) },
          uButton: { value: new THREE.Color(color === COLORS.kurta ? COLORS.gold : COLORS.button) }, uScarf: { value: new THREE.Color(COLORS.scarf) }, uReveal: reveal,
          uAccent: { value: new THREE.Color(COLORS.accent) }, uTime: time, uFront: { value: front ? (color === COLORS.kurta ? 2 : 1) : 0 },
          uRim: { value: color === COLORS.hair ? 0.2 : color === COLORS.skin ? 0.42 : 0.7 },
          uHair: { value: color === COLORS.hair ? 1 : 0 },
          uGloss: { value: { [COLORS.skin]: 0.1, [COLORS.lips]: 0.2, [COLORS.rose]: 0.32, [COLORS.gold]: 0.6, [COLORS.hair]: 0.03, [COLORS.eye]: 0.5 }[color] || 0 },
          uCloth: { value: color === COLORS.shirt || color === COLORS.kurta ? 1 : 0 },
          uInside: { value: color === COLORS.mouth ? 1 : 0 }, uLight: { value: ofLight ? 1 : 0 }, uGap: { value: gap },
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

  /* ---------- A character: "hologram", "male" or "female" ---------- */
  function buildCharacter(kind) {
  ofLight = kind === "hologram";
  const woman = kind === "female";
  const cloth = woman ? COLORS.kurta : COLORS.shirt;
  const lipColor = woman ? COLORS.rose : COLORS.lips;

  /* ---- Body ---- */
  const body = new THREE.Group();
  body.scale.set(woman ? 0.94 : 1, 1, 1);
  scene.add(body);
  const outline = woman
    ? [[0.3, 0], [0.285, 0.18], [0.248, 0.38], [0.262, 0.55], [0.298, 0.72], [0.302, 0.84], [0.275, 0.94], [0.19, 1.005], [0.1, 1.04], [0.0, 1.05]]
    : [[0.27, 0], [0.268, 0.18], [0.264, 0.36], [0.28, 0.56], [0.31, 0.74], [0.322, 0.86], [0.292, 0.95], [0.2, 1.01], [0.1, 1.045], [0.0, 1.05]];
  const torso = new THREE.Mesh(
    new THREE.LatheGeometry(outline.map(([r, y]) => new THREE.Vector2(r, y)), 40), material(cloth, true));
  torso.scale.z = 0.62;
  body.add(torso);

  if (!woman) {
  /* Shirt collar: a band around the neck and two folded points */
  add(body, new THREE.CylinderGeometry(0.098, 0.135, 0.085, 32, 1, true, 0.55, Math.PI * 2 - 1.1), COLORS.collar, [0, 1.045, -0.004]);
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
  }

  /* ---- Head ---- */
  const head = new THREE.Group();
  head.position.set(0, 1.1, 0);
  body.add(head);
  add(body, new THREE.CylinderGeometry(0.076, 0.09, 0.2, 24), COLORS.skin, [0, 1.07, 0]);
  const skull = sphere(0.2, 40);
  const pos = skull.attributes.position;
  for (let i = 0; i < pos.count; i++) {           // narrow the jaw below the eyes
    const y = pos.getY(i);
    if (y < 0) { const k = 1 + y * (woman ? 1.0 : 0.72); pos.setX(i, pos.getX(i) * k); pos.setZ(i, pos.getZ(i) * (1 + y * 0.4)); }
  }
  skull.computeVertexNormals();
  add(head, skull, COLORS.skin, [0, 0.23, 0], [0.92, 1.14, 0.96]);
  for (const side of [-1, 1]) {
    add(head, sphere(0.038, 14), COLORS.skin, [side * 0.186, 0.215, -0.005], [0.55, 1.2, 0.85]);
    if (woman) {                                                    // earrings
      add(head, sphere(0.011, 12), COLORS.gold, [side * 0.195, 0.168, 0.012]);
      add(head, new THREE.ConeGeometry(0.02, 0.028, 16), COLORS.gold, [side * 0.195, 0.142, 0.012]);
    }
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
  if (woman) {
    /* Long hair with a centre parting, falling behind the shoulders */
    add(head, sphere(0.205, 36), COLORS.hair, [0, 0.272, -0.034], [0.985, 1.12, 0.96]);
    add(head, wavy(0.17, 0.03, 1, 36), COLORS.hair, [0, 0.04, -0.13], [1.12, 1.75, 0.62]);
    for (const side of [-1, 1]) {
      const wing = add(head, wavy(0.12, 0.03, side + 2, 32), COLORS.hair, [side * 0.092, 0.372, 0.085], [1.12, 0.56, 0.86]);
      wing.rotation.set(0.3, 0, side * -0.62);
      const fall = add(head, wavy(0.075, 0.05, side + 4, 30), COLORS.hair, [side * 0.176, 0.13, -0.045], [0.62, 2.7, 0.95]);
      fall.rotation.z = side * 0.07;
      add(head, wavy(0.07, 0.06, side + 6, 28), COLORS.hair, [side * 0.186, -0.075, -0.03], [0.66, 1.9, 0.8]).rotation.z = side * 0.12;
    }
  } else {
  add(head, sphere(0.2, 32), COLORS.hair, [0, 0.262, -0.035], [0.955, 1.03, 0.93]);                  // sides
  add(head, wavy(0.1, 0.06, 2), COLORS.hair, [0, 0.085, -0.115], [1.35, 0.95, 0.62]);                // nape
  add(head, wavy(0.2, 0.05, 0, 44), COLORS.hair, [0.004, 0.415, -0.015], [1.1, 0.64, 1.04]);         // top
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
  }

  const eyes = [];
  const brows = [];
  const moustache = [];
  for (const side of [-1, 1]) {
    const eye = new THREE.Group();
    eye.position.set(side * 0.072, 0.232, 0.17);
    eye.scale.set(1.2, 1.2, 1);
    add(eye, sphere(0.026, 18), COLORS.white, [0, 0, 0], [1.25, 0.72, 0.5]);
    const look = new THREE.Group();
    eye.add(look);
    add(look, sphere(0.0165, 18), COLORS.iris, [0, 0, 0.0085], [1, 1, 0.5]);
    add(look, sphere(0.0105, 14), COLORS.eye, [0, 0, 0.0125], [1, 1, 0.5]);
    add(look, sphere(0.0042, 8), COLORS.white, [0.0055, 0.006, 0.0185]);
    eye.look = look;
    const lid = add(eye, new THREE.TorusGeometry(0.031, woman ? 0.0052 : 0.0036, 6, 18, 2.2), COLORS.hair, [0, -0.0095, 0.0085]);   // lashes
    lid.rotation.z = (Math.PI - 2.2) / 2;
    head.add(eye);
    eyes.push(eye);
    const brow = add(head, new THREE.CapsuleGeometry(woman ? 0.0058 : 0.0085, 0.056, 4, 10), COLORS.hair, [side * 0.074, 0.295, 0.178], [1, 1, 0.6]);
    brow.rotation.z = Math.PI / 2 + side * 0.06;
    brows.push(brow);
    if (woman) continue;
    /* Moustache half */
    const half = add(head, new THREE.CapsuleGeometry(0.0085, 0.04, 4, 10), COLORS.hair, [side * 0.029, 0.139, 0.176], [1, 1, 0.55]);
    half.rotation.set(0, side * 0.2, Math.PI / 2 - side * 0.1);
    moustache.push(half);
  }
  add(head, sphere(0.023, 16), COLORS.skin, [0, 0.181, 0.187], [1.0, 0.95, 0.85]);                  // nose tip
  add(head, new THREE.CapsuleGeometry(0.0125, 0.05, 4, 10), COLORS.skin, [0, 0.213, 0.1795]);          // nose bridge
  if (woman) add(head, sphere(0.0085, 14), COLORS.bindi, [0, 0.312, 0.186], [1, 1, 0.5]);
  else add(head, new THREE.CapsuleGeometry(0.0042, 0.012, 4, 8), COLORS.mark, [0, 0.322, 0.184], [1.2, 1.2, 0.5]).rotation.z = Math.PI / 2;

  /* Mouth: a soft lip ring that is reshaped for every picture, with the inside behind it */
  function faceDepth(x, y) {                       // front of the skull at a point of the face
    const ly = (y - 0.23) / 1.14;
    const ring = Math.sqrt(Math.max(0, 0.04 - ly * ly));
    const across = x / (ring * (1 + Math.min(0, ly) * 0.72) * 0.92);
    return ring * (1 + Math.min(0, ly) * 0.4) * 0.96 * Math.sqrt(Math.max(0, 1 - across * across));
  }
  const POINTS = 40;
  const lipShape = new THREE.BufferGeometry();
  const insideShape = new THREE.BufferGeometry();
  lipShape.setAttribute("position", new THREE.Float32BufferAttribute(new Float32Array(POINTS * 9), 3));
  insideShape.setAttribute("position", new THREE.Float32BufferAttribute(new Float32Array((POINTS + 1) * 3), 3));
  const lipFaces = [];
  const insideFaces = [];
  for (let i = 0; i < POINTS; i++) {
    const j = (i + 1) % POINTS;
    for (const ring of [0, POINTS]) lipFaces.push(ring + i, ring + j, ring + POINTS + i, ring + j, ring + POINTS + j, ring + POINTS + i);
    insideFaces.push(POINTS, i, j);
  }
  lipShape.setIndex(lipFaces);
  insideShape.setIndex(insideFaces);
  const lips = add(head, lipShape, lipColor);
  const inside = add(head, insideShape, COLORS.mouth);
  lips.frustumCulled = inside.frustumCulled = false;
  const chin = add(head, sphere(0.042, 20), COLORS.skin, [0, 0.042, 0.05], [1.15, 0.9, 1]);
  const MOUTH_Y = 0.1;

  function shapeMouth({ open, wide, round, press, bite }, smile) {
    const width = 0.043 * (1 + 0.2 * wide - 0.36 * round + 0.12 * smile);
    const up = 0.013 * open;                                // the upper lip moves less than the jaw
    const down = 0.034 * open - 0.004 * bite;
    const full = (woman ? 1.16 : 1) - 0.45 * press + 0.25 * round;
    const outer = lipShape.attributes.position;
    const inner = insideShape.attributes.position;
    for (let i = 0; i < POINTS; i++) {
      const angle = (i / POINTS) * Math.PI * 2;
      const [cos, sin] = [Math.cos(angle), Math.sin(angle)];
      const x = width * cos;
      const curve = Math.sqrt(Math.abs(sin));
      const bow = 1 - 0.24 * Math.exp(-((x / 0.0085) ** 2));   // the dip in the middle of the upper lip
      const corner = smile * 0.011 * cos * cos;
      const yOut = MOUTH_Y + corner + (sin > 0 ? up * sin + 0.0105 * full * curve * bow : -down * -sin - 0.0135 * full * curve);
      const xIn = x * 0.88;
      const yIn = MOUTH_Y + corner + (sin > 0 ? up * sin : down * sin) + 0.0006 * sin;
      const [xMid, yMid] = [(x + xIn) / 2, (yOut + yIn) / 2];
      outer.setXYZ(i, x, yOut, faceDepth(x, yOut) + 0.0004);
      outer.setXYZ(POINTS + i, xMid, yMid, faceDepth(xMid, yMid) + (0.0075 + 0.007 * round - 0.003 * press) * (0.35 + 0.65 * curve));
      outer.setXYZ(POINTS * 2 + i, xIn, yIn, faceDepth(xIn, yIn) + 0.0026);
      inner.setXYZ(i, xIn, yIn, faceDepth(xIn, yIn) + 0.0022);
    }
    const middle = MOUTH_Y + (up - down) / 2;
    inner.setXYZ(POINTS, 0, middle, faceDepth(0, middle) + 0.0022);
    outer.needsUpdate = inner.needsUpdate = true;
    lipShape.computeVertexNormals();
    insideShape.computeVertexNormals();
    gap.set(MOUTH_Y + up, MOUTH_Y - down);
    chin.position.y = 0.042 - 0.011 * open;
    for (const half of moustache) half.position.y = 0.137 + up * 0.6 + 0.0015 * smile;
  }

  /* ---- Arms: shoulder -> elbow -> hand ---- */
  function arm(side) {
    const shoulder = new THREE.Group();
    shoulder.position.set(side * 0.3, 0.88, 0);
    body.add(shoulder);
    add(shoulder, sphere(0.082, 18), cloth);
    add(shoulder, new THREE.CylinderGeometry(0.08, 0.088, 0.2, 24), cloth, [0, -0.1, 0]);        // short sleeve
    add(shoulder, new THREE.TorusGeometry(0.0865, 0.0045, 8, 28), woman ? COLORS.gold : COLORS.collar, [0, -0.19, 0]).rotation.x = Math.PI / 2;
    add(shoulder, new THREE.CapsuleGeometry(0.052, 0.22, 6, 16), COLORS.skin, [0, -0.19, 0]);
    const elbow = new THREE.Group();
    elbow.position.y = -0.32;
    shoulder.add(elbow);
    add(elbow, new THREE.CylinderGeometry(0.05, 0.034, 0.27, 20), COLORS.skin, [0, -0.135, 0]);
    if (woman) for (const y of [-0.235, -0.25]) add(elbow, new THREE.TorusGeometry(0.0415, 0.0045, 8, 24), COLORS.gold, [0, y, 0]).rotation.x = Math.PI / 2;   // bangles
    const hand = new THREE.Group();
    hand.position.y = -0.3;
    elbow.add(hand);
    add(hand, sphere(0.047, 16), COLORS.skin, [0, -0.005, 0], [0.95, 1.1, 0.55]);
    /* Fingers from the index finger to the little finger, each with a joint that bends */
    const fingers = [0, 1, 2, 3].map((f) => {
      const base = new THREE.Group();
      base.position.set(side * (f - 1.5) * 0.0225, -0.04, 0);
      base.rotation.z = side * (f - 1.5) * 0.07;
      hand.add(base);
      const long = [1, 1.1, 1.04, 0.86][f];
      add(base, new THREE.CapsuleGeometry(0.0108, 0.026 * long, 4, 10), COLORS.skin, [0, -0.016, 0]);
      const joint = new THREE.Group();
      joint.position.y = -0.034 * long;
      base.add(joint);
      add(joint, new THREE.CapsuleGeometry(0.0098, 0.026 * long, 4, 10), COLORS.skin, [0, -0.014, 0]);
      return { base, joint };
    });
    const thumb = new THREE.Group();
    thumb.position.set(-side * 0.036, 0.004, -0.004);
    hand.add(thumb);
    add(thumb, new THREE.CapsuleGeometry(0.0125, 0.042, 4, 10), COLORS.skin, [0, -0.026, 0]);
    return { side, shoulder, elbow, hand, fingers, thumb, joints: new Map() };
  }
  const right = arm(-1);   // the teacher's right arm, on the left of the picture
  const left = arm(1);
  return { body, torso, head, eyes, brows, right, left, shapeMouth };
  }

  const characters = {};
  let who = null;               // the character on the stage
  function showCharacter(kind) {
    characters[kind] ||= kind === "photo" ? buildPhoto() : buildCharacter(kind);
    for (const [name, c] of Object.entries(characters)) c.body.visible = name === kind;
    who = characters[kind];
    revealFrom = null;          // project the figure again from the floor
  }
  let revealFrom = null;
  function buildPhoto() {
    return buildPhotoTeacher({
      renderer, scene, time, reveal, accent: COLORS.accent,
      onReady() { revealFrom = null; refresh(); },
      onError(err) {
        console.info("Photo teacher not available, showing the hologram instead:", err.message);
        const shown = who === characters.photo;
        characters.photo = buildCharacter("hologram");
        characters.photo.body.visible = shown;
        if (shown) { showCharacter("photo"); refresh(); }
      },
    });
  }

  /* Hand shapes: bend of the index, middle, ring and little finger, and of the thumb (0 = straight) */
  const HANDS = {
    open: [0.12, 0.1, 0.14, 0.2, 0], soft: [0.4, 0.5, 0.58, 0.66, 0.3], point: [0.05, 1.5, 1.55, 1.6, 1],
    1: [0.03, 1.5, 1.55, 1.6, 1], 2: [0.03, 0.03, 1.55, 1.6, 1], 3: [0.03, 0.03, 0.05, 1.6, 1], 4: [0.03, 0.03, 0.05, 0.08, 1],
    pinch: [0.85, 0.5, 0.45, 0.4, 0.75],
  };
  /* Arms: [shoulder x, shoulder z (outwards), elbow x, elbow z, hand z, turn of the palm, hand] */
  const DOWN = [-0.1, 0.12, -0.28, 0, 0, 0.5, "soft"];
  const GESTURES = {
    rest: { r: DOWN, l: DOWN },
    explain: { r: [-0.42, 0.2, -1.4, 0.12, 0.1, 2.0, "open"], l: [-0.42, 0.2, -1.32, 0.12, 0.1, 2.0, "open"] },
    emphasis: { r: [-0.5, 0.16, -1.72, -0.18, 0, 1.45, "pinch"], l: [-0.3, 0.14, -1.05, -0.2, 0, 1.2, "soft"] },
    together: { r: [-0.5, 0.06, -1.42, -0.52, 0, 1.35, "soft"], l: [-0.5, 0.06, -1.34, -0.52, 0, 1.35, "soft"] },
    slide: { r: [-0.22, 0.13, -0.85, -0.12, 0, 0.9, "soft"], l: [-0.5, 0.5, -1.18, 0.5, -0.15, 1.7, "open"] },
    count: { r: [-0.5, 0.36, -2.1, 0.02, 0, 0.1, "1"], l: [-0.28, 0.13, -0.95, -0.2, 0, 1.1, "soft"] },
    greet: { r: [-0.42, 0.55, -2.2, 0.28, 0, 0, "open"], l: DOWN },
    no: { r: [-0.55, 0.3, -1.95, -0.05, 0, 0, "open"], l: [-0.25, 0.13, -0.8, -0.15, 0, 1, "soft"] },
    question: { r: [-0.35, 0.34, -1.5, 0.34, 0.15, 2.4, "open"], l: [-0.35, 0.34, -1.5, 0.34, 0.15, 2.4, "open"] },
    listen: { r: [-0.52, 0.06, -1.3, -0.62, 0, 1.2, "soft"], l: [-0.62, 0.2, -2.38, -0.42, 0, 1.0, "soft"] },
  };

  /* Each joint is a damped spring, so arms speed up, pass the goal a little and settle.
   * Hands and fingers follow the arm slightly later, as real ones do. */
  function moveJoint(arm, id, object, axis, goal, stiffness, seconds) {
    if (!arm.joints.has(id)) arm.joints.set(id, 0);
    if (seconds === Infinity) { object.rotation[axis] = goal; arm.joints.set(id, 0); return; }
    let speed = arm.joints.get(id);
    const damping = 1.55 * Math.sqrt(stiffness);
    for (let left = seconds; left > 0; left -= 0.016) {
      const step = Math.min(0.016, left);
      speed += ((goal - object.rotation[axis]) * stiffness - speed * damping) * step;
      object.rotation[axis] += speed * step;
    }
    arm.joints.set(id, speed);
  }
  function moveArm(arm, [sx, sz, ex, ez, hz, turn, handName], extra, seconds) {
    const { side, shoulder, elbow, hand, fingers, thumb } = arm;
    moveJoint(arm, "sx", shoulder, "x", sx + extra.shoulder, 42, seconds);
    moveJoint(arm, "sz", shoulder, "z", side * sz, 42, seconds);
    moveJoint(arm, "ex", elbow, "x", ex + extra.elbow, 60, seconds);
    moveJoint(arm, "ez", elbow, "z", side * ez, 60, seconds);
    moveJoint(arm, "hz", hand, "z", side * hz + extra.wave, 80, seconds);
    moveJoint(arm, "hy", hand, "y", side * turn, 48, seconds);
    moveJoint(arm, "hx", hand, "x", extra.wrist, 80, seconds);
    const bend = HANDS[handName];
    fingers.forEach(({ base, joint }, f) => {
      moveJoint(arm, `b${f}`, base, "x", bend[f] * 0.95 + extra.fingers, 95 - f * 9, seconds);
      moveJoint(arm, `j${f}`, joint, "x", bend[f] * 1.05, 95 - f * 9, seconds);
    });
    moveJoint(arm, "tz", thumb, "z", -side * (0.85 - bend[4] * 0.95), 90, seconds);
    moveJoint(arm, "tx", thumb, "x", bend[4] * 0.7, 90, seconds);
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

  /* ---- Hologram mode: bright orbits around the teacher, on black ---- */
  const orbit = new THREE.Group();
  orbit.position.y = 0.5;
  orbit.visible = false;
  [[0.74, 1.5, COLORS.accent, 4.2], [0.82, 1.42, 0x818cf8, 2.4], [0.9, 1.54, COLORS.accent, 1.1]].forEach(([radius, tilt, color, length]) => {
    const holder = new THREE.Group();
    holder.rotation.x = tilt;
    const line = new THREE.Mesh(new THREE.TorusGeometry(radius, 0.005, 6, 90, length), glow(color, 0.95));
    const spark = new THREE.Mesh(sphere(0.02, 12), glow(0xffffff, 1));
    spark.position.set(radius, 0, 0);
    const turning = new THREE.Group();
    turning.add(line, spark);
    holder.add(turning);
    orbit.add(holder);
  });
  scene.add(orbit);

  /* ---- State and drawing ---- */
  let state = "idle";
  let gesture = { name: "explain" };
  let gestureStart = 0;
  let turn = 0;
  const speech = { text: "", position: 0, speed: 1, voice: false, marks: false, limit: 0, half: false };
  const lipsNow = { ...REST_MOUTH };
  let smileNow = 1;
  let beat = 0;                 // small push of the hand on a stressed word
  let lastWord = -1;
  let glance = { x: 0, y: 0, until: 0 };
  let hologram = false;
  let centred = false;          // no slide beside the teacher
  let aside = false;            // further left, in front of a full background picture
  let visible = true;
  let frame = 0;
  let last = 0;
  let pixelRatio = Math.min(window.devicePixelRatio || 1, 1.5);
  let slowFrames = 0;
  let frameGap = 1000 / 30;     // milliseconds between two pictures
  let nextBlink = 2.5;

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
    const shift = !hologram && !centred && camera.aspect > 1.35 ? (aside ? 0.55 : 0.24) * camera.aspect : 0;
    // On a phone the picture is above, so the teacher is smaller and lower.
    const below = aside && camera.aspect <= 1.2;
    const lift = below ? 0.62 : 0;
    camera.position.set(shift, 1.02 + lift, below ? distance * 1.22 : distance);
    camera.lookAt(shift, 0.86 + lift, 0);
    camera.updateProjectionMatrix();
  }

  function setGesture(next, t) { gesture = next; gestureStart = t; }

  /* Where the voice is in the sentence. Between two player updates it moves on at speaking speed. */
  function followSpeech(t, seconds) {
    if (state !== "speaking" || !speech.text) return REST_MOUTH;
    speech.position = Math.min(speech.position + seconds * 14 * speech.speed, speech.text.length, speech.marks ? speech.limit : Infinity);
    if (speech.position >= speech.text.length || (speech.marks && speech.position >= speech.limit)) return REST_MOUTH;
    const wordStart = speech.text.lastIndexOf(" ", Math.floor(speech.position)) + 1;
    if (wordStart !== lastWord) {
      lastWord = wordStart;
      const length = (speech.text.indexOf(" ", wordStart) + 1 || speech.text.length + 1) - wordStart - 1;
      if (length > 5) beat = 1;
    }
    // A long sentence gets a second gesture half way.
    if (!speech.half && speech.text.length > 75 && speech.position > speech.text.length / 2) {
      speech.half = true;
      turn += 1;
      setGesture(gestureFor("", turn), t);
    }
    return mouthAt(speech.text, speech.position);
  }

  /* seconds = time since the last picture; Infinity places everything at once. */
  function pose(t, seconds) {
    const { body, torso, head, eyes, brows, right, left, shapeMouth } = who;
    const now = seconds === Infinity;
    const ease = (rate) => (now ? 1 : 1 - Math.exp(-seconds * rate));
    const speaking = state === "speaking";
    const listening = state === "listening";
    const mouth = followSpeech(t, now ? 0 : seconds);
    // Lips close faster than they open, so m, b and p are visible.
    for (const part of Object.keys(lipsNow)) lipsNow[part] += (mouth[part] - lipsNow[part]) * ease(part === "open" && mouth.open < lipsNow.open ? 30 : 22);
    smileNow += ((speaking ? 0.25 : listening ? 0.4 : 0.85) - smileNow) * ease(5);
    shapeMouth(lipsNow, smileNow);

    /* Arms */
    beat *= now ? 0 : Math.exp(-seconds * 7);
    const active = listening ? "listen" : speaking ? gesture.name : "rest";
    const { r, l } = GESTURES[active];
    const age = t - gestureStart;
    const sway = Math.sin(t * 1.3) * 0.02;
    const wave = active === "greet" && age < 2.4 ? Math.sin(age * 9) * 0.32 : active === "no" && age < 2 ? Math.sin(age * 8) * 0.25 : 0;
    const rightPose = active === "count" ? [...r.slice(0, 6), String(gesture.count || 1)] : r;
    const live = speaking ? 1 : 0;
    if (right) moveArm(right, rightPose, { shoulder: -0.03 * beat * live, elbow: sway + 0.13 * beat * live, wrist: 0.16 * beat * live, wave, fingers: 0.05 * Math.sin(t * 1.7) }, seconds);
    if (left) moveArm(left, l, { shoulder: -0.02 * beat * live, elbow: -sway + 0.09 * beat * live, wrist: 0.12 * beat * live, wave: 0, fingers: 0.05 * Math.sin(t * 1.4 + 1) }, seconds);

    /* Body: breathing and a slow change of weight */
    const breathe = Math.sin(t * 1.5);
    torso.scale.x = 1 + breathe * 0.006;
    body.position.y = breathe * 0.004;
    body.rotation.y = Math.sin(t * 0.45) * 0.04 + (active === "slide" ? 0.09 : 0) * ease(3);
    body.rotation.z = Math.sin(t * 0.33) * 0.008;

    /* Head and eyes: look at the slide when showing it, otherwise at the student */
    if (t > glance.until) {
      const away = Math.sin(t * 7.7) > 0.55;
      glance = { x: away ? Math.sin(t * 5.1) * 0.006 : 0, y: away ? Math.sin(t * 3.7) * 0.003 : 0, until: t + 0.7 + (Math.sin(t * 11) + 1) * 0.8 };
    }
    const atSlide = !hologram && active === "slide" && age > 0.2 && age < 1.6;
    const headTurn = atSlide ? 0.42 : active === "no" && age < 1.8 ? Math.sin(age * 7) * 0.16 : Math.sin(t * 0.8) * (speaking ? 0.08 : 0.05);
    const tilt = listening ? 0.13 : active === "question" ? -0.1 : Math.sin(t * 0.7) * 0.02;
    const nod = speaking ? 0.05 * beat + Math.sin(t * 1.3) * 0.015 : listening ? Math.max(0, Math.sin(t * 2.2)) * 0.04 : Math.sin(t * 0.9) * 0.012;
    head.rotation.y += (headTurn - head.rotation.y) * ease(6);
    head.rotation.z += (tilt - head.rotation.z) * ease(4);
    head.rotation.x += (nod - head.rotation.x) * ease(10);
    if (t > nextBlink + 0.16) nextBlink = t + 2.2 + (Math.sin(t * 9) + 1) * 1.5;
    const lid = t > nextBlink ? Math.max(0.1, Math.abs((t - nextBlink) / 0.08 - 1)) : 1;
    for (const eye of eyes) {
      eye.scale.y = 1.2 * Math.min(1, lid);
      eye.look.position.x += ((atSlide ? 0.008 : glance.x) - eye.look.position.x) * ease(25);
      eye.look.position.y += (glance.y - eye.look.position.y) * ease(25);
    }
    const lift = listening || active === "question" ? 0.013 : speaking ? 0.008 * beat : 0;
    for (const brow of brows) brow.position.y += (0.295 + lift - brow.position.y) * ease(12);

    who.update?.(t, lipsNow.open);

    // Projection effect: the figure is drawn from the floor upwards in under a second.
    if (revealFrom === null) revealFrom = t;
    reveal.value = now ? 3 : 0.1 + ((t - revealFrom) / 0.8) * 1.75 > 1.9 ? 3 : 0.1 + ((t - revealFrom) / 0.8) * 1.75;
    orbit.children.forEach(({ children: [ring] }, k) => { ring.rotation.z = t * (0.5 + k * 0.23) * (k % 2 ? -1 : 1); });
    orbit.rotation.y = Math.sin(t * 0.3) * 0.25;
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
    pose(now / 1000, Math.min(delta, 200) / 1000);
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
    pose(1, Infinity);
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

  showCharacter(character);
  pose(1, Infinity);
  refresh();

  return {
    setState(next) { state = next; if (reducedMotion) still(); },
    /* meaning: the English sentence, used to choose the gesture. char: the player's place in the text. voice: a real voice is speaking, so "char" moves word by word. */
    say(text, char, { speed = 1, voice = false, meaning = text } = {}) {
      if (text !== speech.text) {
        Object.assign(speech, { text, meaning, position: char, marks: false, half: false });
        lastWord = -1;
        turn += 1;
        setGesture(gestureFor(meaning, turn), last ? last / 1000 : 0);
        if (reducedMotion) still();
      }
      speech.speed = speed;
      if (voice) {
        if (char > 0 && char !== speech.char) {
          speech.marks = true;                      // this voice reports each word: wait at its end
          speech.position = char;
          speech.limit = text.indexOf(" ", char) < 0 ? text.length : text.indexOf(" ", char);
        }
      } else if (Math.abs(speech.position - char) > 3) {
        speech.position = char;
      }
      speech.char = char;
    },
    setCentred(on) { centred = on; refresh(); },
    setAside(on) { aside = on; refresh(); },
    setCharacter(kind) { if (who !== characters[kind]) { showCharacter(kind); refresh(); } },
    /* panel: an animated picture is shown beside the teacher */
    setHologram(on, panel = false) { hologram = on && !panel; aside = on && panel; orbit.visible = on; beam.visible = !on; if (on) revealFrom = null; refresh(); },
    get quality() { return { pixelRatio, framesPerSecond: Math.round(1000 / frameGap) }; },
  };
}
