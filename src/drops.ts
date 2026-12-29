import { arrastrar } from './arrastrar';
import { banco } from './fluir';
import { gente } from './gente';
import { PRENDAS, foto, pesos, porId, type Prenda } from './datos';

// Del más nuevo al más viejo. Las fotos son de la campaña de cada drop.
const DROPS = [
  { id: 'argentina', titulo: 'Argentina', fotos: [['buzo-escudo-nzf9q', 'f2'], ['remera-frambuezas-qvpdl', 'f3']] },
  { id: 'mundial', titulo: 'Mundial', fotos: [['elijo-creer-14yso', 'f0'], ['la-mano-de-dios-a9ax0', 'f0']] },
  { id: 'espana', titulo: 'España', fotos: [['remera-metropolis-negra-ism4j', 'f0'], ['remera-hostia-negra-wqafm', 'f3']] },
  { id: 'despegue', titulo: 'El Despegue', fotos: [['remera-stone-33', 'f1'], ['remera-blanca-wanderlust', 'f3']] },
  { id: 'accesorios', titulo: 'Gorras y pantalones', fotos: [['pantalon-baggy-gris', 'f1'], ['gorra-b-natural-t7nsd', 'f0']] },
] as const;

const tarjeta = (p: Prenda) => {
  const a = p.m[0] ?? p.f[0];
  const b = p.m[0] ? p.f[0] ?? p.m[1] : p.f[1];
  return `<li><button class="prenda" type="button" data-id="${p.id}">
    <span class="tile"><img src="${foto(p, a)}" alt="" width="720" height="900" loading="lazy" decoding="async" />${
      b ? `<img class="puesta" src="${foto(p, b)}" alt="" loading="lazy" decoding="async" />` : ''
    }${p.stock ? '' : '<span class="agotada">Agotada</span>'}</span>
    <span class="nombre">${p.nombre}</span>
    <span class="precio">${pesos(p.precio)}${p.antes ? ` <s>${pesos(p.antes)}</s>` : ''}</span>
    <span class="transf">${pesos(p.transf)} con transferencia</span>
  </button></li>`;
};

const campania = ([id, f]: readonly [string, string]) => `<li class="campania"><img src="/prendas/${id}/${f}.webp" alt="" loading="lazy" decoding="async" /></li>`;

export function montarDrops(cont: HTMLElement, abrir: (p: Prenda) => void) {
  cont.innerHTML = DROPS.map((d) => {
    const L = PRENDAS.filter((p) => p.drop === d.id);
    const items = L.map(tarjeta);
    if (L.length > 8) items.splice(6, 0, campania(d.fotos[1]));
    else items.push(campania(d.fotos[1]));
    return `<section class="drop" id="${d.id}" aria-labelledby="t-${d.id}">
      <header><h2 id="t-${d.id}">${d.titulo}</h2>
        <div class="mandos">
          <button type="button" class="todas" aria-expanded="false">Ver las ${L.length}</button>
          <button type="button" class="flecha" data-dir="-1" aria-label="Anteriores"><svg viewBox="0 0 24 24"><path d="M15 4 7 12l8 8"/></svg></button>
          <button type="button" class="flecha" data-dir="1" aria-label="Siguientes"><svg viewBox="0 0 24 24"><path d="m9 4 8 8-8 8"/></svg></button>
        </div></header>
      <ul class="riel">${campania(d.fotos[0])}${items.join('')}</ul>
    </section>`;
  }).join('');
  cont.querySelector('#argentina')!.insertAdjacentHTML('afterend', banco('dia') + gente() + banco('noche', 'ocaso'));
  cont.insertAdjacentHTML('afterbegin', banco('noche', 'bajada'));
  cont.insertAdjacentHTML('beforeend', banco('dia'));

  // Las fotos aparecen de a poco cuando terminan de cargar
  for (const e of ['load', 'error']) cont.addEventListener(e, (x) => (x.target as Element).classList.add('ya'), true);

  cont.addEventListener('click', (e) => {
    const b = (e.target as Element).closest('button');
    if (!b) return;
    const drop = b.closest('.drop')!;
    const riel = drop.querySelector<HTMLElement>('.riel')!;
    if (b.dataset.id) abrir(porId.get(b.dataset.id)!);
    else if (b.dataset.dir) riel.scrollBy({ left: Number(b.dataset.dir) * riel.clientWidth * 0.8, behavior: 'smooth' });
    else {
      const cambiar = () => {
        const abierto = drop.classList.toggle('grilla');
        b.setAttribute('aria-expanded', String(abierto));
        b.textContent = abierto ? 'Ver menos' : `Ver las ${riel.querySelectorAll('.prenda').length}`;
        [...riel.children].forEach((li) => ((li as HTMLElement).style.transform = ''));
        if (!abierto) drop.scrollIntoView({ block: 'start', behavior: 'instant' });
      };
      // cada prenda viaja de su lugar en la fila a su lugar en la grilla
      if (!document.startViewTransition || matchMedia('(prefers-reduced-motion: reduce)').matches) return cambiar();
      const viajan = ([...riel.children] as HTMLElement[]).filter((li) => li.className !== 'campania').slice(0, 10);
      viajan.forEach((li, i) => (li.style.viewTransitionName = `prenda-${i}`));
      document.startViewTransition(cambiar).finished.finally(() => viajan.forEach((li) => (li.style.viewTransitionName = '')));
    }
  });

  // Las flechas se apagan en las puntas
  cont.querySelectorAll<HTMLElement>('.riel').forEach((riel) => {
    const [a, b] = riel.parentElement!.querySelectorAll<HTMLButtonElement>('.flecha');
    const ver = () => {
      a.disabled = riel.scrollLeft < 8;
      b.disabled = riel.scrollLeft > riel.scrollWidth - riel.clientWidth - 8;
    };
    riel.addEventListener('scroll', ver, { passive: true });
    new ResizeObserver(ver).observe(riel);
    arrastrar(riel);
  });
}
