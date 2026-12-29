import { alDia, foto, pesos, porId, type Prenda } from './datos';

interface Linea { id: string; talle: string | null; n: number; aviso?: string }

const CLAVE = 'bilair-carrito', MAX = 10;
const dlg = document.querySelector<HTMLDialogElement>('.carrito')!;
const boton = document.querySelector<HTMLButtonElement>('.ver-carrito')!;
const esc = (s: string) => s.replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);

let lineas: Linea[] = [];
let estado: 'listo' | 'armando' | 'error' = 'listo';

const leer = () => {
  try {
    const L = JSON.parse(localStorage.getItem(CLAVE) ?? '[]') as Linea[];
    lineas = L.filter((l) => porId.has(l.id) && l.n > 0).map(({ id, talle, n }) => ({ id, talle: talle ?? null, n: Math.min(MAX, Math.floor(n)) }));
  } catch {
    lineas = [];
  }
};
const guardar = () => {
  try {
    localStorage.setItem(CLAVE, JSON.stringify(lineas.map(({ id, talle, n }) => ({ id, talle, n }))));
  } catch {
    /* navegación privada: el carrito dura lo que dure la página */
  }
};

const linea = (l: Linea, i: number) => {
  const p = porId.get(l.id)!;
  return `<li data-i="${i}"><img src="${foto(p, p.m[0] ?? p.f[0])}" alt="" width="84" height="105" />
    <div class="que"><b>${p.nombre}</b>${l.talle ? `<span>Talle ${esc(l.talle)}</span>` : ''}
      ${l.aviso ? `<strong class="aviso">${esc(l.aviso)}</strong>` : ''}
      <div class="cuantas"><button type="button" data-suma="-1" aria-label="Una menos de ${p.nombre}"${l.n < 2 ? ' disabled' : ''}>−</button><output>${l.n}</output><button type="button" data-suma="1" aria-label="Una más de ${p.nombre}"${l.n >= MAX ? ' disabled' : ''}>+</button></div></div>
    <div class="cuanto"><span>${pesos(p.precio * l.n)}</span><button type="button" class="quitar" aria-label="Quitar ${p.nombre}">Quitar</button></div></li>`;
};

function pintar() {
  const n = lineas.reduce((s, l) => s + l.n, 0);
  boton.querySelector('b')!.textContent = n ? String(n) : '';
  boton.setAttribute('aria-label', n ? `Ver carrito, ${n} ${n === 1 ? 'prenda' : 'prendas'}` : 'Ver carrito, vacío');
  const suma = (k: 'precio' | 'transf') => lineas.reduce((s, l) => s + porId.get(l.id)![k] * l.n, 0);
  const foco = document.activeElement instanceof HTMLElement && dlg.contains(document.activeElement) ? document.activeElement : null;
  const donde = foco && [foco.closest('li')?.dataset.i, foco.dataset.suma ?? foco.className];
  dlg.innerHTML = `
    <header><h2 id="carrito-titulo">Tu carrito</h2><button class="cerrar" type="button" aria-label="Cerrar"><svg viewBox="0 0 24 24"><path d="M5 5l14 14M19 5 5 19"/></svg></button></header>
    ${
      n
        ? `<ul>${lineas.map(linea).join('')}</ul>
      <footer><p class="total"><span>Total</span><b>${pesos(suma('precio'))}</b></p>
        <p class="con"><span>${pesos(suma('transf'))}</span> con transferencia</p>
        ${estado === 'error' ? `<p class="aviso" role="alert">No pudimos pasar tu carrito a la tienda. Probá de nuevo en un momento.</p>` : ''}
        <button type="button" class="comprar pagar"${estado === 'armando' ? ' disabled' : ''}>${estado === 'armando' ? 'Preparando tu compra…' : 'Finalizar compra'}</button>
        <p class="nota">El envío y el medio de pago se eligen en el paso siguiente, en la tienda de Bilair.</p></footer>`
        : `<div class="vacio"><p>Todavía no agregaste ninguna prenda.</p><button type="button" class="comprar seguir">Ver prendas</button></div>`
    }`;
  // al redibujar, el foco del teclado queda donde estaba
  if (donde) {
    const li = dlg.querySelector(`li[data-i="${donde[0]}"]`);
    const b = [...(li ?? dlg).querySelectorAll<HTMLButtonElement>('button')].find((x) => (x.dataset.suma ?? x.className) === donde[1] && !x.disabled);
    (b ?? dlg.querySelector<HTMLElement>('.cerrar'))?.focus();
  }
}

export function abrirCarrito() {
  estado = 'listo';
  pintar();
  if (!dlg.open) dlg.showModal();
  document.documentElement.classList.add('fija');
  // precios del momento
  void Promise.all([...new Set(lineas.map((l) => l.id))].map((id) => alDia(porId.get(id)!))).then((r) => r.some(Boolean) && estado === 'listo' && pintar());
}

export function agregar(p: Prenda, talle: string | null) {
  const l = lineas.find((x) => x.id === p.id && x.talle === talle);
  if (l) l.n = Math.min(MAX, l.n + 1);
  else lineas.unshift({ id: p.id, talle, n: 1 });
  guardar();
  abrirCarrito();
}

// La tienda arma el carrito de verdad y devuelve el enlace para pagar
async function pagar() {
  if (estado === 'armando') return;
  estado = 'armando';
  lineas.forEach((l) => delete l.aviso);
  pintar();
  try {
    const r = await fetch('/api/carrito', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: JSON.stringify({ items: lineas.map((l) => ({ slug: porId.get(l.id)!.slug, talle: l.talle, n: l.n })) }),
    });
    const d = (await r.json()) as { url?: string; faltan?: { slug: string; talle: string | null; hay: number | null }[] };
    if (d.url) return void location.assign(d.url);
    if (!d.faltan) throw new Error();
    for (const f of d.faltan) {
      const l = lineas.find((x) => porId.get(x.id)!.slug === f.slug && x.talle === f.talle);
      if (l) l.aviso = f.hay ? `${f.hay === 1 ? 'Queda' : 'Quedan'} ${f.hay}. Bajá la cantidad.` : f.hay === 0 ? 'Se agotó. Quitala para seguir.' : 'No hay tantas. Bajá la cantidad.';
    }
    estado = 'listo';
  } catch {
    estado = 'error';
  }
  pintar();
}

export function montarCarrito() {
  leer();
  pintar();
  boton.addEventListener('click', abrirCarrito);
  dlg.addEventListener('click', (e) => {
    const t = e.target as Element, b = t.closest('button');
    if (t === dlg || b?.matches('.cerrar, .seguir')) return dlg.close();
    if (!b || estado === 'armando') return;
    if (b.matches('.pagar')) return void pagar();
    const i = Number(b.closest('li')?.dataset.i);
    if (b.dataset.suma) {
      lineas[i].n = Math.min(MAX, Math.max(1, lineas[i].n + Number(b.dataset.suma)));
      delete lineas[i].aviso;
    } else lineas.splice(i, 1);
    estado = 'listo';
    guardar();
    pintar();
  });
  // otra pestaña cambió el carrito, o se vuelve de la tienda con el botón atrás
  addEventListener('storage', (e) => e.key === CLAVE && (leer(), pintar()));
  addEventListener('pageshow', (e) => e.persisted && ((estado = 'listo'), pintar()));
}

