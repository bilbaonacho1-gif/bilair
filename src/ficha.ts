import { agregar } from './carrito';
import { alDia, enTienda, foto, medidas, pesos, porId, type Prenda } from './datos';

const dlg = document.querySelector<HTMLDialogElement>('.ficha')!;
let actual = '';

// Precio, talles y botón: es lo que se redibuja cuando llegan los datos del momento
const compra = (p: Prenda, elegido: string | null) => {
  const hay = p.talles.filter(([, h]) => h);
  const marca = hay.find(([t]) => t === elegido)?.[0] ?? (hay.length === 1 ? hay[0][0] : null);
  return `<p class="valor"><span>${pesos(p.precio)}</span>${p.antes ? ` <s>${pesos(p.antes)}</s>` : ''}</p>
    <p class="con"><span>${pesos(p.transf)}</span> con transferencia</p>
    ${
      p.talles.length
        ? `<fieldset class="talles"><legend>Talle</legend>${p.talles
            .map(([t, h]) => `<label><input type="radio" name="talle" value="${t}"${h ? '' : ' disabled'}${t === marca ? ' checked' : ''} /><span>${t}${h ? '' : '<i class="oculto"> agotado</i>'}</span></label>`)
            .join('')}</fieldset>`
        : ''
    }
    <p class="falta" role="alert"></p>
    <button type="button" class="comprar"${p.stock ? '' : ' disabled'}>${p.stock ? 'Agregar al carrito' : 'Agotada'}</button>`;
};
const elegido = () => dlg.querySelector<HTMLInputElement>('.talles :checked')?.value ?? null;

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
      <div class="compra">${compra(p, null)}</div>
      <a class="en-tienda" href="${enTienda(p)}">Ver en la tienda</a>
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
  void alDia(p).then((cambio) => {
    if (!cambio || actual !== p.id) return;
    const caja = dlg.querySelector('.compra')!, foco = document.activeElement as HTMLInputElement, dentro = caja.contains(foco);
    caja.innerHTML = compra(p, elegido());
    if (dentro) (foco.value ? caja.querySelector<HTMLElement>(`input[value="${foco.value}"]`) : caja.querySelector<HTMLElement>('.comprar'))?.focus();
  });
}

dlg.addEventListener('click', (e) => {
  const t = e.target as Element;
  if (t === dlg || t.closest('.cerrar')) return dlg.close();
  if (!t.closest('.comprar')) return;
  const p = porId.get(actual)!, talle = elegido();
  if (p.talles.length && !talle) {
    dlg.querySelector('.falta')!.textContent = 'Elegí un talle.';
    dlg.querySelector<HTMLElement>('.talles input:enabled')?.focus();
    return;
  }
  dlg.close();
  agregar(p, talle);
});
dlg.addEventListener('change', () => (dlg.querySelector('.falta')!.textContent = ''));
dlg.addEventListener('close', () => {
  actual = '';
});
