import { enTienda, foto, medidas, pesos, type Prenda } from './datos';

const dlg = document.querySelector<HTMLDialogElement>('.ficha')!;
let actual = '';

const talles = (L: [string, boolean][]) =>
  L.map(([t, hay]) => `<li${hay ? '' : ' class="sin"'}>${t}${hay ? '' : '<span class="oculto"> agotado</span>'}</li>`).join('');

export function abrirFicha(p: Prenda) {
  actual = p.id;
  const g = medidas(p);
  const fotos = [...p.m, ...p.f];
  dlg.innerHTML = `
    <button class="cerrar" type="button" aria-label="Cerrar"><svg viewBox="0 0 24 24"><path d="M5 5l14 14M19 5 5 19"/></svg></button>
    <div class="galeria" tabindex="0" aria-label="Fotos de ${p.nombre}">${fotos
      .map((f, i) => `<img src="${foto(p, f)}" alt="${p.nombre}, foto ${i + 1}" class="${f[0] === 'm' ? 'mock' : ''}" ${i > 1 ? 'loading="lazy"' : ''} />`)
      .join('')}</div>
    <div class="datos">
      <h2 id="ficha-nombre">${p.nombre}</h2>
      <p class="valor"><span data-precio>${pesos(p.precio)}</span>${p.antes ? ` <s>${pesos(p.antes)}</s>` : ''}</p>
      <p class="con"><span data-transf>${pesos(p.transf)}</span> con transferencia</p>
      ${p.talles.length ? `<h3>Talles</h3><ul class="talles">${talles(p.talles)}</ul>` : ''}
      <a class="comprar" href="${enTienda(p)}">${p.stock ? 'Comprar en la tienda' : 'Agotada. Ver en la tienda'}</a>
      ${
        g
          ? `<table><caption>Medidas de la prenda, en centímetros</caption><thead><tr><th scope="col">Talle</th><th scope="col">Ancho</th><th scope="col">Alto</th></tr></thead><tbody>${g
              .map(([t, a, b]) => `<tr><th scope="row">${t}</th><td>${a}</td><td>${b}</td></tr>`)
              .join('')}</tbody></table>`
          : ''
      }
    </div>`;
  if (!dlg.open) dlg.showModal();
  dlg.scrollTop = 0;
  document.documentElement.classList.add('fija');
  void alDia(p);
}

// Precio y talles del momento. Si la tienda no responde, quedan los del catálogo.
async function alDia(p: Prenda) {
  try {
    const r = await fetch(`/api/producto?slug=${encodeURIComponent(p.slug)}`);
    if (!r.ok || !r.headers.get('content-type')?.includes('json')) return;
    const v = (await r.json()) as { precio: number; transf: number | null; stock: boolean; talles: [string, boolean][] };
    if (actual !== p.id) return;
    dlg.querySelector('[data-precio]')!.textContent = pesos(v.precio);
    if (v.transf) dlg.querySelector('[data-transf]')!.textContent = pesos(v.transf);
    const ul = dlg.querySelector('.talles');
    if (ul) ul.innerHTML = talles(v.talles);
    dlg.querySelector('.comprar')!.textContent = v.stock ? 'Comprar en la tienda' : 'Agotada. Ver en la tienda';
  } catch {
    /* sin conexión: se queda con lo publicado */
  }
}

dlg.addEventListener('click', (e) => {
  if (e.target === dlg || (e.target as Element).closest('.cerrar')) dlg.close();
});
dlg.addEventListener('close', () => {
  actual = '';
  document.documentElement.classList.remove('fija');
});
