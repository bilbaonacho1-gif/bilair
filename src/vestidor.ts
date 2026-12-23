/**
 * Vestidor: un perchero y un maniquí sobre las nubes. Todo son renders por capas ubicados sobre un mismo
 * lienzo de 2240 × 2000 (fondo, una imagen por percha y el maniquí en 48 ángulos por prenda y color).
 */
import rack from './perchero.json';
import palette from './colores.json';

type Kind = 'tee' | 'hoodie';
type Color = keyof typeof palette;
interface Look {
  kind: Kind;
  color: Color;
}

const NAMES: Record<Kind, string> = { tee: 'Remera', hoodie: 'Buzo con capucha' };
const COLORS = Object.keys(palette) as Color[];
const CANVAS = { w: 2240, h: 2000 };
/** Dónde va el maniquí en el lienzo */
const FIG = { x: 1230, y: 470, w: 614, h: 1060 };
const TURN = 48;
const SHEETS = 4;
const PER_SHEET = 12;
const FRONT = 0;

/** Encuadres: x, y, ancho y alto del lienzo que tienen que entrar en pantalla */
const VIEW = {
  wide: [420, 555, 1420, 1000],
  rack: [440, 640, 756, 640],
  figure: [1235, 545, 600, 985],
} as const;

const room = document.querySelector<HTMLElement>('.room')!;
const set = room.querySelector<HTMLElement>('.set')!;
const back = room.querySelector<HTMLImageElement>('.set__back')!;
const rackEl = room.querySelector<HTMLElement>('.rack')!;
const canvas = room.querySelector<HTMLCanvasElement>('.figure')!;
const ctx = canvas.getContext('2d')!;
const nameEl = room.querySelector<HTMLElement>('.panel__name')!;
const tipEl = room.querySelector<HTMLElement>('.panel__tip')!;
const colorsEl = room.querySelector<HTMLElement>('.panel__colors')!;
const listEl = room.querySelector<HTMLElement>('.room__list')!;
const backBtn = room.querySelector<HTMLButtonElement>('[data-rack]')!;

const calm = matchMedia('(prefers-reduced-motion: reduce)');
const narrow = matchMedia('(max-aspect-ratio: 1/1)');
const small = Math.min(screen.width, screen.height) * devicePixelRatio < 1300 && matchMedia('(pointer: coarse)').matches;

let look: Look = { kind: 'hoodie', color: 'blanco' };
let worn: Look = look;
let focus: 'rack' | 'figure' = 'figure';

// ───────── Maniquí: hojas con los cuadros del giro ─────────

const sheets = new Map<string, HTMLImageElement[]>();
const key = (l: Look) => `${l.kind}-${l.color}`;

/** La hoja 0 trae un cuadro cada 30°: con ella sola ya se puede mostrar y girar. Las otras completan */
function load(l: Look) {
  const k = key(l);
  let s = sheets.get(k);
  if (s) {
    sheets.delete(k);
    sheets.set(k, s); // la más reciente al final
    return s;
  }
  s = Array.from({ length: SHEETS }, () => new Image());
  sheets.set(k, s);
  const src = (j: number) => `/vestidor/giro/${k}-${j}${small ? '-m' : ''}.webp`;
  s[0].src = src(0);
  s[0]
    .decode()
    .then(() => {
      draw();
      for (let j = 1; j < SHEETS; j++) {
        s[j].src = src(j);
        s[j].decode().then(draw, () => {});
      }
    })
    .catch(() => {});
  // Pocas a la vez en memoria: cada una pesa bastante ya descomprimida
  for (const old of sheets.keys()) {
    if (sheets.size <= 3) break;
    if (old !== k && old !== key(worn)) sheets.delete(old);
  }
  return s;
}
const ok = (i?: HTMLImageElement) => !!i && i.complete && i.naturalWidth > 0;
const ready = (l: Look) => ok(sheets.get(key(l))?.[0]);

let angle = FRONT; // en cuadros, con decimales
let shown = '';

function draw() {
  const s = sheets.get(key(worn));
  if (!s || !ok(s[0])) return;
  let f = ((Math.round(angle) % TURN) + TURN) % TURN;
  if (!ok(s[f % SHEETS])) f = (Math.round(f / SHEETS) * SHEETS) % TURN;
  const id = `${key(worn)}-${f}`;
  if (id === shown) return;
  shown = id;
  const img = s[f % SHEETS];
  const n = Math.floor(f / SHEETS);
  const w = img.naturalWidth / (PER_SHEET / 2);
  const h = img.naturalHeight / 2;
  if (canvas.width !== Math.round(w)) {
    canvas.width = Math.round(w);
    canvas.height = Math.round(h);
  }
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(img, (n % 6) * w, Math.floor(n / 6) * h, w, h, 0, 0, canvas.width, canvas.height);
}

let raf = 0;
let speed = 0;
let dragging = false;
/** Vuelta para cambiarse: gira y a mitad de camino ya tiene puesta la prenda nueva */
let swap: { from: number; start: number; done: boolean } | null = null;
const SWAP_MS = 1150;

function tick(now: number) {
  raf = 0;
  if (swap) {
    let t = (now - swap.start) / SWAP_MS;
    if (!swap.done && t >= 0.5) {
      if (ready(look)) {
        worn = look;
        swap.done = true;
      } else {
        // Sigue dando vueltas hasta que llegue la imagen
        swap.start = now - 0.5 * SWAP_MS;
        swap.from += 0.55;
        t = 0.5;
      }
    }
    const e = t < 0.5 ? 4 * t ** 3 : 1 - (-2 * Math.min(t, 1) + 2) ** 3 / 2;
    const end = Math.ceil((swap.from + TURN * 0.6) / TURN) * TURN + FRONT;
    angle = swap.from + (end - swap.from) * e;
    if (t >= 1) {
      angle = FRONT;
      swap = null;
    }
  } else if (!dragging) {
    angle += speed;
    speed *= 0.94;
    if (Math.abs(speed) < 0.02) speed = 0;
  }
  draw();
  if (swap || (speed && !dragging)) run();
}
const run = () => (raf ||= requestAnimationFrame(tick));

// ───────── Elegir ─────────

function wear(next: Look) {
  const same = key(next) === key(look);
  look = next;
  load(look);
  if (!same) {
    speed = 0;
    if (calm.matches) {
      const wait = () => {
        if (!ready(look)) return void requestAnimationFrame(wait);
        worn = look;
        angle = FRONT;
        draw();
      };
      wait();
    } else {
      swap = { from: angle, start: performance.now(), done: false };
      run();
    }
  }
  sync();
}

function sync() {
  nameEl.textContent = NAMES[look.kind];
  canvas.setAttribute('aria-label', `Maniquí con ${NAMES[look.kind].toLowerCase()} ${palette[look.color].n.toLowerCase()}. Flechas para girarlo`);
  colorsEl.querySelectorAll<HTMLButtonElement>('button').forEach((b) => {
    const on = b.dataset.color === look.color;
    b.setAttribute('aria-checked', String(on));
    b.tabIndex = on ? 0 : -1;
  });
  // La que se puso el maniquí falta del perchero
  let taken = false;
  pieces.forEach((p, i) => {
    const out = !taken && rack[i].kind === look.kind && rack[i].color === look.color;
    taken ||= out;
    p.el.classList.toggle('is-out', out);
  });
}

// ───────── Perchero ─────────

interface Piece {
  el: HTMLElement;
  img: HTMLImageElement;
  alpha: ImageData | null;
}
const pieces: Piece[] = [];
let hovered = -1;

function buildRack() {
  rack.forEach((r, i) => {
    const [x0, y0, x1, y1] = r.box;
    const el = document.createElement('div');
    el.className = 'piece';
    el.style.cssText = `left:${x0}px;top:${y0}px;width:${x1 - x0}px;height:${y1 - y0}px`;
    const img = new Image(x1 - x0, y1 - y0);
    img.draggable = false;
    img.alt = '';
    img.src = `/vestidor/percha-${i}.webp`;
    el.append(img);
    rackEl.append(el);
    const p: Piece = { el, img, alpha: null };
    pieces.push(p);
    img.decode().then(
      () => {
        const c = document.createElement('canvas');
        c.width = (x1 - x0) >> 2;
        c.height = (y1 - y0) >> 2;
        const g = c.getContext('2d', { willReadFrequently: true })!;
        g.drawImage(img, 0, 0, c.width, c.height);
        p.alpha = g.getImageData(0, 0, c.width, c.height);
      },
      () => {},
    );

    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = `${NAMES[r.kind as Kind]} ${palette[r.color as Color].n.toLowerCase()}`;
    b.addEventListener('click', () => pick(i));
    b.addEventListener('focus', () => hover(i));
    b.addEventListener('blur', () => hover(-1));
    const li = document.createElement('li');
    li.append(b);
    listEl.append(li);
  });
  COLORS.forEach((c) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.role = 'radio';
    b.dataset.color = c;
    b.title = palette[c].n;
    b.setAttribute('aria-label', palette[c].n);
    b.style.setProperty('--c', palette[c].hex);
    b.addEventListener('click', () => wear({ kind: look.kind, color: c }));
    colorsEl.append(b);
  });
  colorsEl.addEventListener('keydown', (e) => {
    const d = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    if (!d) return;
    e.preventDefault();
    e.stopPropagation();
    const c = COLORS[(COLORS.indexOf(look.color) + d + COLORS.length) % COLORS.length];
    wear({ kind: look.kind, color: c });
    colorsEl.querySelector<HTMLButtonElement>(`[data-color=${c}]`)?.focus();
  });
}

const pick = (i: number) => {
  wear({ kind: rack[i].kind as Kind, color: rack[i].color as Color });
  frame('figure');
};

function hover(i: number) {
  if (i === hovered) return;
  pieces[hovered]?.el.classList.remove('is-on');
  hovered = i;
  pieces[i]?.el.classList.add('is-on');
  rackEl.classList.toggle('has-on', i >= 0);
  tip();
}

function tip() {
  const r = rack[hovered];
  tipEl.textContent = r
    ? `${NAMES[r.kind as Kind]} ${palette[r.color as Color].n.toLowerCase()}`
    : narrow.matches && focus === 'rack'
      ? 'Tocá una prenda'
      : 'Arrastrá el maniquí para girarlo';
}

/** Prenda bajo el puntero: se mira la transparencia de cada imagen, de adelante hacia atrás */
function at(e: PointerEvent) {
  const b = set.getBoundingClientRect();
  const x = ((e.clientX - b.left) / b.width) * CANVAS.w;
  const y = ((e.clientY - b.top) / b.height) * CANVAS.h;
  for (let i = rack.length - 1; i >= 0; i--) {
    const [x0, y0, x1, y1] = rack[i].box;
    const p = pieces[i];
    if (x < x0 || x >= x1 || y < y0 || y >= y1 || !p.alpha || p.el.classList.contains('is-out')) continue;
    if (p.alpha.data[(((y - y0) >> 2) * p.alpha.width + ((x - x0) >> 2)) * 4 + 3] > 90) return i;
  }
  return -1;
}

// ───────── Encuadre ─────────

function frame(f: 'rack' | 'figure' = focus) {
  focus = f;
  const W = room.clientWidth;
  const H = room.clientHeight;
  if (!W) return;
  const one = narrow.matches;
  room.dataset.focus = one ? f : 'wide';
  backBtn.hidden = !(one && f === 'figure');
  const [x, y, w, h] = VIEW[one ? f : 'wide'];
  const top = one ? 64 : 24;
  const bottom = one ? (f === 'figure' ? 236 : 90) : 24;
  // Que entre lo importante, pero siempre cubriendo la pantalla
  const k = Math.max(Math.min(W / w, (H - top - bottom) / h), W / CANVAS.w, H / CANVAS.h);
  const clamp = (v: number, min: number) => Math.min(0, Math.max(min, v));
  const tx = clamp(W / 2 - (x + w / 2) * k, W - CANVAS.w * k);
  const ty = clamp(top + (H - top - bottom) / 2 - (y + h / 2) * k, H - CANVAS.h * k);
  set.style.transform = `translate(${tx}px, ${ty}px) scale(${k})`;
  // En pantallas anchas el texto va en el piso, entre las patas del perchero
  room.style.setProperty('--panel-x', `${Math.max(24, tx + 512 * k)}px`);
  tip();
}

// ───────── Puntero ─────────

let down: { x: number; y: number; id: number; last: number; t: number; onFigure: boolean; piece: number } | null = null;

function overFigure(e: PointerEvent) {
  const b = canvas.getBoundingClientRect();
  return e.clientX > b.left + b.width * 0.12 && e.clientX < b.right - b.width * 0.12 && e.clientY > b.top && e.clientY < b.bottom;
}

set.addEventListener('pointerdown', (e) => {
  if (e.button) return;
  const piece = at(e);
  down = { x: e.clientX, y: e.clientY, id: e.pointerId, last: e.clientX, t: e.timeStamp, onFigure: piece < 0 && overFigure(e), piece };
  if (down.onFigure) {
    dragging = true;
    speed = 0;
    set.setPointerCapture(e.pointerId);
  }
});
set.addEventListener('pointermove', (e) => {
  if (down?.id === e.pointerId && down.onFigure) {
    if (swap) return;
    const d = ((e.clientX - down.last) / (canvas.getBoundingClientRect().width * 0.9)) * (TURN / 2);
    speed = speed * 0.5 + (d / Math.max(1, (e.timeStamp - down.t) / 16.7)) * 0.5;
    down.last = e.clientX;
    down.t = e.timeStamp;
    angle -= d;
    draw();
    return;
  }
  if (e.pointerType === 'mouse') {
    const i = at(e);
    hover(i);
    set.style.cursor = i >= 0 ? 'pointer' : overFigure(e) ? 'grab' : '';
  }
});
const up = (e: PointerEvent) => {
  if (!down || down.id !== e.pointerId) return;
  const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y);
  if (down.onFigure) {
    dragging = false;
    speed = calm.matches || e.timeStamp - down.t > 80 ? 0 : -Math.max(-3, Math.min(3, speed));
    if (narrow.matches && focus === 'rack' && moved < 8) frame('figure');
    run();
  } else if (e.type === 'pointerup' && moved < 12 && down.piece >= 0 && at(e) === down.piece) pick(down.piece);
  down = null;
};
set.addEventListener('pointerup', up);
set.addEventListener('pointercancel', up);
set.addEventListener('pointerleave', () => hover(-1));
canvas.addEventListener('keydown', (e) => {
  const d = { ArrowRight: -3, ArrowLeft: 3 }[e.key];
  if (!d || swap) return;
  e.preventDefault();
  angle += d;
  draw();
});
backBtn.addEventListener('click', () => frame('rack'));
new ResizeObserver(() => frame()).observe(room);

// ───────── Entrar y salir ─────────

let warm = false;
export function warmRoom() {
  if (warm) return;
  warm = true;
  back.src = '/vestidor/fondo.webp';
  canvas.style.cssText = `left:${FIG.x}px;top:${FIG.y}px;width:${FIG.w}px;height:${FIG.h}px`;
  load(look);
  buildRack();
  sync();
}

export function openRoom() {
  warmRoom();
  room.hidden = false;
  focus = 'figure';
  // Primer cuadro sin transición: la cámara no tiene que viajar desde la esquina
  set.classList.add('is-still');
  frame();
  void set.offsetWidth;
  set.classList.remove('is-still');
  const show = () => {
    if (room.hidden) return;
    room.dataset.on = '';
    if (narrow.matches) window.setTimeout(() => !room.hidden && !touched && frame('rack'), 1500);
  };
  let touched = false;
  room.addEventListener('pointerdown', () => (touched = true), { once: true });
  Promise.race([Promise.allSettled([back.decode(), sheets.get(key(look))![0].decode()]), new Promise((r) => setTimeout(r, 6000))]).then(show);
}

export function closeRoom() {
  delete room.dataset.on;
  window.setTimeout(() => {
    if (!('on' in room.dataset)) room.hidden = true;
  }, 700);
}
