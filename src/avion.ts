import {
  ACESFilmicToneMapping, AdditiveBlending, BufferAttribute, CanvasTexture, DirectionalLight, DoubleSide, EquirectangularReflectionMapping, Group,
  HemisphereLight, Matrix4, Mesh, MeshBasicMaterial, MeshStandardMaterial, PerspectiveCamera, PMREMGenerator, Scene, ShapeGeometry, Sprite, SpriteMaterial,
  SRGBColorSpace, Vector3, WebGLRenderer,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { SVGLoader } from 'three/examples/jsm/loaders/SVGLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

import { PALABRA } from './logo';

const rad = Math.PI / 180;
const mezcla = (a: number, b: number, k: number) => a + (b - a) * k;
const suave = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
  return t * t * t * (t * (t * 6 - 15) + 10);
};

/** Curva que pasa por los puntos sin pasarse de largo (cúbica monótona). */
function curva(P: [number, number][]) {
  const n = P.length, h: number[] = [], s: number[] = [], m: number[] = [];
  for (let i = 0; i < n - 1; i++) {
    h[i] = P[i + 1][0] - P[i][0];
    s[i] = (P[i + 1][1] - P[i][1]) / h[i];
  }
  m[0] = s[0];
  m[n - 1] = s[n - 2];
  for (let i = 1; i < n - 1; i++) {
    const a = 2 * h[i] + h[i - 1], b = h[i] + 2 * h[i - 1];
    m[i] = s[i - 1] * s[i] <= 0 ? 0 : (a + b) / (a / s[i - 1] + b / s[i]);
  }
  return (x: number) => {
    if (x <= P[0][0]) return P[0][1];
    if (x >= P[n - 1][0]) return P[n - 1][1];
    let i = 0;
    while (x > P[i + 1][0]) i++;
    const t = (x - P[i][0]) / h[i], t2 = t * t, t3 = t2 * t;
    return (2 * t3 - 3 * t2 + 1) * P[i][1] + (t3 - 2 * t2 + t) * h[i] * m[i] + (3 * t2 - 2 * t3) * P[i + 1][1] + (t3 - t2) * h[i] * m[i + 1];
  };
}

// Recorrido (segundos). El avión llega de lejos, la cámara levanta la vista y lo sigue hasta que pasa por encima,
// ahí las letras se despegan de las alas y la vista vuelve a bajar con ellas.
const INICIO = 0.5, RITMO = 1.08;
const SUELTA = 3.72; // se despegan
const FRENO = 0.3;
const ARMADA = 4.42; // ya formaron BILAIR frente a la cámara
const CAE = 4.68; // y cae el bloque entero
const CAIDA = 0.42;
const FIN = CAE + CAIDA;
// Cuánto baja el paisaje (en altos de pantalla) mientras se mira al avión: un solo ida y vuelta, suave en las dos puntas
const paisaje = (t: number) => 1.05 * suave(0.85, 3.05, t) * (1 - suave(3.35, 4.9, t));
const distancia = curva([[0, 1000], [1.35, 290], [2.45, 92], [2.95, 60], [3.85, 31], [4.3, -14], [4.85, -300], [6.5, -3000]].map(([a, b]) => [a, Math.asinh(b / 40)]));
const vista = curva([[0, 4], [0.8, 5.2], [1.7, 12.5], [2.5, 33], [3, 45.5], [3.75, 56.5], [4.05, 52], [4.7, 17], [5.1, 6], [6.5, 6]]);
const alabeo = curva([[0, -15], [1.2, -10], [2.4, -2.5], [3.1, 0.8], [3.8, 0], [4.6, 2], [6.5, 4]]);
const lente = { ancho: curva([[0, 30], [1.3, 38], [2.6, 64], [4.2, 66], [5.6, 62]]), alto: curva([[0, 17], [1.3, 22], [2.6, 37.5], [4.2, 38], [5.6, 37]]) };

// Debajo del ala: borde de ataque, borde de fuga y altura (salen de arte/avion/modelo.py)
const ataque = (x: number) => -0.5323 * x + 12.4093;
const fuga = (x: number) => -0.2912 * x + 1.8447;
const panza = (x: number, z: number) => 7.5258 - 0.13405 * x - 0.55217 * z + 0.03132 * x * z + 0.03614 * z * z + 0.00616 * x * x;
const MEDIAS = [[0, 442], [460, 1000]]; // BIL y AIR dentro del logo

/** Una letra: su forma en el logo (0..1000 × 0..190) y apoyada bajo el ala. */
function letra(d: string, i: number) {
  const g = new ShapeGeometry(SVGLoader.createShapes(new SVGLoader().parse(`<svg xmlns="http://www.w3.org/2000/svg"><path fill-rule="evenodd" d="${d}"/></svg>`).paths[0]), 8);
  const p = g.getAttribute('position');
  const plana = new Float32Array(p.array), ala = new Float32Array(plana.length);
  const der = i > 2, [a, b] = MEDIAS[der ? 1 : 0];
  for (let k = 0; k < p.count; k++) {
    const u = (plana[k * 3] - a) / (b - a), v = 1 - plana[k * 3 + 1] / 190;
    const x = mezcla(13.6, 30.4, der ? u : 1 - u);
    const z = mezcla(fuga(x), ataque(x), 0.13 + 0.74 * v);
    ala.set([der ? x : -x, panza(x, z) - 0.42, z], k * 3);
  }
  g.setAttribute('position', new BufferAttribute(new Float32Array(ala), 3));
  const m = new Mesh(g, new MeshBasicMaterial({ color: '#ffffff', side: DoubleSide, toneMapped: false }));
  m.frustumCulled = false;
  return { m, plana, ala };
}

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
    ([[0, '#7a1c04'], [0.3, '#d63f03'], [0.47, '#ff8226'], [0.51, '#ffb35c'], [0.55, '#e04a08'], [1, '#c2440c']] as const).forEach(([p, k]) => g.addColorStop(p, k));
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
  /** Vuela desde el sol, pasa por encima y suelta las letras. Avisa cuando cada una llega a su lugar y se resuelve con la última. */
  volar(alPosar: (i: number) => void): Promise<void>;
  /** Corta el vuelo y libera la memoria de video. */
  cerrar(): void;
}

/** @param destino el logo de la página: ahí caen las letras. @param mirar cuánto se corre el paisaje, en altos de pantalla. */
export async function prepararVuelo(donde: HTMLElement, destino: Element, mirar: (n: number) => void): Promise<Vuelo> {
  const r = new WebGLRenderer({ alpha: true, antialias: true, powerPreference: 'high-performance' });
  const gltf = await new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync('/avion/avion.glb');
  r.setPixelRatio(Math.min(devicePixelRatio, matchMedia('(hover: none)').matches ? 1.75 : 2));
  r.toneMapping = ACESFilmicToneMapping;
  r.domElement.className = 'vuelo';
  r.domElement.setAttribute('aria-hidden', 'true');

  const esc = new Scene();
  const cam = new PerspectiveCamera(40, 1, 2, 2500);
  const pm = new PMREMGenerator(r);
  const eq = reflejo();
  eq.mapping = EquirectangularReflectionMapping;
  esc.environment = pm.fromEquirectangular(eq).texture;
  esc.environmentIntensity = 1.5;
  esc.add(new HemisphereLight('#ff7a2a', '#ff6a1a', 1.8));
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

  const letras = PALABRA.map(letra);
  letras.forEach(({ m }) => esc.add(m));

  let k = 1, H = 52, vertical = false, prop = 1;
  let W = 1, Hp = 1, logo = { x: 0, y: 0, w: 1 }, aire = logo;
  const medir = () => {
    W = donde.clientWidth;
    Hp = donde.clientHeight;
    r.setSize(W, Hp, false);
    cam.aspect = W / Hp;
    vertical = cam.aspect < 0.85;
    prop = vertical ? cam.aspect : Math.min(cam.aspect, 1.9);
    k = vertical ? 1.7 : 1;
    H = 52 * k;
    const c = donde.getBoundingClientRect(), l = destino.getBoundingClientRect();
    logo = { x: l.left - c.left, y: l.top - c.top, w: l.width };
    const w = Math.min(l.width * 1.22, W * 0.95);
    aire = { x: (W - w) / 2, y: Hp * 0.33 - w * 0.095, w };
  };

  // Dónde están el avión y la cámara en cada momento
  const ponerCamara = (t: number) => {
    cam.fov = (2 * Math.atan(Math.tan(((vertical ? lente.alto : lente.ancho)(t) * rad) / 2) / prop)) / rad;
    cam.rotation.x = vista(t) * rad;
    cam.updateProjectionMatrix();
    cam.updateMatrixWorld();
  };
  const ponerAvion = (t: number) => {
    const y = 40 * Math.sinh(distancia(t)) * k;
    avion.position.set(-34 * k * (1 - suave(0, 2.9, t)), H + 3.2 * Math.sin(t * 1.1) * Math.exp(-t * 0.5) * k + Math.max(0, -y) * 0.1, -y);
    avion.rotation.set(-(2.2 + 1.2 * suave(3.8, 4.6, t)) * rad, 0, alabeo(t) * rad, 'YXZ');
    avion.updateMatrixWorld();
  };

  const v = new Vector3(), M = new Matrix4();
  const posadas = new Set<number>();
  const poner = (t: number, alPosar?: (i: number) => void) => {
    // al soltarse, las letras frenan y quedan flotando frente a la cámara mientras el avión sigue
    const ts = t <= SUELTA ? t : SUELTA + FRENO * (1 - Math.exp(-(t - SUELTA) / FRENO));
    ponerAvion(ts);
    ponerCamara(ts);
    M.multiplyMatrices(cam.matrixWorldInverse, avion.matrixWorld);
    const tg = Math.tan((cam.fov * rad) / 2);
    ponerAvion(t);
    ponerCamara(t);
    const th = Math.tan((cam.fov * rad) / 2), D = 30, px = (2 * D * th) / Hp;

    // el lugar del logo se mueve con el paisaje, así las letras caen sobre las nubes y no sobre la pantalla
    const n = paisaje(t), ly = logo.y + n * Hp;
    letras.forEach(({ m, plana, ala }, i) => {
      const p = m.geometry.getAttribute('position') as BufferAttribute;
      const arma = suave(SUELTA + 0.04 + Math.abs(i - 2.5) * 0.03, ARMADA, t);
      const u = Math.min(1, Math.max(0, (t - CAE) / CAIDA)), cae = Math.pow(u, 2.3);
      // suspendidas: más grandes (más cerca) y arriba; justo antes de caer toman un poco de envión hacia arriba
      const w = mezcla(aire.w, logo.w, cae), ox = mezcla(aire.x, logo.x, cae), oy = mezcla(aire.y - Hp * 0.022 * suave(4.2, CAE, t), ly, cae);
      for (let q = 0; q < p.count; q++) {
        v.fromArray(ala, q * 3).applyMatrix4(M);
        if (t > SUELTA) {
          const z0 = Math.max(1, -v.z), z = Math.exp(mezcla(Math.log(z0), Math.log(D), arma));
          const x1 = (ox + (plana[q * 3] / 1000) * w - W / 2) * px, y1 = (Hp / 2 - oy - (plana[q * 3 + 1] / 1000) * w) * px;
          v.set(mezcla((v.x / z0) * (th / tg), x1 / D, arma) * z, mezcla((v.y / z0) * (th / tg), y1 / D, arma) * z, -z);
        }
        v.applyMatrix4(cam.matrixWorld);
        p.setXYZ(q, v.x, v.y, v.z);
      }
      p.needsUpdate = true;
      if (u === 1 && alPosar && !posadas.has(i)) {
        posadas.add(i);
        m.visible = false;
        alPosar(i);
      }
    });

    mirar(n);
    const d = Math.max(1, avion.position.length()), f = 1 - suave(2.0, 3.1, t);
    faros.forEach((s, i) => {
      s.scale.setScalar((5 + d * (i === 2 ? 0.014 : 0.022)) * f + 0.001);
      s.material.opacity = f;
    });
    navegacion.forEach((s) => s.scale.setScalar(2 + d * 0.008));
    avion.visible = t < 4.75;
  };

  medir();
  poner(INICIO);
  addEventListener('resize', medir);
  await r.compileAsync(esc, cam);

  let vivo = true;
  let fin = () => {};
  const cerrar = () => {
    if (!vivo) return;
    vivo = false;
    fin();
    mirar(0);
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
    volar: (alPosar) =>
      new Promise<void>((ok) => {
        fin = ok;
        medir();
        donde.append(r.domElement);
        let t = INICIO, antes = performance.now();
        const cuadro = (ahora: number) => {
          if (!vivo) return;
          // si un equipo se traba un instante, el avión no salta
          t += Math.min(0.05, Math.max(0, (ahora - antes) / 1000)) * RITMO;
          antes = ahora;
          poner(t, alPosar);
          r.render(esc, cam);
          if (t > FIN + 0.02) cerrar();
          else requestAnimationFrame(cuadro);
        };
        requestAnimationFrame(cuadro);
      }),
  };
}
