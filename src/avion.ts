import {
  ACESFilmicToneMapping, AdditiveBlending, CanvasTexture, DirectionalLight, EquirectangularReflectionMapping, Group, HemisphereLight, Mesh,
  MeshStandardMaterial, PerspectiveCamera, PMREMGenerator, Scene, Sprite, SpriteMaterial, SRGBColorSpace, WebGLRenderer,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

const suave = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * (3 - 2 * t);
};

function lienzo(w: number, h: number, pinta: (c: CanvasRenderingContext2D) => void) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  pinta(c.getContext('2d')!);
  const t = new CanvasTexture(c);
  t.colorSpace = SRGBColorSpace;
  return t;
}

// Lo que refleja el fuselaje: el mismo atardecer, con el sol atrás del avión
const reflejo = () =>
  lienzo(512, 256, (c) => {
    const g = c.createLinearGradient(0, 0, 0, 256);
    ([[0, '#7a1c04'], [0.3, '#d63f03'], [0.47, '#ff8226'], [0.51, '#ffb35c'], [0.55, '#a83204'], [1, '#2a0903']] as const).forEach(([p, k]) => g.addColorStop(p, k));
    c.fillStyle = g;
    c.fillRect(0, 0, 512, 256);
    const s = c.createRadialGradient(128, 122, 0, 128, 122, 62);
    s.addColorStop(0, '#fff');
    s.addColorStop(0.3, '#ffe2b4');
    s.addColorStop(1, '#ff820000');
    c.fillStyle = s;
    c.fillRect(0, 0, 512, 256);
  });

const brillo = (color: string) =>
  lienzo(128, 128, (c) => {
    const g = c.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, '#fff');
    g.addColorStop(0.12, color);
    g.addColorStop(0.4, color + '40');
    g.addColorStop(1, color + '00');
    c.fillStyle = g;
    c.fillRect(0, 0, 128, 128);
  });

export interface Vuelo {
  /** Vuela desde el sol hasta pasar por encima. Se resuelve cuando pasa sobre la cámara. */
  volar(): Promise<void>;
  /** Corta el vuelo y libera la memoria de video. */
  cerrar(): void;
}

export async function prepararVuelo(donde: HTMLElement): Promise<Vuelo> {
  const r = new WebGLRenderer({ alpha: true, antialias: true, powerPreference: 'high-performance' });
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/avion/avion.glb');
  r.setPixelRatio(Math.min(devicePixelRatio, 2));
  r.toneMapping = ACESFilmicToneMapping;
  r.domElement.className = 'vuelo';
  r.domElement.setAttribute('aria-hidden', 'true');

  const esc = new Scene();
  const cam = new PerspectiveCamera(40, 1, 1, 1500);
  const pm = new PMREMGenerator(r);
  const eq = reflejo();
  eq.mapping = EquirectangularReflectionMapping;
  esc.environment = pm.fromEquirectangular(eq).texture;
  esc.environmentIntensity = 1.5;
  esc.add(new HemisphereLight('#ff7a2a', '#ff5a10', 0.9));
  for (const [x, y, k] of [[-40, 55, 7], [70, 25, 5]]) {
    const l = new DirectionalLight('#ffb066', k);
    l.position.set(x, y, -100);
    esc.add(l);
  }

  const avion = new Group();
  avion.add(gltf.scene);
  gltf.scene.traverse((o) => {
    if (o instanceof Mesh && o.material instanceof MeshStandardMaterial && o.material.name === 'punta') o.material.emissive.set('#ff3c00').multiplyScalar(0.35);
  });
  const luz = (color: string, x: number, y: number, z: number) => {
    const s = new Sprite(new SpriteMaterial({ map: brillo(color), blending: AdditiveBlending, depthWrite: false, transparent: true }));
    s.position.set(x, y, z);
    avion.add(s);
    return s;
  };
  const faros = [luz('#ff9a3c', -4.6, 5.6, 14.5), luz('#ff9a3c', 4.6, 5.6, 14.5), luz('#ff9a3c', 0, 4.6, 27)];
  const navegacion = [luz('#ff2a1a', 32.3, 8.6, -5), luz('#38ff7a', -32.3, 8.6, -5)];
  esc.add(avion);

  let alto = 15;
  const medir = () => {
    const w = donde.clientWidth, h = donde.clientHeight;
    r.setSize(w, h, false);
    cam.aspect = w / h;
    cam.fov = cam.aspect < 0.8 ? 62 : 40;
    alto = cam.aspect < 0.8 ? 27 : 15;
    cam.updateProjectionMatrix();
  };
  const LEJOS = 820, CERCA = 44, DUR = 2.9;

  const poner = (t: number) => {
    const u = t / DUR;
    // crece parejo en pantalla mientras viene, y al final pasa de largo
    const d = u < 1 ? Math.exp(Math.log(LEJOS) + (Math.log(CERCA) - Math.log(LEJOS)) * Math.pow(u, 1.2)) : CERCA - (t - DUR) * 52 - (t - DUR) ** 2 * 190;
    const v = suave(0, 0.92, u);
    avion.position.set(-52 * (1 - v), alto - 7.5 + Math.sin(t * 2.1) * 0.5, -d);
    avion.rotation.set(-0.05 - 0.2 * suave(0.55, 1, u), 0.16 * (1 - v), -0.3 * (1 - v) * Math.cos(u * 1.6) + 0.03 * Math.sin(t * 3), 'YXZ');
    const f = 1 - suave(0.86, 1.02, u);
    faros.forEach((s, i) => {
      s.scale.setScalar((5 + d * (i === 2 ? 0.02 : 0.03)) * f + 0.001);
      s.material.opacity = f;
    });
    navegacion.forEach((s) => s.scale.setScalar(2.2 + d * 0.012));
  };

  medir();
  poner(0);
  addEventListener('resize', medir);
  await r.compileAsync(esc, cam);

  let vivo = true;
  let fin = () => {};
  const cerrar = () => {
    if (!vivo) return;
    vivo = false;
    fin();
    removeEventListener('resize', medir);
    esc.traverse((o) => {
      if (o instanceof Mesh) o.geometry.dispose();
    });
    pm.dispose();
    r.dispose();
    r.forceContextLoss();
    r.domElement.remove();
  };

  return {
    cerrar,
    volar: () =>
      new Promise<void>((ok) => {
        fin = ok;
        donde.append(r.domElement);
        let t = 0, antes = performance.now();
        const cuadro = (ahora: number) => {
          if (!vivo) return;
          // si un equipo se traba un instante, el avión no salta
          t += Math.min(0.05, Math.max(0, (ahora - antes) / 1000));
          antes = ahora;
          poner(t);
          r.render(esc, cam);
          if (t > DUR + 0.12) ok();
          if (t > DUR + 1.1) cerrar();
          else requestAnimationFrame(cuadro);
        };
        requestAnimationFrame(cuadro);
      }),
  };
}
