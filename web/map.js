// Draws the 3D map of the handbook with three.js: one ball per piece, placed by meaning, with paths to the pieces a search found.

import * as THREE from "three";

const token = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
const still = matchMedia("(prefers-reduced-motion: reduce)");
const toward = (now, goal, seconds, speed) => still.matches ? goal : now + (goal - now) * (1 - Math.exp(-seconds * speed));
const clamp = THREE.MathUtils.clamp, smooth = THREE.MathUtils.smoothstep;

const REGIONS = {
  company: ["Company-wide", []],
  emea: ["Europe, Middle East and Africa", ["Austria", "Belgium", "Denmark", "France", "Germany", "Hungary", "Ireland", "Italy", "Kenya", "Luxembourg", "Netherlands", "Poland", "South Africa", "Sweden", "Switzerland", "UAE", "UK"]],
  americas: ["Americas", ["Brazil", "Canada", "Mexico", "US"]],
  asia: ["Asia-Pacific", ["Australia", "Japan", "Korea", "New Zealand", "Philippines", "Singapore"]],
};
const regionOf = country => Object.keys(REGIONS).find(region => REGIONS[region][1].includes(country)) ?? "company";
export const regions = Object.entries(REGIONS).map(([region, [name]]) => ({ name, color: token(`--region-${region}`) }));

// Adds light to what is behind, the page's own background included, without ever darkening it.
const addLight = {
  depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneFactor,
  blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor,
};

// A soft round glow, tinted per ball.
function glowTexture() {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 64;
  const pen = canvas.getContext("2d"), fade = pen.createRadialGradient(32, 32, 0, 32, 32, 32);
  fade.addColorStop(0, "rgb(255 255 255 / .55)");
  fade.addColorStop(.35, "rgb(255 255 255 / .14)");
  fade.addColorStop(1, "rgb(255 255 255 / 0)");
  pen.fillStyle = fade;
  pen.fillRect(0, 0, 64, 64);
  return new THREE.CanvasTexture(canvas);
}

// A thin ring, used for ripples.
function ringTexture() {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 128;
  const pen = canvas.getContext("2d");
  pen.strokeStyle = "#fff";
  pen.lineWidth = 5;
  pen.arc(64, 64, 60, 0, 7);
  pen.stroke();
  return new THREE.CanvasTexture(canvas);
}

export function createMap(stage, { onPoint, onPick }) {
  const canvas = stage.querySelector("canvas"), marks = stage.querySelector("#marks"), you = stage.querySelector("#you");
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(42, 1, .1, 20);
  const dark = new THREE.Color(token("--stage")), evidence = new THREE.Color(token("--evidence"));
  const path = ["start", "middle", "end"].map(part => new THREE.Color(token(`--path-${part}`)));
  scene.fog = new THREE.Fog(dark, 1.9, 4.3);
  scene.add(new THREE.HemisphereLight(0xffffff, path[0], 1.6));
  for (const [color, x, y] of [[0xffffff, 2, 3], [path[2], -3, -2]]) {
    const light = new THREE.DirectionalLight(color, 2.2);
    light.position.set(x, y, 3);
    scene.add(light);
  }
  // The world turns inside a holder, so turning always happens around the middle of the view.
  const holder = new THREE.Group(), world = new THREE.Group();
  holder.add(world);
  scene.add(holder);
  const glow = glowTexture(), ring = ringTexture(), ball = new THREE.IcosahedronGeometry(1, 3);

  let points = [], balls, halos, threads, width = 0, height = 0;
  let turn = .5, tilt = .25, spin = true, intro = 0, last = 0, clock = 0;
  let filter = new Set(), found = [], question = null, cited = null, focused = -1, hinted = -1, ripples = [];
  let mouse = null, drag = null;
  const overview = new THREE.Vector4(0, 0, 0, 1);
  const view = new THREE.Vector4(0, 0, 0, 1), goal = new THREE.Vector4(0, 0, 0, 1);  // Middle of the view, and zoom.
  const matrix = new THREE.Matrix4(), color = new THREE.Color(), spot = new THREE.Vector3();

  new ResizeObserver(() => {
    width = canvas.clientWidth; height = canvas.clientHeight;
    if (!width) return;
    renderer.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
  }).observe(canvas);

  function onScreen(place) {
    const away = camera.position.z - spot.copy(place).applyMatrix4(world.matrixWorld).z;
    spot.project(camera);
    // scale is how many pixels one unit of the map takes up at this distance.
    return { x: (spot.x + 1) / 2 * width, y: (1 - spot.y) / 2 * height, scale: height / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) * away) };
  }

  function ripple(place, tint) {
    if (still.matches) return;
    for (let n = 0; n < 3; n++) {
      const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: ring, color: tint, transparent: true, opacity: 0, depthTest: false, fog: false }));
      sprite.position.copy(place);
      sprite.renderOrder = 1;
      world.add(sprite);
      ripples.push({ sprite, age: -n * .18 });
    }
  }

  function moveRipples(seconds) {
    ripples = ripples.filter(one => {
      one.age += seconds / 1.1;
      const t = clamp(one.age, 0, 1);
      one.sprite.scale.setScalar(.04 + .3 * (1 - (1 - t) ** 3));
      one.sprite.material.opacity = one.age < 0 ? 0 : (1 - t) * .9;
      if (t < 1) return true;
      world.remove(one.sprite);
      one.sprite.material.dispose();
    });
  }

  function moveBalls(seconds) {
    const hits = new Map(found.map((one, i) => [one.point, i]));
    points.forEach((point, i) => {
      const number = hits.get(point) ?? -1, hit = number >= 0, dropped = filter.size && !filter.has(point.id);
      point.light = toward(point.light, hit ? 1 : dropped ? .12 : found.length ? .7 : 1, seconds, 4);
      point.heat = toward(point.heat, hit ? 1 : 0, seconds, 4);
      point.grow = toward(point.grow, hit && number === focused ? .9 : hit && number === hinted ? .5 : 0, seconds, 8);
      // The pieces breathe while the model is reading them.
      const breath = hit && !cited && !still.matches ? Math.sin(clock * 6 - number) * .16 : 0;
      point.at.lerpVectors(point.start, point.end, smooth(intro * 1.6 - point.delay * .6, 0, 1));
      const size = point.size = .0125 * (.35 + .65 * point.light) * (1 + point.heat * .8 + point.grow + breath);
      balls.setMatrixAt(i, matrix.makeScale(size, size, size).setPosition(point.at));
      color.copy(point.color).lerp(evidence, point.heat);
      balls.setColorAt(i, color.lerp(dark, 1 - point.light ** 2));
      point.at.toArray(halos.geometry.attributes.position.array, i * 3);
      color.copy(point.color).lerp(evidence, point.heat).multiplyScalar(point.light ** 2 * (.55 + point.heat * .45)).toArray(halos.geometry.attributes.color.array, i * 3);
    });
    points.forEach((point, i) => {
      const other = points[point.nearest], { position, color: tint } = threads.geometry.attributes;
      const light = Math.min(point.light, other.light) ** 2 * .3 * intro;
      point.at.toArray(position.array, i * 6);
      other.at.toArray(position.array, i * 6 + 3);
      color.copy(point.color).multiplyScalar(light).toArray(tint.array, i * 6);
      color.copy(other.color).multiplyScalar(light).toArray(tint.array, i * 6 + 3);
    });
    for (const thing of [halos, threads]) for (const name of ["position", "color"]) thing.geometry.attributes[name].needsUpdate = true;
    balls.instanceMatrix.needsUpdate = balls.instanceColor.needsUpdate = true;
  }

  // A glowing tube from the question to one piece, colored purple, then pink, then orange where the evidence is.
  function makePath(end) {
    const middle = question.clone().add(end).multiplyScalar(.5), out = middle.clone().sub(question);
    middle.add(new THREE.Vector3(-out.y, out.x, out.length()).multiplyScalar(.45));
    const curve = new THREE.QuadraticBezierCurve3(question, middle, end), group = new THREE.Group();
    for (const [radius, opacity] of [[.0042, 1], [.014, .16]]) {
      const shape = new THREE.TubeGeometry(curve, 48, radius, 8), tints = [];
      for (let ring = 0; ring <= 48; ring++) {
        const t = ring / 24;
        color.copy(t < 1 ? path[0] : path[1]).lerp(t < 1 ? path[1] : path[2], t % 1 || (t === 2 ? 1 : 0));
        for (let side = 0; side <= 8; side++) tints.push(color.r, color.g, color.b);
      }
      shape.setAttribute("color", new THREE.Float32BufferAttribute(tints, 3));
      const tube = new THREE.Mesh(shape, new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, opacity, depthTest: false, fog: false }));
      tube.renderOrder = 1;
      tube.userData.opacity = opacity;
      group.add(tube);
    }
    const sparks = [0, .5].map(offset => {
      const spark = new THREE.Mesh(ball, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, depthTest: false, fog: false }));
      spark.renderOrder = 2;
      spark.scale.setScalar(.008);
      spark.userData.offset = offset;
      group.add(spark);
      return spark;
    });
    world.add(group);
    return { curve, group, tubes: group.children.slice(0, 2), sparks };
  }

  function movePaths(seconds) {
    found.forEach((one, i) => {
      one.wait -= seconds;
      one.reach = one.wait > 0 && !still.matches ? 0 : toward(one.reach, 1, seconds, 4);
      const used = !cited || cited.has(i) || i === focused;
      one.light = toward(one.light, used ? 1 : .3, seconds, 4);
      for (const tube of one.tubes) {
        tube.geometry.setDrawRange(0, Math.round(48 * one.reach) * 48);
        tube.material.opacity = tube.userData.opacity * one.light;
      }
      // Sparks run out to the pieces while searching, and back from the cited ones once there is an answer.
      for (const spark of one.sparks) {
        const t = (clock / 1.5 + spark.userData.offset + i * .17) % 1;
        spark.visible = used && one.reach > .95 && !still.matches;
        spark.material.opacity = Math.sin(t * Math.PI);
        one.curve.getPoint(cited ? 1 - t : t, spark.position);
      }
    });
  }

  function placeMarks() {
    you.hidden = !question;
    if (!question) return;
    const from = onScreen(question);
    you.style.transform = `translate(${from.x}px, ${from.y}px) translate(-50%, ${.022 * from.scale + 5}px)`;
    const spots = found.map(one => { const at = onScreen(one.point.at); return { x: at.x, y: at.y - one.point.size * at.scale - 15 }; });
    // Push overlapping numbers apart, and off the question, so every one can be read and clicked.
    const part = (a, b, room, share) => {
      const x = b.x - a.x || .1, y = b.y - a.y || .1, apart = Math.hypot(x, y);
      if (apart >= room) return;
      const push = (room - apart) / apart;
      b.x += x * push * share; b.y += y * push * share;
      a.x -= x * push * (1 - share); a.y -= y * push * (1 - share);
    };
    for (let round = 0; round < 12; round++) for (let a = 0; a < spots.length; a++) {
      part({ x: from.x, y: from.y + 14 }, spots[a], 62, 1);
      for (let b = a + 1; b < spots.length; b++) part(spots[a], spots[b], 32, .5);
    }
    found.forEach((one, i) => {
      // Not `transform`: growing a number with `scale` would then multiply its position too.
      one.mark.style.translate = `calc(${spots[i].x}px - 50%) calc(${spots[i].y}px - 50%)`;
      // Fades out at the left edge, so a number never covers the answer.
      const shown = smooth(one.reach, .6, 1) * smooth(spots[i].x, width * .03, width * .1);
      one.mark.style.opacity = shown;
      one.mark.style.visibility = shown ? "visible" : "hidden";
      one.mark.classList.toggle("near", i === hinted || i === focused);
      one.mark.classList.toggle("cited", Boolean(cited?.has(i)));
    });
  }

  function findPointed() {
    let best = null, distance = 14;
    for (const one of points) {
      if (one.light < .3) continue;
      const at = onScreen(one.at), away = Math.hypot(at.x - mouse.x, at.y - mouse.y);
      if (away < distance) { distance = away; best = one; }
    }
    onPoint(best, mouse);
  }

  renderer.setAnimationLoop(now => {
    const seconds = Math.min((now - last) / 1000, .05);
    last = now;
    if (!points.length || !width) return;
    const moving = spin && !still.matches;
    if (moving) clock += seconds;
    if (moving && !drag) turn += seconds * (found.length ? .06 : .1);
    intro = still.matches ? 1 : Math.min(1, intro + seconds / 2.2);
    for (const axis of ["x", "y", "z", "w"]) view[axis] = toward(view[axis], goal[axis], seconds, 2.4);
    holder.rotation.set(tilt, turn, 0);
    world.position.set(-view.x, -view.y, -view.z);
    camera.position.set(0, -.07, 2.55 / Math.min(1, camera.aspect * 1.12) / view.w);
    camera.updateMatrixWorld();
    scene.updateMatrixWorld();
    moveBalls(seconds);
    movePaths(seconds);
    moveRipples(seconds);
    renderer.render(scene, camera);
    placeMarks();
    if (mouse && !drag) findPointed();
  });

  canvas.onpointerdown = event => { drag = { x: event.clientX, y: event.clientY }; canvas.setPointerCapture(event.pointerId); onPoint(null); };
  canvas.onpointermove = event => {
    mouse = { x: event.offsetX, y: event.offsetY };
    if (!drag) return;
    turn += (event.clientX - drag.x) * .005;
    tilt = clamp(tilt + (event.clientY - drag.y) * .005, -1.3, 1.3);
    drag = { x: event.clientX, y: event.clientY };
  };
  canvas.onpointerup = canvas.onpointercancel = () => drag = null;
  canvas.onpointerleave = () => { mouse = null; onPoint(null); };

  let center = null;
  function forget() {
    for (const one of found) {
      one.mark.remove();
      world.remove(one.group);
      for (const tube of one.tubes) { tube.geometry.dispose(); tube.material.dispose(); }
      for (const spark of one.sparks) spark.material.dispose();
    }
    if (center) world.remove(center);
    found = []; question = center = cited = null; focused = hinted = -1;
  }

  return {
    load(pieces) {
      const across = Math.ceil(Math.sqrt(pieces.length * 1.5)), down = pieces.length / across, count = pieces.length;
      points = pieces.map((piece, i) => {
        const start = new THREE.Vector3((i % across / across - .5) * 1.9, (.5 - Math.floor(i / across) / down) * 1.25, 0);
        return { ...piece, start, end: new THREE.Vector3(...piece.spot), at: start.clone(), delay: i / count, light: 0, heat: 0, grow: 0, color: new THREE.Color(token(`--region-${regionOf(piece.countries[0])}`)) };
      });
      balls = new THREE.InstancedMesh(ball, new THREE.MeshStandardMaterial({ roughness: .35 }), count);
      balls.setColorAt(0, color);  // Makes the color list, which is filled in on every frame.
      const empty = size => new THREE.BufferAttribute(new Float32Array(count * size), 3);
      const shape = size => new THREE.BufferGeometry().setAttribute("position", empty(size)).setAttribute("color", empty(size));
      halos = new THREE.Points(shape(3), new THREE.PointsMaterial({ size: .13, map: glow, vertexColors: true, transparent: true, ...addLight }));
      threads = new THREE.LineSegments(shape(6), new THREE.LineBasicMaterial({ vertexColors: true, transparent: true, ...addLight }));
      for (const thing of [threads, balls, halos]) { thing.frustumCulled = false; world.add(thing); }
    },
    clear() {
      forget();
      filter = new Set();
      goal.set(0, 0, 0, 1);
    },
    narrow(kept) { filter = new Set(kept); },
    // The question has no fixed place of its own, so it is drawn in the middle of the pieces it found.
    show(ids) {
      const hits = ids.map(id => points.find(point => point.id === id));
      if (!hits.length || hits.includes(undefined)) return;  // The map is from before the last ingest.
      question = hits.reduce((sum, point) => sum.add(point.end), new THREE.Vector3()).divideScalar(hits.length);
      center = new THREE.Mesh(ball, new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, depthTest: false, fog: false }));
      center.renderOrder = 3;
      center.scale.setScalar(.022);
      center.position.copy(question);
      world.add(center);
      found = hits.map((point, i) => {
        const mark = document.createElement("span");
        mark.className = "mark";
        mark.textContent = i + 1;
        mark.onclick = () => onPick(i);
        marks.append(mark);
        return { point, mark, ...makePath(point.end), reach: 0, light: 1, wait: i * .14 };
      });
      goal.copy(overview.set(question.x * .7, question.y * .7, question.z * .7, 1.3));
      ripple(question, 0xffffff);
    },
    cite(numbers) {
      cited = numbers;
      for (const i of cited) if (found[i]) ripple(found[i].point.end, evidence);
    },
    // Opening a source flies to its ball. Closing it flies back out.
    focus(i) {
      if (i === focused || !found.length) return;
      focused = i;
      if (i < 0) { goal.copy(overview); return; }
      const { end } = found[i].point;
      goal.set(end.x, end.y, end.z, 1.85);
      ripple(end, evidence);
    },
    hint(i) { hinted = i; },
    setSpin(on) { spin = on; },
  };
}
