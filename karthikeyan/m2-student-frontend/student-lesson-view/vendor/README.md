# Three.js (r188, MIT)

`three.learnx.min.js` holds only the Three.js classes that `teacher3d.js` uses, so the
lesson view works offline in the lab. It was made from the npm package `three@0.188.0`:

```bash
npx esbuild entry.js --bundle --minify --format=esm --outfile=three.learnx.min.js
```

where `entry.js` is:

```js
export { AdditiveBlending, BackSide, BufferGeometry, CanvasTexture, CapsuleGeometry, CircleGeometry, Color, ConeGeometry, CylinderGeometry, DoubleSide, ExtrudeGeometry, FrontSide, Float32BufferAttribute, Group, LatheGeometry, Mesh, MeshBasicMaterial, PerspectiveCamera, Points, PointsMaterial, RingGeometry, Scene, ShaderMaterial, Shape, SphereGeometry, TorusGeometry, Vector2, Vector3, WebGLRenderer } from "three";
```

To use another class in `teacher3d.js`, add its name to the list and build the file again.
