/*
 * The photo teacher: a still photo shown as a 3D hologram (M2-K05).
 * The photo (img/photo-cutout.webp) is laid over a depth relief (img/photo-depth.bin),
 * so it turns like a solid figure, with scan lines and a bright outline.
 * The face is never animated: no lip movement, blinking or expressions. The voice and
 * the words on the screen teach the lesson.
 *
 * buildPhotoTeacher() returns the same parts as buildCharacter() in teacher3d.js,
 * without arms, plus update(). To use another photo, replace both files.
 */
import * as THREE from "./vendor/three.learnx.min.js";

const PHOTO = { width: 896, height: 1317 };
const GRID = { columns: 90, rows: 132 };   // one byte of depth for each point
const SCALE = 0.00122;                     // metres in the scene for one photo pixel
const CENTRE_X = 480;                      // photo pixel that stands on the axis of the stage
const TOP = 1.64;                          // height of the upper edge of the photo

const VERTEX = `
  varying vec2 vPlace; varying float vWorldY;
  void main() {
    vPlace = uv;
    vec4 world = modelMatrix * vec4(position, 1.0);
    vWorldY = world.y;
    gl_Position = projectionMatrix * viewMatrix * world;
  }`;

const FRAGMENT = `
  uniform sampler2D uPhoto; uniform vec2 uEdge; uniform vec3 uAccent; uniform float uTime; uniform float uReveal;
  varying vec2 vPlace; varying float vWorldY;
  float cover(float x, float y) { return texture2D(uPhoto, vPlace + vec2(x, y) * uEdge).a; }
  void main() {
    if (vWorldY > uReveal) discard;                                 // still being projected
    vec4 texel = texture2D(uPhoto, vPlace);
    if (texel.a < 0.3) discard;
    vec3 color = texel.rgb;
    color += uAccent * (1.0 - 0.25 * (cover(1.0, 0.0) + cover(-1.0, 0.0) + cover(0.0, 1.0) + cover(0.0, -1.0))) * 0.6;   // bright outline
    color += uAccent * 0.012 * (1.0 - smoothstep(0.0, 0.08, dot(color, vec3(0.333))));   // dark hair stays visible on black
    color *= 0.965 + 0.035 * sin(vWorldY * 150.0 - uTime * 5.0);
    color += uAccent * smoothstep(0.06, 0.0, abs(fract(vWorldY * 0.4 - uTime * 0.11) - 0.5)) * 0.06;
    color += uAccent * smoothstep(0.07, 0.0, uReveal - vWorldY) * step(uReveal, 1.95) * 1.6;   // bright projection edge
    gl_FragColor = vec4(color, texel.a * smoothstep(0.05, 0.36, vWorldY));
    #include <colorspace_fragment>
  }`;

function loadImage(url) {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error(`Could not load ${url}`));
    image.src = url;
  });
}

async function loadPhoto(renderer) {
  const file = (name) => new URL(`./img/${name}`, import.meta.url).href;
  const [image, response] = await Promise.all([loadImage(file("photo-cutout.webp")), fetch(file("photo-depth.bin"))]);
  if (!response.ok) throw new Error("Could not load the depth of the photo");
  const depth = new Uint8Array(await response.arrayBuffer());
  if (depth.length !== GRID.columns * GRID.rows) throw new Error("The depth file does not fit the photo");
  const picture = document.createElement("canvas");
  picture.width = PHOTO.width;
  picture.height = PHOTO.height;
  picture.getContext("2d").drawImage(image, 0, 0, PHOTO.width, PHOTO.height);
  const texture = new THREE.CanvasTexture(picture);
  texture.colorSpace = "srgb";
  texture.anisotropy = Math.min(4, renderer.capabilities.getMaxAnisotropy());
  return { depth, texture };
}

function reliefGeometry(depth) {
  const { columns, rows } = GRID;
  const [points, places, faces] = [[], [], []];
  for (let row = 0; row < rows; row++) {
    for (let column = 0; column < columns; column++) {
      const x = (column / (columns - 1)) * PHOTO.width;
      const y = (row / (rows - 1)) * PHOTO.height;
      const z = (depth[row * columns + column] / 4 - 40) * 4;           // photo pixels, 0 = at the ears
      points.push((x - CENTRE_X) * SCALE, TOP - y * SCALE, z * SCALE);
      places.push(x / PHOTO.width, 1 - y / PHOTO.height);
      if (row < rows - 1 && column < columns - 1) {
        const i = row * columns + column;
        faces.push(i, i + columns, i + 1, i + 1, i + columns, i + columns + 1);
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(points, 3));
  geometry.setAttribute("uv", new THREE.Float32BufferAttribute(places, 2));
  geometry.setIndex(faces);
  return geometry;
}

/* time and reveal are the shared uniforms of teacher3d.js. onReady() runs when the
 * photo is on the stage, onError() when it cannot be loaded. */
export function buildPhotoTeacher({ renderer, scene, time, reveal, accent, onReady, onError }) {
  const body = new THREE.Group();
  scene.add(body);
  /* The photo itself never moves its lips or arms. Rings of light behind it show the voice. */
  const waves = [0, 1, 2].map(() => {
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.97, 1, 72), new THREE.MeshBasicMaterial({
      color: accent, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }));
    ring.position.set(0, 1.25, -0.45);
    body.add(ring);
    return ring;
  });
  let loudness = 0;
  loadPhoto(renderer).then(({ depth, texture }) => {
    body.add(new THREE.Mesh(reliefGeometry(depth), new THREE.ShaderMaterial({
      vertexShader: VERTEX, fragmentShader: FRAGMENT, transparent: true, side: THREE.DoubleSide, forceSinglePass: true,
      uniforms: {
        uPhoto: { value: texture }, uEdge: { value: new THREE.Vector2(9 / PHOTO.width, 9 / PHOTO.height) },
        uAccent: { value: new THREE.Color(accent) }, uTime: time, uReveal: reveal,
      },
    })));
    onReady();
  }).catch(onError);
  return {
    // The empty groups receive the head and breathing movements of the cartoons, which a photo does not make.
    body, torso: new THREE.Group(), head: new THREE.Group(), eyes: [], brows: [], right: null, left: null,
    shapeMouth() {},
    /* The whole figure turns slowly, which shows its depth. */
    update(t, voice = 0) {
      body.rotation.y = Math.sin(t * 0.45) * 0.2;
      loudness += ((voice > 0.08 ? 1 : 0) - loudness) * (voice > 0.08 ? 0.3 : 0.05);
      waves.forEach((ring, i) => {
        const age = (t * 0.55 + i / 3) % 1;
        ring.scale.setScalar(0.32 + age * 0.55);
        ring.material.opacity = loudness * 0.75 * (1 - age);
      });
    },
  };
}
