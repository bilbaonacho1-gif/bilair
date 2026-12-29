import Lenis from 'lenis';

const quieto = matchMedia('(prefers-reduced-motion: reduce)');
// En el celular el dedo ya trae su inercia, y lo que se mueve por código pegado al desplazamiento llega un instante tarde y tiembla
export const tactil = matchMedia('(hover: none)').matches;
const lim = (x: number) => Math.min(1, Math.max(0, x));

// Un banco de nubes entre dos momentos del cielo
export const banco = (tipo: 'dia' | 'noche', extra = '') =>
  `<div class="banco ${tipo === 'dia' ? 'dia' : 'cae'} ${extra}" aria-hidden="true"><img class="atras" src="/cielo/${tipo === 'dia' ? 'dia-lejos' : tipo}.webp" alt="" /><img class="delante" src="/cielo/${tipo}.webp" alt="" /></div>`;

// Todo lo que se mueve con el desplazamiento, en un solo lugar: inercia, nubes, rieles y color de la barra
export function fluir() {
  if (!quieto.matches && !tactil) {
    const lenis = new Lenis({ autoRaf: true, lerp: 0.085, anchors: { offset: 0 }, prevent: (n) => n.nodeName === 'DIALOG' });
    // el teclado manda: corta el envión que venga de la rueda
    addEventListener('keydown', (e) => {
      if (/^(End|Home|Page|Arrow| )/.test(e.key) && lenis.isScrolling === 'smooth') lenis.scrollTo(scrollY, { immediate: true, force: true });
    });
    quieto.addEventListener('change', () => lenis.destroy(), { once: true });
  }
  const raiz = document.documentElement, tema = document.querySelector<HTMLMetaElement>('meta[name=theme-color]')!;
  const bancos = [...document.querySelectorAll<HTMLElement>('.banco')];
  const rieles = [...document.querySelectorAll<HTMLElement>('.riel')];
  let zonas: { el: HTMLElement; y: number; h: number }[] = [], filas: typeof zonas = [];
  const alto = (el: HTMLElement) => ({ el, y: el.getBoundingClientRect().top + scrollY, h: el.offsetHeight });

  const pintar = () => {
    const y = scrollY, H = innerHeight;
    // la barra toma el color del cielo que tiene detrás
    const cielo = (alto: number) => {
      let t = '';
      for (const z of zonas) if (alto > z.y + z.h * 0.62) t = z.el.classList.contains('dia') ? 'claro' : 'oscuro';
      return t;
    };
    const tono = cielo(y + 40);
    document.body.classList.toggle('noche-cerrada', tono === 'oscuro');
    document.body.classList.toggle('claro', tono === 'claro');
    // y las barras del navegador del celular también, para que no quede una franja de otro color
    const fija = raiz.classList.contains('fija');
    const color = (t: string) => (fija ? '#170d09' : t === 'claro' ? '#ff5500' : t === 'oscuro' ? '#0b0605' : '#d94303');
    const abajo = color(cielo(y + H * 0.95)), arriba = color(tono);
    if (raiz.dataset.fondo !== abajo) raiz.style.backgroundColor = raiz.dataset.fondo = abajo;
    if (tema.content !== arriba) tema.content = arriba;
    if (quieto.matches || tactil) return;
    for (const z of zonas) {
      const k = (z.y + z.h / 2 - y - H / 2) / H; // 0 = centrado en la pantalla
      if (Math.abs(k) > 1.2) continue;
      (z.el.children[0] as HTMLElement).style.transform = `translate3d(${k * 7}%,${k * -9}%,0) scaleX(-1)`;
      (z.el.children[1] as HTMLElement).style.transform = `translate3d(${k * -5}%,${k * 16}%,0)`;
    }
    // las prendas entran deslizándose de costado, cada una un poco más atrás que la anterior
    for (const z of filas) {
      const e = lim((z.y - y - H * 0.42) / (H * 0.62));
      const abierta = z.el.parentElement!.classList.contains('grilla');
      if (z.el.dataset.e === String(e) + abierta) continue;
      z.el.dataset.e = String(e) + abierta;
      const x = e * e * innerWidth * 0.1;
      for (let i = 0; i < Math.min(8, z.el.children.length); i++)
        (z.el.children[i] as HTMLElement).style.transform = e && !abierta ? `translate3d(${x * (1 + i * 0.55)}px,0,0)` : '';
    }
  };
  let pedido = 0;
  const pedir = () => (pedido ||= requestAnimationFrame(() => ((pedido = 0), pintar())));
  const medir = () => ((zonas = bancos.map(alto)), (filas = rieles.map(alto)), pedir());
  addEventListener('scroll', pedir, { passive: true });
  addEventListener('resize', medir);
  new ResizeObserver(medir).observe(document.querySelector('main')!);
  new MutationObserver(pedir).observe(raiz, { attributeFilter: ['class'] });
  medir();
  if (!tactil || quieto.matches) return;
  // en el celular cada fila entra deslizándose una sola vez, por su cuenta
  const entra = new IntersectionObserver((L) => {
    for (const { isIntersecting, target } of L) {
      if (!isIntersecting) continue;
      entra.unobserve(target);
      [...target.children].slice(0, 4).forEach((li, i) =>
        li.animate([{ transform: `translate3d(${60 + i * 50}px,0,0)` }, { transform: 'translate3d(0,0,0)' }], { duration: 900, easing: 'cubic-bezier(.16,.8,.24,1)' }),
      );
    }
  }, { rootMargin: '0px 0px -4% 0px' });
  rieles.forEach((r) => entra.observe(r));
}
