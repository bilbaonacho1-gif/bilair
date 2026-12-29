import { foto, pesos, porId } from './datos';

// «Así se lleva»: fotos de campaña y qué prendas se ven en cada una (la primera es la principal).
// Si la persona de la foto tiene Instagram, se agrega ig: 'usuario' y aparece su @ con enlace.
const FOTOS: { img: string; prendas: string[]; ig?: string }[] = [
  { img: 'remera-metropolis-negra-ism4j-1', prendas: ['remera-metropolis-negra-ism4j'] },
  { img: 'buzo-escudo-nzf9q-2', prendas: ['buzo-escudo-nzf9q', 'buzo-oid-1va3m'] },
  { img: 'buzo-negro-soulset-1', prendas: ['buzo-negro-soulset', 'gorro-negro-culture-in-motion'] },
  { img: 'la-mano-de-dios-a9ax0-0', prendas: ['la-mano-de-dios-a9ax0'] },
  { img: 'buzo-hostia-rojo-mm3s7-0', prendas: ['buzo-hostia-rojo-mm3s7'] },
  { img: 'remera-frambuesa-negra-cheg4-0', prendas: ['buzo-frambueza-407xd', 'remera-frambuesa-negra-cheg4'] },
  { img: 'remera-stone-bilair-2', prendas: ['remera-stone-bilair', 'remera-blanca-soulset'] },
  { img: 'remera-churro-blanca-wcetq-0', prendas: ['remera-churro-blanca-wcetq'] },
  { img: 'buzo-negro-11-2', prendas: ['buzo-negro-11', 'gorro-blanco-culture-in-motion'] },
  { img: 'remera-fernet-ynyos-0', prendas: ['remera-fernet-ynyos'] },
  { img: 'remera-valencia-beige-oj9km-0', prendas: ['remera-valencia-beige-oj9km', 'gorra-b-natural-t7nsd'] },
  { img: 'remera-stone-33-1', prendas: ['remera-stone-33', 'remera-blanca-wanderlust'] },
];

const flecha = (dir: number, txt: string, d: string) =>
  `<button type="button" class="flecha" data-dir="${dir}" aria-label="${txt}"><svg viewBox="0 0 24 24"><path d="${d}"/></svg></button>`;

export const gente = () => `<section class="drop gente" id="gente" aria-labelledby="t-gente">
  <header><h2 id="t-gente">Así se lleva</h2>
    <div class="mandos">
      <a class="todas" href="https://www.instagram.com/bilair.st/">Seguinos en @bilair.st</a>
      ${flecha(-1, 'Anteriores', 'M15 4 7 12l8 8')}${flecha(1, 'Siguientes', 'm9 4 8 8-8 8')}
    </div></header>
  <ul class="riel">${FOTOS.map(({ img, prendas, ig }) => {
    const L = prendas.map((id) => porId.get(id)!).filter(Boolean);
    return `<li class="look">
      <button type="button" class="retrato" data-id="${L[0].id}" aria-label="Ver ${L[0].nombre}"><img src="/gente/${img}.webp" alt="" width="1000" height="1333" loading="lazy" decoding="async" /></button>
      ${ig ? `<a class="arroba" href="https://www.instagram.com/${ig}/">@${ig}</a>` : ''}
      <div class="lleva">${L.map(
        (p) => `<button type="button" data-id="${p.id}"><img src="${foto(p, p.m[0] ?? p.f[0])}" alt="" loading="lazy" decoding="async" /><span><b>${p.nombre}</b>${p.stock ? pesos(p.precio) : 'Agotada'}</span></button>`,
      ).join('')}</div>
    </li>`;
  }).join('')}</ul>
</section>`;
