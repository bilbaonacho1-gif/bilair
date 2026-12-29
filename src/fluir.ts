import Lenis from 'lenis';

const quieto = matchMedia('(prefers-reduced-motion: reduce)');
const lim = (x: number) => Math.min(1, Math.max(0, x));

// Un banco de nubes entre dos momentos del cielo
export const banco = (tipo: 'dia' | 'noche', extra = '') =>
  `<div class="banco ${tipo === 'dia' ? 'dia' : 'cae'} ${extra}" aria-hidden="true"><img class="atras" src="/cielo/${tipo === 'dia' ? 'dia-lejos' : tipo}.webp" alt="" /><img class="delante" src="/cielo/${tipo}.webp" alt="" /></div>`;

// Todo lo que se mueve con el desplazamiento, en un solo lugar: inercia, nubes, rieles y color de la barra
export function fluir() {
  if (!quieto.matches) {
    const lenis = new Lenis({ autoRaf: true, lerp: 0.085, anchors: { offset: 0 }, prevent: (n) => n.nodeName === 'DIALOG' });
    // el teclado manda: corta el envión que venga de la rueda
    addEventListener('keydown', (e) => {
      if (/^(End|Home|Page|Arrow| )/.test(e.key) && lenis.isScrolling === 'smooth') lenis.scrollTo(scrollY, { immediate: true, force: true });
    });
    quieto.addEventListener('change', () => lenis.destroy(), { once: true });
  }
  const barra = document.querySelector<HTMLElement>('.barra')!;
  const bancos = [...document.querySelectorAll<HTMLElement>('.banco')];
  const rieles = [...document.querySelectorAll<HTMLElement>('.riel')];
  let zonas: { el: HTMLElement; y: number; h: number }[] = [], filas: typeof zonas = [];
  const alto = (el: HTMLElement) => ({ el, y: el.getBoundingClientRect().top + scrollY, h: el.offsetHeight });

  const pintar = () => {
    const y = scrollY, H = innerHeight;
    // la barra toma el color del cielo que tiene detrás
    let tono = '';
    for (const z of zonas) if (y + barra.offsetHeight / 2 > z.y + z.h * 0.62) tono = z.el.classList.contains('dia') ? 'claro' : 'oscuro';
    document.body.classList.toggle('noche-cerrada', tono === 'oscuro');
    document.body.classList.toggle('claro', tono === 'claro');
    if (quieto.matches) return;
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
  medir();
}
