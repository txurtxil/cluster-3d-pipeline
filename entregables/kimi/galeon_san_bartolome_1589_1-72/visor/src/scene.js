import '@fontsource/dm-sans/400.css';
import '@fontsource/dm-sans/500.css';
import '@fontsource/dm-sans/600.css';
import '@fontsource/dm-sans/700.css';
import '@fontsource/marcellus/400.css';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

const MODEL_URL = './models/model.glb';
const CAPTURE = new URLSearchParams(location.search).has('capture');
const REDUCED = matchMedia('(prefers-reduced-motion: reduce)').matches;
const $ = id => document.getElementById(id);
const viewport = $('viewport');
const status = $('status');
const poster = $('poster');
const badge = $('part-badge');
const stepList = $('steps');
const stepCount = $('step-count');
const stepDescription = $('step-description');
const search = $('part-search');
const results = $('part-results');

const STEP_INFO = [
  ['0a · Falsa quilla', 'Falsa quilla', 'Comienza por la falsa quilla de 4 mm. Comprueba las trece ranuras superiores de 6 mm y conserva la pieza apoyada sin forzar sus extremos.'],
  ['0b · Cuadernas', 'Cuadernas C1–C13', 'Inserta las trece cuadernas abiertas en sus estaciones, con C7 en crujía. Cada ranura inferior aporta 6 mm y completa el encaje a media madera de 12 mm.'],
  ['0c · Pasadores', 'Pasadores de crujía', 'Introduce los seis pasadores de 2,1 mm por los canales abiertos y sus taladros de 3,0 mm. Presenta la estructura completa en seco antes de encolar.'],
  ['1 · Casco', 'Casco', 'Une las seis secciones del casco sobre la estructura ya comprobada. Los alojamientos reales reciben las cuadernas sin atravesar el forro; alinea y encola las juntas longitudinales.'],
  ['2 · Cubiertas', 'Cubiertas', 'Baja cada cubierta verticalmente sobre sus apoyos y alrededor de los alojamientos de palos. Las barandillas todavía no deben estar instaladas.'],
  ['2b · Barandillas', 'Barandillas', 'Coloca las balaustradas después de las cubiertas. Los balaustres quedan retirados de las juntas para no bloquear el descenso.'],
  ['2c · Espejo y timón', 'Espejo y timón', 'Completa el espejo, las galerías y el timón. Revisa la alineación de la popa antes de fijar los ornamentos.'],
  ['3 · Equipo de cubierta', 'Equipo de cubierta', 'Instala cabrestante, bote, escaleras, bitas, mesas de guarnición, enjaretados y demás equipo sobre las cubiertas ya asentadas.'],
  ['4 · Arboladura', 'Arboladura', 'Monta los tramos inferiores y superiores de los tres palos, cofas, vergas y velas aferradas. Los espigones entran en alojamientos reales con holgura diametral.'],
  ['4b · Bauprés', 'Bauprés y cebadera', 'Asienta el espigón vertical del bauprés en su agujero de cubierta y completa la cebadera sin forzar la proa.'],
  ['4c · Estays', 'Estays', 'Colocación manual: apoya los estays sobre el bauprés y los puntos de arraigada. Su contacto de asiento no se considera una inserción rígida verificada.'],
  ['5 · Artillería y anclas', 'Artillería y anclas', 'Inserta los cañones desde el interior, con cureñas y ruedas separadas de las banquetas por holgura. Completa la etapa con las anclas.'],
  ['6 · Coronamiento y banderas', 'Faroles y banderas', 'Añade escudo, faroles y banderas. Las piezas de 0,48 mm exigen una manipulación especialmente cuidadosa.'],
  ['7 · Peana', 'Peana', 'Asienta el galeón terminado sobre la peana. Comprueba el apoyo antes de fijar y evita cargar la jarcia durante la manipulación.']
];

let parts = [];
let steps = [];
const nodes = new Map();
const homes = new Map();
const partByName = new Map();
let modelRoot = null;
let currentStep = -1;
let selectedName = null;
let mode = 'assembled';
let tween = null;
let ready = false;

const canonical = value => value.replace(/\+/g, ' mas ').replace(/-/g, ' menos ').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]/g, '');
const vector = value => {
  const [x, y, z] = value || [0, 0, 0];
  return new THREE.Vector3(x * .001, z * .001, -y * .001);
};
const pathOf = part => {
  const raw = Array.isArray(part?.path?.[0]) ? part.path.at(-1) : part?.path;
  return vector(raw || part?.explode || [0, 0, 0]);
};

window.__SCENE_READY__ = false;
window.__SCENE_ERROR__ = null;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xd2d3cd);
const camera = new THREE.PerspectiveCamera(37, 1, .001, 20);
const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false, preserveDrawingBuffer: CAPTURE, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.03;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.shadowMap.autoUpdate = false;
renderer.shadowMap.needsUpdate = true;
viewport.prepend(renderer.domElement);
renderer.domElement.setAttribute('aria-label', 'Modelo 3D interactivo del galeón San Bartolomé');
renderer.domElement.setAttribute('role', 'img');

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = !CAPTURE && !REDUCED;
controls.dampingFactor = .075;
controls.minDistance = .08;
controls.maxDistance = 5;
controls.maxPolarAngle = Math.PI * .94;

scene.add(new THREE.HemisphereLight(0xfff5e5, 0x526c72, 2.0));
const key = new THREE.DirectionalLight(0xffebcb, 3.0);
key.position.set(.55, .85, .7);
key.castShadow = true;
key.shadow.mapSize.set(1024, 1024);
key.shadow.camera.left = key.shadow.camera.bottom = -.65;
key.shadow.camera.right = key.shadow.camera.top = .65;
key.shadow.camera.near = .01;
key.shadow.camera.far = 3;
key.shadow.bias = -.00012;
scene.add(key);
const fill = new THREE.DirectionalLight(0xd9e8ed, 1.35);
fill.position.set(-.65, .35, -.45);
scene.add(fill);
const rim = new THREE.DirectionalLight(0xffe0aa, .75);
rim.position.set(-.3, .65, .7);
scene.add(rim);

const ground = new THREE.Mesh(new THREE.PlaneGeometry(5, 5), new THREE.MeshStandardMaterial({ color: 0xc2c5bf, roughness: .96, metalness: 0 }));
ground.rotation.x = -Math.PI / 2;
ground.position.y = -.025;
ground.receiveShadow = true;
scene.add(ground);

function resize() {
  const w = Math.max(1, viewport.clientWidth);
  const h = Math.max(1, viewport.clientHeight);
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  if (CAPTURE && ready) renderer.render(scene, camera);
}
new ResizeObserver(resize).observe(viewport);
resize();

function restoreMaterials() {
  for (const node of nodes.values()) {
    node.traverse(obj => {
      if (!obj.isMesh) return;
      const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
      for (const mat of mats) {
        if (!mat?.emissive) continue;
        mat.emissive.setHex(0x000000);
        mat.emissiveIntensity = 0;
      }
    });
  }
}

function glow(node, color, intensity) {
  node?.traverse(obj => {
    if (!obj.isMesh) return;
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material];
    for (const mat of mats) {
      if (!mat?.emissive) continue;
      mat.emissive.setHex(color);
      mat.emissiveIntensity = intensity;
    }
  });
}

function applyHighlights() {
  restoreMaterials();
  if (selectedName) glow(nodes.get(selectedName), 0xb77b32, .55);
  if (currentStep >= 0) {
    for (const part of steps[currentStep].parts) glow(nodes.get(part.name), 0x9e672c, .3);
  }
}

function homeAll() {
  tween = null;
  for (const [name, node] of nodes) node.position.copy(homes.get(name));
  modelRoot?.updateMatrixWorld(true);
  renderer.shadowMap.needsUpdate = true;
}

function updateModeButtons() {
  $('assembled').classList.toggle('active', mode === 'assembled');
  $('exploded').classList.toggle('active', mode === 'exploded');
  $('assembled').setAttribute('aria-pressed', String(mode === 'assembled'));
  $('exploded').setAttribute('aria-pressed', String(mode === 'exploded'));
  for (const [i, step] of steps.entries()) {
    step.button.classList.toggle('active', i === currentStep);
    step.button.setAttribute('aria-pressed', String(i === currentStep));
  }
}

function showAllParts() {
  for (const node of nodes.values()) node.visible = true;
}

function fitView(direction = new THREE.Vector3(1.12, .55, 1.35), onlyNames = null) {
  if (!modelRoot) return;
  modelRoot.updateMatrixWorld(true);
  const box = new THREE.Box3();
  if (onlyNames) {
    for (const name of onlyNames) {
      const node = nodes.get(name);
      if (node) box.expandByObject(node);
    }
  } else box.setFromObject(modelRoot);
  if (box.isEmpty()) return;
  const center = box.getCenter(new THREE.Vector3());
  const dir = direction.clone().normalize();
  const right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), dir).normalize();
  const up = new THREE.Vector3().crossVectors(dir, right).normalize();
  const tanV = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
  const tanH = tanV * camera.aspect;
  let distance = .32;
  for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) {
    const relative = new THREE.Vector3(x, y, z).sub(center);
    const depth = relative.dot(dir);
    distance = Math.max(distance, depth + Math.abs(relative.dot(right)) / tanH, depth + Math.abs(relative.dot(up)) / tanV);
  }
  distance *= 1.10;
  controls.target.copy(center);
  camera.position.copy(center).addScaledVector(dir, distance);
  camera.near = Math.max(.001, distance / 1000);
  camera.far = Math.max(10, distance * 20);
  camera.updateProjectionMatrix();
  controls.update();
  if (CAPTURE) renderer.render(scene, camera);
}

function setView(name) {
  selectedName = null;
  if (name === 'structure') {
    mode = 'assembled';
    currentStep = -1;
    homeAll();
    const structuralNames = parts.filter(part => part.step.startsWith('0')).map(part => part.name);
    const structuralSet = new Set(structuralNames);
    for (const [partName, node] of nodes) node.visible = structuralSet.has(partName);
    applyHighlights();
    updateModeButtons();
    stepCount.textContent = `Estructura · ${structuralNames.length} piezas`;
    stepDescription.textContent = 'Vista aislada de la falsa quilla, las trece cuadernas y los seis pasadores. Pulsa «Montado» o cualquier otra vista para recuperar el conjunto.';
    fitView(new THREE.Vector3(1.05, .72, 1.3), structuralNames);
    badge.textContent = 'Estructura paramétrica · falsa quilla, C1–C13 y pasadores';
    return;
  }
  showAllParts();
  applyHighlights();
  if (name === 'stern') fitView(new THREE.Vector3(-1.35, .45, .72));
  else if (name === 'top') fitView(new THREE.Vector3(.12, 1.7, .32));
  else fitView(new THREE.Vector3(1.12, .55, 1.35));
  badge.textContent = `${name === 'stern' ? 'Vista de popa' : name === 'top' ? 'Vista de cubierta' : 'Vista de estribor'} · ${mode === 'exploded' ? 'conjunto despiezado' : currentStep >= 0 ? steps[currentStep].title : 'conjunto montado'}`;
}

function setAssembled(reframe = true) {
  mode = 'assembled';
  currentStep = -1;
  selectedName = null;
  showAllParts();
  homeAll();
  applyHighlights();
  updateModeButtons();
  stepCount.textContent = 'Conjunto completo';
  stepDescription.textContent = 'Elige una etapa para ver sus piezas recorrer la trayectoria de montaje. El resto del modelo permanece montado como referencia.';
  badge.textContent = 'Vista montada · pulsa una pieza para identificarla';
  if (reframe) fitView();
}

function setExploded() {
  mode = 'exploded';
  currentStep = -1;
  selectedName = null;
  showAllParts();
  homeAll();
  for (const part of parts) {
    const node = nodes.get(part.name);
    if (node) node.position.add(vector(part.explode));
  }
  modelRoot.updateMatrixWorld(true);
  renderer.shadowMap.needsUpdate = true;
  applyHighlights();
  updateModeButtons();
  stepCount.textContent = `${parts.length} piezas separadas`;
  stepDescription.textContent = 'La vista despiezada separa las piezas según sus vectores de montaje. Es una ayuda visual: para el orden físico, recorre las etapas una a una.';
  badge.textContent = `Vista despiezada · ${parts.length} piezas`;
  fitView(new THREE.Vector3(1.15, .72, 1.4));
}

function playCurrentStep() {
  if (currentStep < 0 || !modelRoot) return;
  const step = steps[currentStep];
  homeAll();
  if (step.parts.length && step.parts.every(part => part.manual_flexible)) {
    badge.textContent = `${step.title} · colocación manual flexible`;
    stepDescription.textContent = `${step.description} Esta etapa no se anima como una inserción rígida.`;
    if (CAPTURE) renderer.render(scene, camera);
    return;
  }
  const moving = step.parts.filter(part => !part.manual_flexible).map(part => ({ node: nodes.get(part.name), home: homes.get(part.name), offset: pathOf(part) })).filter(item => item.node);
  if (REDUCED || CAPTURE) {
    badge.textContent = `${step.title} · etapa montada`;
    if (CAPTURE) renderer.render(scene, camera);
    return;
  }
  for (const item of moving) item.node.position.add(item.offset);
  tween = { start: performance.now(), duration: 1500, moving };
  badge.textContent = `${step.title} · reproduciendo inserción`;
}

function selectStep(index, autoplay = true) {
  if (!steps.length) return;
  currentStep = (index + steps.length) % steps.length;
  mode = 'step';
  selectedName = null;
  showAllParts();
  homeAll();
  const step = steps[currentStep];
  applyHighlights();
  updateModeButtons();
  stepCount.textContent = `${currentStep + 1} / ${steps.length} · ${step.parts.length} ${step.parts.length === 1 ? 'pieza' : 'piezas'}`;
  stepDescription.textContent = step.description;
  badge.textContent = `${step.title} · ${step.parts.length} ${step.parts.length === 1 ? 'pieza destacada' : 'piezas destacadas'}`;
  if (autoplay) playCurrentStep();
}

function focusPart(name) {
  const node = nodes.get(name);
  const part = partByName.get(name);
  if (!node || !part) return;
  selectedName = name;
  currentStep = -1;
  mode = 'selection';
  showAllParts();
  homeAll();
  applyHighlights();
  updateModeButtons();
  modelRoot.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(node);
  const center = box.getCenter(new THREE.Vector3());
  const size = box.getSize(new THREE.Vector3());
  const maxSize = Math.max(size.x, size.y, size.z, .015);
  const distance = Math.min(1.3, Math.max(.10, maxSize * 3.0));
  const direction = camera.position.clone().sub(controls.target).normalize();
  controls.target.copy(center);
  camera.position.copy(center).addScaledVector(direction, distance);
  controls.update();
  const triangles = Number(part.triangles || 0).toLocaleString('es-ES');
  badge.textContent = `${name} · ${part.step} · ${triangles} triángulos`;
  stepCount.textContent = part.step;
  stepDescription.textContent = `Pieza seleccionada: ${name}. Usa «Reencuadrar» para volver al conjunto completo.`;
  const option = [...results.options].find(o => o.value === name);
  if (option) results.value = name;
}

function populateResults(filter = '') {
  const query = canonical(filter);
  const matches = parts.filter(part => !query || canonical(part.name).includes(query) || canonical(part.step).includes(query));
  results.replaceChildren();
  for (const part of matches) {
    const option = document.createElement('option');
    option.value = part.name;
    option.textContent = `${part.name} — ${part.step}`;
    results.append(option);
  }
  results.size = Math.min(4, Math.max(2, matches.length));
  results.disabled = matches.length === 0;
  if (!matches.length) {
    const option = document.createElement('option');
    option.textContent = 'Sin coincidencias';
    results.append(option);
  }
}

function buildSteps() {
  stepList.replaceChildren();
  const presentKeys = new Set(parts.map(part => part.step));
  const orderedInfo = STEP_INFO.filter(([key]) => presentKeys.has(key));
  const knownKeys = new Set(STEP_INFO.map(([key]) => key));
  for (const key of [...presentKeys].filter(key => !knownKeys.has(key)).sort()) {
    orderedInfo.push([key, key, 'Etapa incorporada desde el índice de piezas del modelo final.']);
  }
  steps = orderedInfo.map(([key, title, description], index) => {
    const stepParts = parts.filter(part => part.step === key);
    const li = document.createElement('li');
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'step-button';
    button.setAttribute('aria-pressed', 'false');
    const number = document.createElement('span');
    number.textContent = String(index + 1).padStart(2, '0');
    const label = document.createElement('div');
    label.textContent = title;
    const small = document.createElement('small');
    small.textContent = `${stepParts.length} ${stepParts.length === 1 ? 'pieza' : 'piezas'}`;
    label.append(small);
    button.append(number, label);
    button.addEventListener('click', () => selectStep(index, true));
    li.append(button);
    stepList.append(li);
    return { key, title, description, parts: stepParts, button };
  });
}

function prepareModel(gltf) {
  modelRoot = gltf.scene;
  scene.add(modelRoot);
  const metadataByKey = new Map(parts.map(part => [canonical(part.name), part]));
  const meshes = [];
  modelRoot.traverse(obj => {
    if (obj.isMesh) meshes.push(obj);
    const part = metadataByKey.get(canonical(obj.name));
    if (!part || nodes.has(part.name)) return;
    obj.name = part.name;
    obj.userData.partName = part.name;
    nodes.set(part.name, obj);
    homes.set(part.name, obj.position.clone());
    partByName.set(part.name, part);
  });
  for (const mesh of meshes) {
    const materials = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
    const clones = materials.map(mat => mat?.clone());
    mesh.material = Array.isArray(mesh.material) ? clones : clones[0];
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    mesh.frustumCulled = true;
  }
  const missing = parts.filter(part => !nodes.has(part.name)).map(part => part.name);
  if (missing.length) throw new Error(`Piezas sin nodo GLB: ${missing.join(', ')}`);
  homeAll();
  buildSteps();
  populateResults();
  setAssembled(false);
  fitView();
  poster.classList.add('hidden');
  status.hidden = true;
  ready = true;
  renderer.render(scene, camera);
  window.__SCENE_READY__ = true;
  window.__MODEL_STATS__ = { parts: nodes.size, meshes: meshes.length, triangles: renderer.info.render.triangles, geometries: renderer.info.memory.geometries, steps: steps.length, rigidPaths: parts.filter(part => !part.manual_flexible && part.path?.length).length, flexibleParts: parts.filter(part => part.manual_flexible).length, mode: CAPTURE ? 'capture' : 'interactive' };
  document.documentElement.dataset.sceneReady = 'true';
}

const loader = new GLTFLoader();
const modelPromise = new Promise((resolve, reject) => {
  loader.load(MODEL_URL, resolve, event => {
    if (event.total) status.textContent = `Cargando el galeón… ${Math.round(event.loaded / event.total * 100)} %`;
  }, reject);
});
const partsPromise = fetch('./data/parts.json').then(response => {
  if (!response.ok) throw new Error(`No se pudo cargar el índice de piezas (${response.status})`);
  return response.json();
});
Promise.all([modelPromise, partsPromise]).then(([gltf, data]) => {
  parts = data;
  prepareModel(gltf);
}).catch(error => {
  console.error(error);
  window.__SCENE_ERROR__ = String(error?.message || error);
  status.textContent = 'No se pudo cargar el visor. La vista de referencia y las descargas siguen disponibles.';
  status.hidden = false;
});

$('assembled').addEventListener('click', () => setAssembled(true));
$('exploded').addEventListener('click', setExploded);
$('reset-view').addEventListener('click', () => setView('general'));
document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click', () => setView(button.dataset.view)));
$('previous').addEventListener('click', () => selectStep(currentStep < 0 ? steps.length - 1 : currentStep - 1, true));
$('next').addEventListener('click', () => selectStep(currentStep < 0 ? 0 : currentStep + 1, true));
$('play-step').addEventListener('click', () => {
  if (currentStep < 0) selectStep(0, true);
  else playCurrentStep();
});
search.addEventListener('input', () => populateResults(search.value));
results.addEventListener('change', () => focusPart(results.value));

const raycaster = new THREE.Raycaster();
const pointer = new THREE.Vector2();
let pointerDown = null;
renderer.domElement.addEventListener('pointerdown', event => { pointerDown = [event.clientX, event.clientY]; });
renderer.domElement.addEventListener('pointerup', event => {
  if (!ready || !pointerDown || Math.hypot(event.clientX - pointerDown[0], event.clientY - pointerDown[1]) > 5) return;
  const rect = renderer.domElement.getBoundingClientRect();
  pointer.set((event.clientX - rect.left) / rect.width * 2 - 1, -(event.clientY - rect.top) / rect.height * 2 + 1);
  raycaster.setFromCamera(pointer, camera);
  const hits = raycaster.intersectObjects([...nodes.values()].filter(node => node.visible), true);
  if (!hits.length) return;
  let object = hits[0].object;
  while (object && !object.userData.partName && !nodes.has(object.name)) object = object.parent;
  const name = object?.userData.partName || object?.name;
  if (nodes.has(name)) {
    selectedName = name;
    applyHighlights();
    const part = partByName.get(name);
    badge.textContent = `${name} · ${part.step}`;
    stepDescription.textContent = `Pieza identificada: ${name}. Búscala en el selector para acercar la cámara.`;
  }
});

function animate(now) {
  if (!CAPTURE) requestAnimationFrame(animate);
  if (!ready) return;
  if (tween) {
    const t = Math.min(1, (now - tween.start) / tween.duration);
    const eased = 1 - Math.pow(1 - t, 3);
    for (const item of tween.moving) item.node.position.copy(item.home).addScaledVector(item.offset, 1 - eased);
    renderer.shadowMap.needsUpdate = true;
    if (t >= 1) {
      tween = null;
      if (currentStep >= 0) badge.textContent = `${steps[currentStep].title} · etapa montada`;
    }
  }
  controls.update();
  renderer.render(scene, camera);
}
requestAnimationFrame(animate);

window.__galeon = {
  setView,
  selectStep: index => selectStep(index, false),
  playStep: playCurrentStep,
  assemble: () => setAssembled(true),
  explode: setExploded,
  focusPart,
  getState: () => ({ ready, mode, currentStep, selectedName, parts: nodes.size, visibleParts: [...nodes.values()].filter(node => node.visible).length, steps: steps.length, triangles: renderer.info.render.triangles, animating: Boolean(tween) })
};
