import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.min.js';

const $ = (id) => document.getElementById(id);
const ui = {
  canvas: $('scene'), hud: $('hud'), menu: $('menu-screen'), pause: $('pause-screen'), results: $('results-screen'), loading: $('loading'),
  loadingText: $('loading-text'), countdown: $('countdown'), toast: $('toast'), warning: $('warning'), minimap: $('minimap'), standings: $('standings'),
  lap: $('lap-label'), place: $('place-label'), lapClock: $('lap-clock'), delta: $('delta-clock'), event: $('event-label'), sector: $('sector-label'),
  remaining: $('remaining-label'), split: [$('split-one'), $('split-two'), $('split-three')], lastLap: $('last-lap'), bestLap: $('best-lap'),
  speed: $('speed-value'), gear: $('gear-value'), speedFill: $('speed-fill'), vehicle: $('vehicle-label'), slip: $('slip-label'),
  nitro: $('nitro-value'), nitroFill: $('nitro-fill'), nitroHint: $('nitro-hint'), mapElevation: $('map-elevation'), checkpoint: $('checkpoint-value'),
  progress: $('progress-text'), lapFill: $('lap-progress-fill'), mute: $('mute-button'), status: $('screen-reader-status'), podium: $('podium'),
};

const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
const lerp = (a, b, t) => a + (b - a) * t;
const damp = (a, b, lambda, dt) => lerp(a, b, 1 - Math.exp(-lambda * dt));
const mod = (n, m) => ((n % m) + m) % m;
const fmt = (seconds) => {
  if (!Number.isFinite(seconds) || seconds < 0) return '—';
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  const ms = Math.floor((seconds % 1) * 1000);
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}.${String(ms).padStart(3, '0')}`;
};
const ordinal = (n) => `${n}<small>${n % 100 >= 11 && n % 100 <= 13 ? 'TH' : ({ 1: 'ST', 2: 'ND', 3: 'RD' }[n % 10] || 'TH')}</small>`;
const randomSeed = (s) => { let x = s | 0; return () => { x = Math.imul(x ^ (x >>> 15), x | 1); x ^= x + Math.imul(x ^ (x >>> 7), x | 61); return ((x ^ (x >>> 14)) >>> 0) / 4294967296; }; };

const variantMeta = {
  speed: { id: 'speed', file: 'buggy.glb', lod: 'buggy-lod1.glb', top_speed_kmh: 208, acceleration: 1.1, grip: .94, drift: 1, name: 'SPEED', color: '#ff812f', number: '07' },
  balanced: { id: 'balanced', file: 'buggy-balanced.glb', lod: 'buggy-balanced-lod1.glb', top_speed_kmh: 196, acceleration: 1, grip: 1.04, drift: .95, name: 'BALANCED', color: '#39d6d0', number: '12' },
  drift: { id: 'drift', file: 'buggy-drift.glb', lod: 'buggy-drift-lod1.glb', top_speed_kmh: 202, acceleration: 1.02, grip: .86, drift: 1.28, name: 'DRIFT', color: '#a275ff', number: '03' },
};

const aiRoster = [
  { name: 'N. KAI', skill: 1.02, variant: 'balanced' }, { name: 'M. REED', skill: .985, variant: 'drift' },
  { name: 'L. TAN', skill: .97, variant: 'speed' }, { name: 'R. VALE', skill: 1.035, variant: 'balanced' },
  { name: 'S. PARK', skill: .955, variant: 'drift' }, { name: 'A. CRUZ', skill: 1.01, variant: 'speed' },
  { name: 'J. WARD', skill: .975, variant: 'balanced' },
];
const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const UP = V3(0, 1, 0);

class EngineAudio {
  constructor() { this.context = null; this.gain = null; this.osc = []; this.muted = false; }
  start() {
    if (this.context) { this.context.resume?.(); return; }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    try {
      this.context = new AC(); this.gain = this.context.createGain(); this.gain.gain.value = this.muted ? 0 : .025; this.gain.connect(this.context.destination);
      for (const [type, ratio, volume] of [['sawtooth', 1, .58], ['triangle', 2.01, .28]]) {
        const o = this.context.createOscillator(), g = this.context.createGain(); o.type = type; g.gain.value = volume; o.frequency.value = 48 * ratio; o.connect(g); g.connect(this.gain); o.start(); this.osc.push({ o, ratio });
      }
    } catch { this.context = null; }
  }
  update(speed, boost) {
    if (!this.context) return;
    const base = 44 + Math.abs(speed) * .86 + (boost ? 12 : 0);
    for (const { o, ratio } of this.osc) o.frequency.setTargetAtTime(base * ratio, this.context.currentTime, .06);
    this.gain.gain.setTargetAtTime(this.muted ? 0 : .018 + Math.min(.035, Math.abs(speed) * .0003), this.context.currentTime, .08);
  }
  toggle() { this.muted = !this.muted; if (this.gain && this.context) this.gain.gain.setTargetAtTime(this.muted ? 0 : .025, this.context.currentTime, .04); return this.muted; }
}

class SunsetRacer {
  constructor() {
    this.renderer = new THREE.WebGLRenderer({ canvas: ui.canvas, antialias: true, alpha: false, powerPreference: 'high-performance' });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6));
    this.renderer.setSize(window.innerWidth, window.innerHeight);
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.toneMapping = THREE.ACESFilmicToneMapping;
    this.renderer.toneMappingExposure = 1.05;
    this.renderer.shadowMap.enabled = true;
    this.renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    this.scene = new THREE.Scene(); this.scene.background = new THREE.Color('#da9267'); this.scene.fog = new THREE.FogExp2('#d99370', .00037);
    this.camera = new THREE.PerspectiveCamera(65, window.innerWidth / window.innerHeight, .08, 2400);
    this.camera.position.set(-92, 11, 171);
    this.cameraMode = new URLSearchParams(window.location.search).get('camera') === 'top' ? 'top' : 'chase';
    this.clock = new THREE.Clock(); this.raycaster = new THREE.Raycaster(); this.raycaster.far = 80; this.raycaster.firstHitOnly = true;
    this.tmpRay = V3(); this.tmpTarget = V3(); this.tmpLook = V3(); this.tmpRight = V3(); this.tmpForward = V3(); this.tmpCam = V3();
    this.sky = this.makeSky(); this.scene.add(this.sky);
    this.setupLighting();
    this.loader = new GLTFLoader(); this.audio = new EngineAudio();
    this.mode = 'loading'; this.raceMode = 'race'; this.selected = 'speed'; this.track = null; this.roadMesh = null; this.raceCars = []; this.pickups = [];
    this.trackLength = 1365.214; this.startS = 53; this.samples = []; this.checkpoints = []; this.features = []; this.sectorCp = [0, 16, 32];
    this.models = { hero: new Map(), lod: new Map() }; this.raceTime = 0; this.lapStartTime = 0; this.currentLapStart = 0; this.lapTimes = [];
    this.bestLapTime = Infinity; this.lastLapTime = Infinity; this.sectorStartTime = 0; this.sectorTimes = [null, null, null]; this.sectorIndex = 0;
    this.playerProgress = 0; this.expectedCp = 1; this.nitro = .15; this.playerSpeed = 0; this.playerLateral = 0; this.playerLaneVelocity = 0; this.playerDriftYaw = 0;
    this.goTimer = 0;
    this.airY = 0; this.airVelocity = 0; this.airTimer = 0; this.airLaunchedLap = -1; this.jumpImpulse = 7.6; this.shake = 0; this.wrongWay = 0;
    this.keys = new Set(); this.lastTime = performance.now(); this.menuTime = 0; this.countdownTime = 0; this.toastTimer = 0; this.warningTimer = 0;
    this.seed = randomSeed(34489681); this.aiLapTimes = []; this.finished = false; this.pausedFrom = 'race'; this.pickupTimer = 0;
    this.mapCtx = ui.minimap.getContext('2d'); this.mapTrailTime = 0; this.mapScale = .36;
    this.tmpPickupFrame = { position: V3(), tangent: V3(), right: V3(), bank: 0, halfWidth: 6.6 };
    this.tmpAiAhead = { position: V3(), tangent: V3(), right: V3(), bank: 0, halfWidth: 6.6 };
    this.tmpRayDown = V3(0, -1, 0);
    window.addEventListener('resize', () => this.resize());
    window.addEventListener('keydown', (e) => this.onKeyDown(e));
    window.addEventListener('keyup', (e) => this.keys.delete(e.code));
    window.addEventListener('blur', () => { this.keys.clear(); if (this.mode === 'race' || this.mode === 'countdown') this.pauseGame(); });
    document.addEventListener('visibilitychange', () => { if (document.hidden && (this.mode === 'race' || this.mode === 'countdown')) this.pauseGame(); });
    this.bindUI();
  }

  makeSky() {
    const mat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, uniforms: { top: { value: new THREE.Color('#445c78') }, mid: { value: new THREE.Color('#e99567') }, low: { value: new THREE.Color('#efa970') } },
      vertexShader: 'varying vec3 vDir; void main(){ vec4 w=modelMatrix*vec4(position,1.0); vDir=w.xyz-cameraPosition; gl_Position=projectionMatrix*viewMatrix*w; }',
      fragmentShader: 'uniform vec3 top; uniform vec3 mid; uniform vec3 low; varying vec3 vDir; void main(){ float h=normalize(vDir).y; float a=smoothstep(-0.12,0.52,h); vec3 c=mix(low,mid,smoothstep(-0.4,0.08,h)); c=mix(c,top,a); gl_FragColor=vec4(c,1.0); }' });
    const sky = new THREE.Mesh(new THREE.SphereGeometry(1950, 24, 16), mat); sky.frustumCulled = false; sky.renderOrder = -10; return sky;
  }

  setupLighting() {
    this.scene.add(new THREE.HemisphereLight(0xc1ddf5, 0x594135, 1.05));
    const sun = new THREE.DirectionalLight(0xffd3a2, 3.1); sun.position.set(-240, 330, 120); sun.castShadow = true;
    sun.shadow.mapSize.set(1536, 1536); sun.shadow.camera.left = -95; sun.shadow.camera.right = 95; sun.shadow.camera.top = 95; sun.shadow.camera.bottom = -95; sun.shadow.camera.near = 25; sun.shadow.camera.far = 600; sun.shadow.bias = -.00018; sun.shadow.normalBias = .03;
    this.scene.add(sun); this.scene.add(sun.target);
    const fill = new THREE.DirectionalLight(0x79bcff, 1.25); fill.position.set(170, 140, -210); this.scene.add(fill);
    const warm = new THREE.PointLight(0xff9757, 1.8, 850); warm.position.set(140, 280, 260); this.scene.add(warm);
    const disc = new THREE.Mesh(new THREE.SphereGeometry(39, 28, 20), new THREE.MeshBasicMaterial({ color: '#ffca91' })); disc.position.set(410, 235, -1060); this.scene.add(disc);
    const halo = new THREE.Mesh(new THREE.SphereGeometry(58, 24, 18), new THREE.MeshBasicMaterial({ color: '#ffaf72', transparent: true, opacity: .12, depthWrite: false })); halo.position.copy(disc.position); this.scene.add(halo);
  }

  bindUI() {
    document.querySelectorAll('.car-card').forEach((button) => button.addEventListener('click', () => {
      this.selected = button.dataset.car || 'speed'; document.querySelectorAll('.car-card').forEach((c) => c.classList.toggle('selected', c === button)); this.updateVehicleLabel();
    }));
    $('start-race').addEventListener('click', () => this.beginCountdown('race'));
    $('time-trial').addEventListener('click', () => this.beginCountdown('time-trial'));
    $('resume-race').addEventListener('click', () => this.resume()); $('restart-race').addEventListener('click', () => this.beginCountdown(this.raceMode));
    $('back-menu').addEventListener('click', () => this.returnToMenu()); $('race-again').addEventListener('click', () => this.beginCountdown(this.raceMode));
    $('results-menu').addEventListener('click', () => this.returnToMenu()); ui.mute.addEventListener('click', () => this.toggleMute());
  }

  async init() {
    const local = (file) => new URL(file, window.location.href).href;
    const json = async (file) => { const res = await fetch(local(file)); if (!res.ok) throw new Error(`Could not load ${file} (${res.status})`); return res.json(); };
    const glb = async (file) => new Promise((resolve, reject) => this.loader.load(local(file), (g) => resolve(g), undefined, (e) => reject(new Error(`Could not load ${file}: ${e?.message || 'asset error'}`))));
    try {
      ui.loadingText.textContent = 'LOADING SUNSET COAST CIRCUIT';
      const [centerline, variants, track, road, world, heroSpeed, heroBalanced, heroDrift, lodSpeed, lodBalanced, lodDrift] = await Promise.all([
        json('./assets/track-centerline.json'), json('./assets/buggy-variants.json'), glb('./assets/track.glb'), glb('./assets/track-collision.glb'), glb('./assets/world.glb'),
        glb('./assets/vehicles/buggy.glb'), glb('./assets/vehicles/buggy-balanced.glb'), glb('./assets/vehicles/buggy-drift.glb'),
        glb('./assets/vehicles/buggy-lod1.glb'), glb('./assets/vehicles/buggy-balanced-lod1.glb'), glb('./assets/vehicles/buggy-drift-lod1.glb'),
      ]);
      if (!centerline.samples || centerline.samples.length !== 1200 || !centerline.checkpoints || centerline.checkpoints.length !== 48) throw new Error('Track route metadata is incomplete');
      this.trackLength = centerline.length_m; this.startS = centerline.start_finish_s_m; this.samples = centerline.samples; this.checkpoints = centerline.checkpoints.slice().sort((a, b) => a.id - b.id); this.features = centerline.features || [];
      this.metadata = variants.variants;
      for (const entry of this.metadata) if (variantMeta[entry.id]) Object.assign(variantMeta[entry.id], entry);
      this.renderGarageStats();
      for (const [key, model] of [['speed', heroSpeed], ['balanced', heroBalanced], ['drift', heroDrift]]) this.models.hero.set(key, model.scene);
      for (const [key, model] of [['speed', lodSpeed], ['balanced', lodBalanced], ['drift', lodDrift]]) this.models.lod.set(key, model.scene);
      this.installWorld(world.scene); this.installTrack(track.scene); this.installCollision(road.scene); this.createPickups(); this.setupCars();
      this.positionGrid(); this.mode = 'menu'; this.updateVehicleLabel(); this.updateMinimap(); this.updateHud(true);
      ui.loading.classList.add('ready'); window.setTimeout(() => { ui.loading.hidden = true; }, 520);
      ui.status.textContent = 'Sunset Apex GP ready. Choose a buggy and start.';
      this.lastTime = performance.now(); requestAnimationFrame((t) => this.frame(t));
    } catch (error) {
      console.error(error); ui.loadingText.textContent = `ASSET LOAD ERROR · ${error.message}`; ui.loadingText.style.color = '#ff8b76';
      $('loading').querySelector('.loading-track').hidden = true;
      ui.status.textContent = `Game could not start: ${error.message}`;
    }
  }

  installWorld(root) {
    root.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = true; if (o.material) { const mats = Array.isArray(o.material) ? o.material : [o.material]; for (const mat of mats) { if (mat.map) mat.map.colorSpace = THREE.SRGBColorSpace; mat.needsUpdate = true; } } } });
    this.scene.add(root);
  }

  installTrack(root) {
    root.traverse((o) => { if (o.isMesh) { o.castShadow = false; o.receiveShadow = true; if (o.material) { const mats = Array.isArray(o.material) ? o.material : [o.material]; for (const mat of mats) { if (mat.map) mat.map.colorSpace = THREE.SRGBColorSpace; } } } });
    this.scene.add(root);
  }

  installCollision(root) {
    root.updateMatrixWorld(true);
    root.traverse((o) => {
      if (!o.isMesh) return;
      const geometry = o.geometry.clone(); geometry.applyMatrix4(o.matrixWorld); geometry.computeBoundingSphere();
      this.roadMesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })); this.roadMesh.name = 'RAYCAST_DRIVE_SURFACE'; this.roadMesh.visible = false;
    });
    if (!this.roadMesh) throw new Error('track-collision.glb has no drive surface mesh');
    this.roadMesh.updateMatrixWorld(true);
  }

  createPickups() {
    const ringGeo = new THREE.TorusGeometry(.77, .065, 10, 24); const coreGeo = new THREE.OctahedronGeometry(.38, 1);
    const ringMat = new THREE.MeshStandardMaterial({ color: '#ffd780', emissive: '#ff9b42', emissiveIntensity: 2.4, metalness: .56, roughness: .24 });
    const coreMat = new THREE.MeshStandardMaterial({ color: '#fff3ca', emissive: '#ffbb56', emissiveIntensity: 1.9, metalness: .3, roughness: .22 });
    for (let i = 0; i < 12; i++) {
      const progress = 74 + i * 108.5; const lane = i % 2 ? 2.25 : -2.25;
      const group = new THREE.Group(); const ring = new THREE.Mesh(ringGeo, ringMat); ring.rotation.x = Math.PI / 2; group.add(ring); const core = new THREE.Mesh(coreGeo, coreMat); group.add(core);
      const light = new THREE.PointLight('#ffb654', .75, 9, 2); light.position.y = .5; group.add(light); group.visible = false; this.scene.add(group);
      this.pickups.push({ progress, lane, mesh: group, collectedLap: -99, phase: i * .63 });
    }
  }

  setupCars() {
    this.raceCars = [];
    const selectedMeta = variantMeta[this.selected];
    this.raceCars.push(this.createCar('player', 'YOU', selectedMeta, true, false, 1));
    for (let i = 0; i < aiRoster.length; i++) { const r = aiRoster[i]; this.raceCars.push(this.createCar(`ai-${i}`, r.name, variantMeta[r.variant], false, true, r.skill)); }
    for (const car of this.raceCars) { this.scene.add(car.root); car.root.visible = true; }
  }

  createCar(id, name, meta, player, ai, skill) {
    const root = new THREE.Group(); root.name = `CAR_${id.toUpperCase()}`; root.rotation.order = 'YXZ';
    const visual = (player ? this.models.hero : this.models.lod).get(meta.id).clone(true); visual.name = `${id}__${player ? 'HERO' : 'LOD1'}`;
    visual.traverse((o) => { if (o.isMesh) { o.castShadow = player || ai; o.receiveShadow = true; if (!player) { o.castShadow = false; } } }); root.add(visual);
    const wheels = { front: [], rear: [] };
    visual.traverse((o) => { if (/WHEEL_F[LR]__ROTATE_LOCAL_X/.test(o.name)) wheels.front.push(o); else if (/WHEEL_R[LR]__ROTATE_LOCAL_X/.test(o.name)) wheels.rear.push(o); });
    const car = { id, name, meta, player, ai, skill, root, visual, wheels, progress: 0, lane: 0, speed: 0, laneVelocity: 0, yawDrift: 0, airY: 0, airVelocity: 0, airTimer: 0, launchLap: -1,
      position: V3(), tangent: V3(1, 0, 0), right: V3(0, 0, 1), roadHeight: 0, bank: 0, pitch: 0, trail: [], trailClock: 0, finishedAt: Infinity, lap: 0, rng: randomSeed((id.length * 982451653 + (ai ? Math.round(skill * 100) : 29)) | 0) };
    if (player) { this.playerCar = car; car.speed = this.playerSpeed; }
    return car;
  }

  rebuildPlayerModel() {
    const old = this.playerCar; if (!old) return;
    const fresh = this.createCar('player', 'YOU', variantMeta[this.selected], true, false, 1);
    old.root.parent?.remove(old.root); this.scene.add(fresh.root); this.playerCar = fresh; this.raceCars[0] = fresh;
  }

  positionOnTrack(s, lane, out) {
    const count = this.samples.length; const f = mod(s, this.trackLength) / this.trackLength * count; const i = Math.floor(f) % count; const t = f - Math.floor(f);
    const a = this.samples[i], b = this.samples[(i + 1) % count];
    const ax = a.position[0], ay = a.position[2], az = -a.position[1]; const bx = b.position[0], by = b.position[2], bz = -b.position[1];
    out.position.set(lerp(ax, bx, t), lerp(ay, by, t), lerp(az, bz, t));
    const ta = a.tangent, tb = b.tangent;
    out.tangent.set(lerp(ta[0], tb[0], t), lerp(ta[2], tb[2], t), -lerp(ta[1], tb[1], t)).normalize();
    out.bank = lerp(a.bank_rad || 0, b.bank_rad || 0, t);
    out.halfWidth = lerp(a.half_width || 6.6, b.half_width || 6.6, t);
    out.right.set(out.tangent.z, 0, -out.tangent.x).normalize();
    out.position.addScaledVector(out.right, lane);
    return out;
  }

  surfaceY(x, z, estimateY) {
    this.tmpRay.set(x, estimateY + 42, z); this.raycaster.set(this.tmpRay, this.tmpRayDown);
    const hit = this.raycaster.intersectObject(this.roadMesh, false)[0];
    return hit ? hit.point.y : null;
  }

  positionGrid() {
    this.raceCars.forEach((car, i) => { car.progress = i === 0 ? 0 : -Math.ceil(i / 2) * 7.4; car.lane = i === 0 ? 0 : (i % 2 ? -2.05 : 2.05); car.speed = 0; car.laneVelocity = 0; car.yawDrift = 0; car.trail.length = 0; car.finishedAt = Infinity; car.lap = 0; car.launchLap = -1; car.airY = 0; car.airVelocity = 0; car.airTimer = 0; });
    this.playerProgress = 0; this.playerSpeed = 0; this.playerLateral = 0; this.playerLaneVelocity = 0; this.playerDriftYaw = 0; this.airY = 0; this.airVelocity = 0; this.airTimer = 0; this.airLaunchedLap = -1; this.nitro = .15; this.raceTime = 0; this.lapStartTime = 0; this.lapTimes.length = 0; this.bestLapTime = Infinity; this.lastLapTime = Infinity; this.sectorStartTime = 0; this.sectorTimes = [null, null, null]; this.sectorIndex = 0; this.expectedCp = 1; this.wrongWay = 0; this.finished = false; this.pickups.forEach((p) => { p.collectedLap = -99; });
    for (const car of this.raceCars) this.syncCar(car, 0);
    this.pickups.forEach((p) => p.mesh.visible = false);
  }

  syncCar(car, dt) {
    const p = car.player ? this.playerProgress : car.progress;
    const lane = car.player ? this.playerLateral : car.lane;
    const s = this.startS + p;
    const frame = this.positionOnTrack(s, lane, car);
    car.position.copy(frame.position); car.tangent.copy(frame.tangent); car.right.copy(frame.right); car.bank = frame.bank; car.pitch = Math.asin(clamp(frame.tangent.y, -.48, .48));
    const ground = this.surfaceY(car.position.x, car.position.z, car.position.y);
    car.roadHeight = ground == null ? car.position.y : ground;
    let bounce = 0;
    if (car.player && this.airY > 0) bounce = this.airY;
    else if (car.ai && car.airY > 0) bounce = car.airY;
    const bumpy = this.inFeature(s, 'BUMPY COAST', 112);
    const bump = bumpy ? (Math.sin(p * 1.9) * .055 + Math.sin(p * 4.1 + .3) * .035) * clamp(Math.abs(car.speed) / 24, 0, 1) : 0;
    car.root.position.set(car.position.x, car.roadHeight + bounce + bump, car.position.z);
    const driftYaw = car.player ? this.playerDriftYaw : car.yawDrift;
    const yaw = Math.atan2(-car.tangent.x, -car.tangent.z) + driftYaw;
    car.root.rotation.set(car.pitch, yaw, -car.bank * .84, 'YXZ');
    const spin = car.speed * dt / .62;
    for (const wheel of [...car.wheels.front, ...car.wheels.rear]) wheel.rotation.x += spin;
    for (const wheel of car.wheels.front) wheel.rotation.y = car.player ? clamp(this.keys.has('ArrowLeft') || this.keys.has('KeyA') ? .28 : this.keys.has('ArrowRight') || this.keys.has('KeyD') ? -.28 : 0, -.32, .32) : 0;
    return frame;
  }

  inFeature(s, key, width) {
    const target = this.features.find((f) => String(f.name).toUpperCase().includes(key));
    if (!target) return false;
    return mod(s - target.s_m, this.trackLength) < width;
  }

  featureAt(s) {
    if (!this.features.length) return 'SUNSET COAST';
    let active = null, best = Infinity;
    for (const f of this.features) { const d = mod(s - f.s_m, this.trackLength); if (d < best) { best = d; active = f; } }
    return best < 250 && active ? active.name : 'COASTAL RUN';
  }

  beginCountdown(mode) {
    this.audio.start(); this.audio.context?.resume?.(); this.rebuildPlayerModel(); this.raceMode = mode; this.positionGrid();
    this.raceCars.forEach((c, i) => { c.root.visible = mode !== 'time-trial' || i === 0; });
    ui.menu.hidden = true; ui.pause.hidden = true; ui.results.hidden = true; ui.hud.hidden = false; ui.warning.textContent = '';
    this.mode = 'countdown'; this.countdownTime = 3.25; this.finished = false; this.toast('GREEN LIGHT INCOMING', null);
    this.updateHud(true); this.lastTime = performance.now();
  }

  pauseGame() {
    if (this.mode !== 'race' && this.mode !== 'countdown') return;
    this.pausedFrom = this.mode; this.mode = 'paused'; ui.pause.hidden = false; ui.status.textContent = 'Race paused'; this.keys.clear();
  }
  resume() { if (this.mode !== 'paused') return; ui.pause.hidden = true; this.mode = this.pausedFrom === 'countdown' ? 'countdown' : 'race'; this.lastTime = performance.now(); ui.status.textContent = 'Race resumed'; }
  returnToMenu() { this.mode = 'menu'; ui.hud.hidden = true; ui.pause.hidden = true; ui.results.hidden = true; ui.menu.hidden = false; this.keys.clear(); this.positionGrid(); this.raceCars.forEach((c, i) => c.root.visible = i === 0); this.lastTime = performance.now(); }

  onKeyDown(e) {
    const handled = ['ArrowUp','ArrowDown','ArrowLeft','ArrowRight','KeyW','KeyA','KeyS','KeyD','Space','ShiftLeft','ShiftRight','KeyR','KeyP','Escape','KeyM','KeyC'];
    if (handled.includes(e.code)) e.preventDefault();
    if (e.repeat) return;
    if (e.code === 'KeyM') { this.toggleMute(); return; }
    if (e.code === 'KeyC') { this.toggleCamera(); return; }
    if ((e.code === 'KeyP' || e.code === 'Escape') && (this.mode === 'race' || this.mode === 'countdown')) { this.pauseGame(); return; }
    if ((e.code === 'KeyP' || e.code === 'Escape') && this.mode === 'paused') { this.resume(); return; }
    if (e.code === 'KeyR' && (this.mode === 'race' || this.mode === 'paused')) { this.resetCar(); return; }
    if (this.mode === 'race') this.keys.add(e.code);
  }
  toggleMute() { const muted = this.audio.toggle(); ui.mute.textContent = muted ? '×' : '♫'; ui.mute.setAttribute('aria-label', muted ? 'Unmute sound' : 'Mute sound'); }

  resetCar() {
    this.playerLateral = 0; this.playerLaneVelocity = 0; this.playerSpeed = Math.max(0, this.playerSpeed * .35); this.playerDriftYaw = 0; this.airY = 0; this.airVelocity = 0; this.airTimer = 0;
    this.syncCar(this.playerCar, 0); this.toast('CAR RESET · TRACK POSITION RETAINED');
  }

  toast(message, duration = 1.65) { ui.toast.textContent = message; ui.toast.classList.add('show'); this.toastTimer = duration; this.toastStartedAt = performance.now(); }

  updateRace(dt) {
    if (this.goTimer > 0) { this.goTimer = Math.max(0, this.goTimer - dt); if (this.goTimer === 0) ui.countdown.hidden = true; }
    if (this.mode !== 'race') return;
    this.raceTime += dt;
    const car = this.playerCar; const meta = car.meta; const s = this.startS + this.playerProgress;
    const steering = (this.keys.has('ArrowRight') || this.keys.has('KeyD') ? 1 : 0) - (this.keys.has('ArrowLeft') || this.keys.has('KeyA') ? 1 : 0);
    const forward = this.keys.has('ArrowUp') || this.keys.has('KeyW'); const reverse = this.keys.has('ArrowDown') || this.keys.has('KeyS');
    const boostRequest = this.keys.has('Space') || this.keys.has('ShiftLeft') || this.keys.has('ShiftRight');
    const bumpy = this.inFeature(s, 'BUMPY COAST', 112); const grip = meta.grip * (bumpy ? .76 : 1);
    const slip = this.slipstream();
    const boosting = boostRequest && this.nitro > .015;
    const maxForward = meta.top_speed_kmh / 3.6 + (boosting ? 8.2 : 0) + (slip ? 3.4 : 0);
    if (forward) this.playerSpeed += 23.5 * meta.acceleration * (boosting ? 1.62 : slip ? 1.2 : 1) * dt;
    else if (reverse && this.playerSpeed > 0) this.playerSpeed -= 31 * dt;
    else if (reverse) this.playerSpeed -= 11 * dt;
    else this.playerSpeed = damp(this.playerSpeed, 0, this.playerSpeed > 0 ? 1.15 : 1.8, dt);
    this.playerSpeed = clamp(this.playerSpeed, -6.8, maxForward);
    if (boosting && forward) this.nitro = Math.max(0, this.nitro - .47 * dt);

    const absSpeed = Math.abs(this.playerSpeed);
    const gripScale = clamp(grip, .55, 1.2);
    const steerScale = (1.3 + absSpeed * .13) * gripScale;
    this.playerLaneVelocity = damp(this.playerLaneVelocity, steering * steerScale, steering ? 8 : 5.2, dt);
    this.playerLateral += this.playerLaneVelocity * dt;
    const laneLimit = 9.25;
    if (this.playerLateral > laneLimit || this.playerLateral < -laneLimit) { this.playerLateral = clamp(this.playerLateral, -laneLimit, laneLimit); this.playerLaneVelocity *= -.18; }
    const onAsphalt = Math.abs(this.playerLateral) <= 6.45;
    if (!onAsphalt) this.playerSpeed = damp(this.playerSpeed, Math.sign(this.playerSpeed) * Math.min(absSpeed, 19), 1.1, dt);

    const drift = steering !== 0 && absSpeed > 13 ? clamp(Math.abs(this.playerLaneVelocity) / (8.6 * gripScale), 0, 1) : 0;
    const driftYawTarget = steering * drift * (meta.id === 'drift' ? .235 : .17);
    this.playerDriftYaw = damp(this.playerDriftYaw, driftYawTarget, drift ? 3.7 : 5.5, dt);
    if (drift > .18 && forward && this.playerSpeed > 10) this.nitro = Math.min(1, this.nitro + drift * .118 * meta.drift * dt);

    const previous = this.playerProgress;
    this.playerProgress += this.playerSpeed * dt;
    if (this.playerProgress < 0) this.playerProgress = Math.max(-5.5, this.playerProgress);
    this.advanceCheckpoints(previous, this.playerProgress);
    this.checkLap(previous, this.playerProgress);
    this.checkPickups();
    this.updateAi(dt);
    this.updateAir(dt, s);
    this.syncCar(car, dt);
    this.updateBumpsAndCamera(dt, bumpy, drift);
    this.updateWarning(dt);
    this.updateHud(false, slip, boosting);
    this.audio.update(this.playerSpeed, boosting);
  }

  slipstream() {
    if (this.raceMode === 'time-trial') return false;
    for (let i = 1; i < this.raceCars.length; i++) {
      const other = this.raceCars[i]; const gap = other.progress - this.playerProgress;
      if (gap > 3.7 && gap < 27 && Math.abs(other.lane - this.playerLateral) < 3.5) return true;
    }
    return false;
  }

  updateAi(dt) {
    if (this.raceMode === 'time-trial') return;
    const sorted = this.raceCars.slice().sort((a, b) => b.progress - a.progress);
    const lead = sorted[0]?.progress ?? this.playerProgress;
    for (let i = 1; i < this.raceCars.length; i++) {
      const car = this.raceCars[i]; const s = this.startS + car.progress;
      this.positionOnTrack(s + 8, 0, this.tmpAiAhead); const ahead = this.tmpAiAhead.tangent;
      const at = this.positionOnTrack(s, 0, car); const aheadYaw = Math.acos(clamp(at.tangent.dot(ahead), -1, 1));
      const turnPenalty = clamp(aheadYaw * 2.8, 0, .18);
      const rubber = clamp((lead - car.progress - 18) / 550, -.018, .065);
      const target = car.meta.top_speed_kmh / 3.6 * car.skill * (1 - turnPenalty) * (1 + rubber);
      const playerGap = car.progress - this.playerProgress;
      const avoid = Math.abs(playerGap) < 9 ? Math.sign(car.lane || (i % 2 ? -1 : 1)) * 2.4 : 0;
      const wantedLane = clamp(Math.sin(car.progress * .018 + i * 1.7) * .62 + (i % 2 ? -1.5 : 1.5) + avoid, -4.4, 4.4);
      car.lane = damp(car.lane, wantedLane, 1.25, dt);
      car.speed = damp(car.speed, target, car.speed < target ? 1.75 : 1.15, dt);
      car.yawDrift = damp(car.yawDrift, Math.sin(car.progress * .025 + i) * .023, .9, dt);
      const old = car.progress; car.progress += car.speed * dt;
      if (car.progress < old) car.progress = old;
      if (car.progress >= 3 * this.trackLength && car.finishedAt === Infinity) car.finishedAt = this.raceTime;
      if (this.mapTrailTime <= 0) { car.trail.push(car.position.clone()); if (car.trail.length > 12) car.trail.shift(); }
      this.syncCar(car, dt);
    }
    if (this.mapTrailTime <= 0) this.mapTrailTime = .22;
    else this.mapTrailTime -= dt;
  }

  advanceCheckpoints(oldProgress, newProgress) {
    if (newProgress <= oldProgress) return;
    let safety = 0;
    while (safety++ < 3) {
      const cp = this.checkpoints[this.expectedCp]; const local = mod(cp.s_m - this.startS, this.trackLength);
      const worldGate = Math.floor(oldProgress / this.trackLength) * this.trackLength + local;
      const next = worldGate <= oldProgress + .01 ? worldGate + this.trackLength : worldGate;
      if (newProgress + .01 < next) break;
      this.expectedCp = (this.expectedCp + 1) % this.checkpoints.length;
      const passedId = cp.id;
      if (passedId === this.sectorCp[1] || passedId === this.sectorCp[2] || passedId === this.sectorCp[0]) {
        const index = passedId === this.sectorCp[1] ? 0 : passedId === this.sectorCp[2] ? 1 : 2;
        this.sectorTimes[index] = this.raceTime - this.sectorStartTime; this.sectorStartTime = this.raceTime; this.sectorIndex = (index + 1) % 3;
      }
      if (passedId % 8 === 0) this.toast(`CHECKPOINT ${String(passedId + 1).padStart(2, '0')} / 48`);
    }
  }

  checkLap(oldProgress, newProgress) {
    const oldLap = Math.max(0, Math.floor(Math.max(0, oldProgress) / this.trackLength));
    const newLap = Math.max(0, Math.floor(Math.max(0, newProgress) / this.trackLength));
    if (newLap <= oldLap) return;
    for (let lap = oldLap; lap < newLap; lap++) {
      const lapTime = this.raceTime - this.lapStartTime; this.lapStartTime = this.raceTime; this.lastLapTime = lapTime; this.bestLapTime = Math.min(this.bestLapTime, lapTime); this.lapTimes.push(lapTime);
      this.sectorStartTime = this.raceTime; this.sectorIndex = 0; this.sectorTimes = [null, null, null]; this.toast(`LAP ${lap + 1} COMPLETE · ${fmt(lapTime)}`);
      if (lap + 1 >= 3) { this.finishRace(); break; }
    }
  }

  updateAir(dt, s) {
    const player = this.playerCar; const p = this.playerProgress; const feature = this.features.find((f) => String(f.name).toUpperCase().includes('BLIND CREST'));
    if (feature) {
      const launchP = mod(feature.s_m + 11 - this.startS, this.trackLength) + Math.floor(p / this.trackLength) * this.trackLength;
      const thisLap = Math.floor(Math.max(0, p) / this.trackLength);
      if (p >= launchP && p < launchP + 2.8 && this.airLaunchedLap !== thisLap && this.playerSpeed > 24) { this.airVelocity = this.jumpImpulse; this.airTimer = .78; this.airLaunchedLap = thisLap; this.shake = Math.max(this.shake, .34); this.toast('BLIND CREST · AIRBORNE'); }
    }
    if (this.airY > 0 || this.airVelocity > 0) {
      this.airTimer = Math.max(0, this.airTimer - dt); this.airVelocity -= 18.5 * dt; this.airY = Math.max(0, this.airY + this.airVelocity * dt);
      if (this.airY === 0) { this.airVelocity = 0; this.shake = Math.max(this.shake, .24); }
    }
    player.airY = this.airY;
  }

  checkPickups() {
    if (this.playerProgress < 0) return;
    const p = mod(this.playerProgress, this.trackLength); const lap = Math.floor(this.playerProgress / this.trackLength);
    for (const pickup of this.pickups) {
      if (pickup.collectedLap === lap) continue;
      const ahead = mod(pickup.progress - p, this.trackLength);
      if (ahead < 1.8 && Math.abs(pickup.lane - this.playerLateral) < 2.15) { pickup.collectedLap = lap; this.nitro = Math.min(1, this.nitro + .32); this.toast('NITRO CANISTER +32%'); }
    }
  }

  updateWarning(dt) {
    if (this.playerSpeed < -1.7) this.wrongWay = Math.min(3, this.wrongWay + dt); else this.wrongWay = Math.max(0, this.wrongWay - dt * 1.6);
    if (this.wrongWay > .36) { ui.warning.textContent = 'WRONG WAY'; ui.warning.classList.add('danger'); }
    else if (Math.abs(this.playerLateral) > 6.7) { ui.warning.textContent = 'OFF TRACK · SLOW DOWN'; ui.warning.classList.add('danger'); }
    else if (this.airY > .28) { ui.warning.textContent = 'AIRBORNE'; ui.warning.classList.remove('danger'); }
    else { ui.warning.textContent = ''; ui.warning.classList.remove('danger'); }
  }

  updateBumpsAndCamera(dt, bumpy, drift) {
    if (this.cameraMode === 'top') { this.updateTopDownCamera(); return; }
    const bump = bumpy ? Math.abs(Math.sin(this.playerProgress * 3.2)) * .2 : 0;
    this.shake = Math.max(bump, this.shake - dt * 1.5);
    const player = this.playerCar; const fwd = player.tangent;
    this.tmpTarget.copy(player.root.position).addScaledVector(UP, 2.15 + this.airY * .12);
    this.tmpCam.set(-fwd.x * (9.4 + Math.max(0, this.playerSpeed) * .12) + player.right.x * this.playerDriftYaw * 3.2, 4.5 + this.airY * .26, -fwd.z * (9.4 + Math.max(0, this.playerSpeed) * .12) + player.right.z * this.playerDriftYaw * 3.2);
    this.tmpTarget.add(this.tmpCam); this.tmpTarget.x += Math.sin(this.raceTime * 37) * this.shake; this.tmpTarget.y += Math.sin(this.raceTime * 48) * this.shake * .54;
    this.camera.position.lerp(this.tmpTarget, 1 - Math.exp(-dt * (bumpy ? 3.8 : 3.1)));
    this.tmpLook.copy(player.root.position).addScaledVector(fwd, 7 + Math.max(0, this.playerSpeed) * .15).addScaledVector(UP, 1.35 + this.airY * .14);
    this.camera.lookAt(this.tmpLook);
    const targetFov = 63 + clamp(this.playerSpeed / 60, 0, 1) * 10 + (drift > .4 ? 2 : 0);
    this.camera.fov = damp(this.camera.fov, targetFov, 2, dt); this.camera.updateProjectionMatrix();
    this.camera.rotation.z += this.playerDriftYaw * .23;
  }

  updateMenuCamera(dt) {
    this.menuTime += dt; const player = this.playerCar; if (!player) return;
    if (this.cameraMode === 'top') { this.updateTopDownCamera(); return; }
    const angle = this.menuTime * .055; const p = player.root.position;
    this.camera.position.set(p.x + Math.sin(angle) * 24, p.y + 10 + Math.sin(angle * .7) * 2, p.z + Math.cos(angle) * 24);
    this.camera.lookAt(p.x, p.y + .45, p.z); this.camera.fov = 57; this.camera.updateProjectionMatrix();
  }

  updateTopDownCamera() {
    const player = this.playerCar; if (!player) return;
    const p = player.root.position, f = player.tangent;
    this.camera.position.set(p.x, p.y + 105, p.z);
    this.camera.up.set(f.x, 0, f.z).normalize();
    this.camera.lookAt(p.x, p.y, p.z);
    this.camera.fov = 65; this.camera.updateProjectionMatrix();
  }

  toggleCamera() {
    this.cameraMode = this.cameraMode === 'top' ? 'chase' : 'top';
    if (this.cameraMode === 'top') this.updateTopDownCamera();
    else this.camera.up.copy(UP);
  }

  updatePickups(dt) {
    const p = mod(this.playerProgress, this.trackLength);
    for (const pickup of this.pickups) {
      const active = pickup.collectedLap !== Math.floor(Math.max(0, this.playerProgress) / this.trackLength) && mod(pickup.progress - p, this.trackLength) > 0 && mod(pickup.progress - p, this.trackLength) < 100;
      pickup.mesh.visible = active && (this.mode === 'race' || this.mode === 'countdown');
      if (!pickup.mesh.visible) continue;
      const frame = this.positionOnTrack(this.startS + pickup.progress, pickup.lane, this.tmpPickupFrame);
      const y = this.surfaceY(frame.position.x, frame.position.z, frame.position.y);
      pickup.mesh.position.set(frame.position.x, (y ?? frame.position.y) + .93 + Math.sin(this.raceTime * 2.4 + pickup.phase) * .09, frame.position.z);
      pickup.mesh.rotation.y += dt * .55;
    }
  }

  standings() { return this.raceCars.filter((c) => c.root.visible).slice().sort((a, b) => b.progress - a.progress || a.finishedAt - b.finishedAt); }

  updateHud(initial, slip = false, boosting = false) {
    if (!this.playerCar) return;
    const car = this.playerCar; const progress = Math.max(0, this.playerProgress); const lapIndex = Math.floor(progress / this.trackLength); const lapShown = Math.min(3, lapIndex + 1); const place = this.standings().findIndex((c) => c.player) + 1;
    ui.lap.textContent = `LAP ${lapShown} / 3`; ui.place.innerHTML = ordinal(place || 1); ui.lapClock.textContent = fmt(this.raceTime - this.lapStartTime);
    ui.delta.textContent = Number.isFinite(this.bestLapTime) ? `BEST ${fmt(this.bestLapTime)}` : 'BEST —';
    const currentS = mod(this.startS + this.playerProgress, this.trackLength);
    ui.event.textContent = this.featureAt(currentS).toUpperCase(); ui.sector.textContent = `SECTOR 0${this.sectorIndex + 1}`;
    ui.remaining.textContent = this.raceMode === 'time-trial' ? 'TIME TRIAL' : `${Math.max(0, 3 - lapIndex)} LAPS`;
    ui.split.forEach((el, i) => el.textContent = this.sectorTimes[i] == null ? '—' : fmt(this.sectorTimes[i]));
    ui.lastLap.textContent = Number.isFinite(this.lastLapTime) ? fmt(this.lastLapTime) : '—'; ui.bestLap.textContent = Number.isFinite(this.bestLapTime) ? fmt(this.bestLapTime) : '—';
    const kmh = Math.round(Math.abs(this.playerSpeed) * 3.6); ui.speed.textContent = String(kmh);
    ui.gear.textContent = this.playerSpeed < -1 ? 'R' : this.playerSpeed < 1.4 ? 'N' : String(clamp(Math.floor(kmh / 35) + 1, 1, 6));
    ui.speedFill.style.width = `${clamp(kmh / car.meta.top_speed_kmh * 100, 0, 100)}%`; ui.vehicle.textContent = `${car.meta.number} · ${car.meta.name}`; ui.slip.textContent = slip ? 'SLIPSTREAM' : boosting ? 'BOOST' : '';
    ui.nitro.textContent = `${Math.round(this.nitro * 100)}%`; ui.nitroFill.style.width = `${this.nitro * 100}%`; ui.nitroHint.textContent = boosting ? 'BOOST ACTIVE' : 'DRIFT TO CHARGE · SHIFT / SPACE';
    ui.checkpoint.textContent = `${String(this.expectedCp + 1).padStart(2, '0')} / 48`; ui.progress.textContent = `LAP ${String(Math.floor((progress % this.trackLength) / this.trackLength * 100)).padStart(2, '0')}%`;
    ui.lapFill.style.width = `${(progress / this.trackLength * 100) % 100}%`;
    ui.mapElevation.textContent = `ELEV ${String(Math.round(car.roadHeight)).padStart(2, '0')} M`;
    const order = this.standings(); const leader = order[0]?.progress || 0;
    ui.standings.innerHTML = order.map((c, i) => `<li class="${c.player ? 'player' : ''}"><span class="rank">${String(i + 1).padStart(2, '0')}</span><span class="driver">${c.player ? 'YOU' : c.name}</span><span class="gap">${i === 0 ? 'LEAD' : `+${Math.max(0, Math.round(leader - c.progress))}m`}</span></li>`).join('');
    if (this.toastTimer > 0) { this.toastTimer = Math.max(0, this.toastTimer - (performance.now() - this.toastStartedAt) / 1000); this.toastStartedAt = performance.now(); if (!this.toastTimer) ui.toast.classList.remove('show'); }
    if (!initial && this.mode === 'race') this.updateMinimap();
  }

  updateMinimap() {
    if (!this.mapCtx || !this.samples.length || !this.playerCar) return;
    const ctx = this.mapCtx, w = ui.minimap.width, h = ui.minimap.height, cx = w / 2, cy = h / 2;
    ctx.clearRect(0, 0, w, h); ctx.fillStyle = 'rgba(11,16,24,.58)'; ctx.fillRect(0, 0, w, h);
    const p = this.playerCar.position, forward = this.playerCar.tangent, right = this.playerCar.right;
    this.mapScale = damp(this.mapScale, this.playerSpeed > 38 ? .42 : this.playerSpeed > 17 ? .38 : .32, 2, .016);
    const viewRadiusM = 365, count = this.samples.length;
    const viewRange = Math.ceil(viewRadiusM / (this.trackLength / count));
    const xy = (sample) => { const dx = sample.position[0] - p.x, dy = sample.position[2] - p.y, dz = -sample.position[1] - p.z; return [cx + (dx * right.x + dz * right.z) * this.mapScale, cy - (dx * forward.x + dy * forward.y + dz * forward.z) * this.mapScale]; };
    const elevationColor = (y) => y > 17 ? '#e6c59d' : y > 10 ? '#a9d0c5' : '#70a9ae';
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    const centerIndex = Math.round(mod(this.startS + this.playerProgress, this.trackLength) / this.trackLength * count) % count;
    for (let k = -viewRange; k < viewRange; k++) {
      const a = this.samples[mod(centerIndex + k, count)], b = this.samples[mod(centerIndex + k + 1, count)]; const pa = xy(a), pb = xy(b);
      if ((pa[0] < -8 && pb[0] < -8) || (pa[0] > w + 8 && pb[0] > w + 8) || (pa[1] < -8 && pb[1] < -8) || (pa[1] > h + 8 && pb[1] > h + 8)) continue;
      ctx.strokeStyle = 'rgba(255,223,188,.16)'; ctx.lineWidth = 9; ctx.beginPath(); ctx.moveTo(pa[0], pa[1]); ctx.lineTo(pb[0], pb[1]); ctx.stroke();
      ctx.strokeStyle = elevationColor((a.position[1] + b.position[1]) * .5); ctx.lineWidth = 4.1; ctx.beginPath(); ctx.moveTo(pa[0], pa[1]); ctx.lineTo(pb[0], pb[1]); ctx.stroke();
      ctx.strokeStyle = 'rgba(14,23,32,.86)'; ctx.lineWidth = 1.1; ctx.beginPath(); ctx.moveTo(pa[0], pa[1]); ctx.lineTo(pb[0], pb[1]); ctx.stroke();
    }
    const next = this.checkpoints[this.expectedCp]; if (next) {
      const cpP = mod(next.s_m - this.startS, this.trackLength); const cpFrame = this.positionOnTrack(this.startS + cpP, 0, this.tmpMapFrame || (this.tmpMapFrame = { position: V3(), tangent: V3(), right: V3(), bank: 0, halfWidth: 0 }));
      const mapPoint = [cx + ((cpFrame.position.x - p.x) * right.x + (cpFrame.position.z - p.z) * right.z) * this.mapScale, cy - ((cpFrame.position.x - p.x) * forward.x + (cpFrame.position.z - p.z) * forward.z) * this.mapScale];
      const pulse = 4 + (Math.sin(performance.now() * .006) + 1) * 2;
      ctx.strokeStyle = '#ffe5ae'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(mapPoint[0], mapPoint[1], pulse, 0, Math.PI * 2); ctx.stroke();
    }
    const carsReady = Array.isArray(this.raceCars) && this.raceCars.length > 0 && this.raceCars.every((car) => car?.root && car?.meta);
    let rivals = [];
    if (carsReady) {
      rivals = this.raceCars.filter((car) => car?.root?.visible && car?.meta && !car.player).map((car) => ({
        car,
        x: cx + ((car.position.x - p.x) * right.x + (car.position.z - p.z) * right.z) * this.mapScale,
        y: cy - ((car.position.x - p.x) * forward.x + (car.position.z - p.z) * forward.z) * this.mapScale,
      }));
      const clustered = rivals.filter((dot) => Math.hypot(dot.x - cx, dot.y - cy) < 19);
      if (clustered.length > 1) clustered.forEach((dot, i) => {
        const angle = -Math.PI / 2 + i / clustered.length * Math.PI * 2;
        dot.displayX = cx + Math.cos(angle) * 21;
        dot.displayY = cy + Math.sin(angle) * 21;
        ctx.strokeStyle = 'rgba(250,228,199,.38)'; ctx.lineWidth = 1.4;
        ctx.beginPath(); ctx.moveTo(dot.x, dot.y); ctx.lineTo(dot.displayX, dot.displayY); ctx.stroke();
      });
      for (const { car } of this.raceCars) {
        if (!car?.root?.visible || !car.meta || car.player || !Array.isArray(car.trail) || car.trail.length < 2) continue;
        ctx.strokeStyle = 'rgba(250,228,199,.62)'; ctx.lineWidth = 1.8; ctx.beginPath();
        car.trail.forEach((v, i) => {
          const x = cx + ((v.x - p.x) * right.x + (v.z - p.z) * right.z) * this.mapScale;
          const y = cy - ((v.x - p.x) * forward.x + (v.z - p.z) * forward.z) * this.mapScale;
          i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
        }); ctx.stroke();
      }
    }
    ctx.fillStyle = '#ffe8c6'; ctx.shadowColor = '#ffb86b'; ctx.shadowBlur = 12; ctx.beginPath(); ctx.arc(cx, cy, 4.8, 0, Math.PI * 2); ctx.fill(); ctx.shadowBlur = 0;
    for (const dot of rivals) {
      const x = dot.displayX ?? dot.x, y = dot.displayY ?? dot.y;
      if (x < 8 || x > w - 8 || y < 8 || y > h - 8) continue;
      ctx.fillStyle = dot.car.meta.color; ctx.shadowColor = dot.car.meta.color; ctx.shadowBlur = 7; ctx.beginPath(); ctx.arc(x, y, 5.5, 0, Math.PI * 2); ctx.fill(); ctx.shadowBlur = 0;
      ctx.strokeStyle = 'rgba(8,13,20,.98)'; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(x, y, 5.5, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.strokeStyle = 'rgba(255,239,218,.92)'; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(cx, cy - 12); ctx.lineTo(cx - 5, cy - 3); ctx.lineTo(cx + 5, cy - 3); ctx.closePath(); ctx.stroke();
  }

  updateFeatureAndPickups(dt) {
    const s = this.startS + Math.max(0, this.playerProgress); ui.event.textContent = this.featureAt(mod(s, this.trackLength)).toUpperCase(); this.updatePickups(dt);
  }

  finishRace() {
    if (this.finished) return; this.finished = true; this.mode = 'results'; this.playerCar.finishedAt = this.raceTime; ui.hud.hidden = true; ui.countdown.hidden = true; ui.results.hidden = false; ui.pause.hidden = true;
    const order = this.standings(); const place = order.findIndex((c) => c.player) + 1; $('result-title').textContent = this.raceMode === 'time-trial' ? 'RUN COMPLETE' : place <= 3 ? 'PODIUM' : 'CHEQUERED';
    $('result-subtitle').textContent = this.raceMode === 'time-trial' ? 'Time trial classification' : `${ordinal(place).replace(/<[^>]*>/g, '')} place · final classification`;
    const visible = order.slice(0, 3); ui.podium.innerHTML = visible.map((c, i) => `<div class="podium-item"><b>${String(i + 1).padStart(2, '0')}</b><span>${c.player ? 'YOU' : c.name}</span><small>${c.player ? 'PLAYER' : c.meta.name}</small></div>`).join('');
    $('result-best').textContent = Number.isFinite(this.bestLapTime) ? fmt(this.bestLapTime) : '—'; $('result-time').textContent = fmt(this.raceTime); ui.status.textContent = `Finish. Position ${place}. Best lap ${fmt(this.bestLapTime)}.`;
  }

  updateVehicleLabel() { const meta = variantMeta[this.selected]; if (meta) ui.vehicle.textContent = `${meta.number} · ${meta.name}`; }

  renderGarageStats() {
    for (const [id, meta] of Object.entries(variantMeta)) {
      const card = document.querySelector(`.car-card[data-car="${id}"]`); if (!card) continue;
      const stats = card.querySelectorAll('.stat-line'); const values = [meta.top_speed_kmh, Math.round(meta.grip * 100), Math.round(meta.drift * 100)]; const ranges = [235, 120, 140];
      values.forEach((value, index) => { const line = stats[index]; if (!line) return; const bar = line.querySelector('i>b'), number = line.querySelector('strong'); if (bar) bar.style.width = `${clamp(value / ranges[index] * 100, 0, 100)}%`; if (number) number.textContent = String(value); });
    }
  }

  frame(now) {
    requestAnimationFrame((t) => this.frame(t));
    const dt = Math.min(.055, Math.max(.001, (now - this.lastTime) / 1000)); this.lastTime = now;
    if (this.mode === 'menu') { this.menuTime += dt; this.updateMenuCamera(dt); this.updatePickups(dt); }
    else if (this.mode === 'countdown') {
      this.countdownTime -= dt;
      if (this.countdownTime > 0) { const number = Math.ceil(this.countdownTime); const text = String(clamp(number, 1, 3)); if (ui.countdown.textContent !== text) { ui.countdown.hidden = false; ui.countdown.classList.remove('go'); ui.countdown.textContent = text; } }
      else if (this.countdownTime > -.64) { if (ui.countdown.textContent !== 'GO') { ui.countdown.hidden = false; ui.countdown.classList.add('go'); ui.countdown.textContent = 'GO'; this.goTimer = .58; this.mode = 'race'; this.raceTime = 0; this.lapStartTime = 0; this.sectorStartTime = 0; this.toast('GREEN LIGHT INCOMING', 3); ui.status.textContent = 'Green flag. Race started.'; } }
      else { ui.countdown.hidden = true; }
      this.updatePickups(dt); this.updateCameraOnly(dt); this.updateHud(false);
    } else if (this.mode === 'race') { this.updateRace(dt); this.updateFeatureAndPickups(dt); }
    else if (this.mode === 'paused') { this.updateCameraOnly(dt); }
    this.renderer.render(this.scene, this.camera);
  }

  updateCameraOnly(dt) {
    const player = this.playerCar; if (!player) return;
    if (this.cameraMode === 'top') { this.updateTopDownCamera(); return; }
    if (this.mode === 'paused') {
      const f = player.tangent, p = player.root.position;
      this.camera.up.copy(UP);
      this.camera.position.set(p.x - f.x * 9.4 + player.right.x * this.playerDriftYaw * 3.2, p.y + 4.5, p.z - f.z * 9.4 + player.right.z * this.playerDriftYaw * 3.2);
      this.camera.lookAt(p.x + f.x * 7, p.y + 1.35, p.z + f.z * 7);
      return;
    }
    if (this.mode === 'countdown') {
      const f = player.tangent; const desired = player.root.position.clone().add(V3(-f.x * 9, 4.2, -f.z * 9)); this.camera.position.lerp(desired, 1 - Math.exp(-dt * 2.8)); this.camera.lookAt(player.root.position.x, player.root.position.y + .8, player.root.position.z);
    }
  }

  resize() { this.camera.aspect = window.innerWidth / window.innerHeight; this.camera.updateProjectionMatrix(); this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6)); this.renderer.setSize(window.innerWidth, window.innerHeight); }
}

const game = new SunsetRacer();
game.init();
