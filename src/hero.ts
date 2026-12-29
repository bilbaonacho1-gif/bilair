import carrusel from './carrusel.json';
import { porId, type Prenda } from './datos';
import { tactil } from './fluir';

const quieto = matchMedia('(prefers-reduced-motion: reduce)');
const lim = (x: number, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const espera = (ms: number) => new Promise<void>((r) => setTimeout(r, ms));

export function montarHero(hero: HTMLElement, abrir: (p: Prenda) => void) {
  const $ = <T extends HTMLElement>(s: string) => hero.querySelector<T>(s)!;
  const arco = $('.arco'), palabra = $('.palabra'), polvo = $('.polvo'), frente = $('.frente'), escena = $('.escena');

  // El carrusel es un cilindro visto desde adentro: al centro las prendas quedan lejos, a los costados pasan cerca.
  const prendas = (carrusel as [string, number, number][]).filter(([id]) => porId.get(id)?.stock);
  const paso = 360 / prendas.length;
  arco.innerHTML = prendas
    .map(([id, w, h]) => `<div class="cuelga"><img src="/carrusel/${id}.webp" width="${w}" height="${h}" alt="" data-id="${id}" draggable="false" /></div>`)
    .join('');
  const items = [...arco.children] as HTMLElement[];

  let giro = 0, vel = 0, entrada = 1, foco = 0;
  let radio = 600, visible = true, previo = 0, arrastre: { x: number; id: number; mov: number } | null = null;

  let recorrido = 1;
  const medir = () => {
    recorrido = hero.offsetHeight - escena.offsetHeight || 1;
    // la cámara está en el centro: cuanto más angosto el radio frente a la pantalla, más se cierra la curva
    const abre = Math.tan((paso * Math.PI) / 180) / 1.14;
    const lado = Math.min(Math.max(innerWidth * 0.5 * abre, 112), escena.clientHeight * 0.27);
    radio = lado / abre;
    arco.style.perspective = `${radio}px`;
    arco.style.setProperty('--lado', `${lado}px`);
  };

  const pintar = (t: number) => {
    items.forEach((el, i) => {
      let a = (i * paso + giro + entrada * -110) % 360;
      if (a > 180) a -= 360;
      if (a < -180) a += 360;
      const ve = Math.abs(a) < 70;
      // las que no se ven quedan listas pero transparentes: esconderlas obliga a redibujarlas al volver
      el.style.pointerEvents = ve ? '' : 'none';
      if (!ve) return void (el.style.opacity = '0');
      const flota = quieto.matches ? 0 : Math.sin(t / 1300 + i * 1.7) * radio * 0.008;
      // y el riel hace un arco: baja hacia los costados
      const arqueo = (1 - Math.cos((a * Math.PI) / 180)) * radio * 0.17;
      el.style.transform = `translate(-50%,-50%) translateZ(${radio}px) rotateY(${-a}deg) translate3d(0,${flota + arqueo}px,${-radio}px)`;
      el.style.opacity = String(lim((70 - Math.abs(a)) / 10) * lim((1 - entrada) * 1.6));
    });
  };

  const cuadro = (t: number) => {
    const dt = Math.min(50, t - previo);
    previo = t;
    if (document.documentElement.classList.contains('fija')) return void requestAnimationFrame(cuadro);
    if (!arrastre) {
      vel *= Math.exp(-dt / 420);
      foco += ((arco.matches(':hover') ? 1 : 0) - foco) * lim(dt / 260);
      const deriva = quieto.matches ? 0 : -0.0042 * (1 - foco * 0.85);
      giro += (vel + deriva) * dt;
    }
    pintar(t);
    if (visible) requestAnimationFrame(cuadro);
  };

  // Al bajar, el sol se pone, el logo se hunde en las nubes y se hace de noche
  const atardecer = () => {
    const p = lim(scrollY / recorrido);
    escena.style.setProperty('--p', p.toFixed(4));
    document.body.classList.toggle('anochece', p > 0.42);
  };

  new IntersectionObserver(([e]) => {
    const antes = visible;
    visible = e.isIntersecting;
    if (visible && !antes) {
      previo = performance.now();
      requestAnimationFrame(cuadro);
    }
  }).observe(hero);

  arco.addEventListener('pointerdown', (e) => {
    if (e.button) return;
    arrastre = { x: e.clientX, id: e.pointerId, mov: 0 };
    vel = 0;
  });
  addEventListener('pointermove', (e) => {
    if (!arrastre || e.pointerId !== arrastre.id) return;
    const dx = e.clientX - arrastre.x;
    arrastre.x = e.clientX;
    arrastre.mov += Math.abs(dx);
    const g = ((dx / radio) * 180) / Math.PI;
    giro += g;
    vel = vel * 0.6 + (g / 16) * 0.4;
    if (arrastre.mov > 6) arco.classList.add('arrastrando');
  });
  const soltar = (e: PointerEvent) => {
    if (!arrastre || e.pointerId !== arrastre.id) return;
    const toque = arrastre.mov < 7 && e.type === 'pointerup';
    arrastre = null;
    arco.classList.remove('arrastrando');
    if (!toque) return;
    const id = (e.target as HTMLElement).dataset?.id;
    if (id) abrir(porId.get(id)!);
  };
  addEventListener('pointerup', soltar);
  addEventListener('pointercancel', soltar);
  arco.addEventListener('wheel', (e) => {
    if (Math.abs(e.deltaX) <= Math.abs(e.deltaY)) return;
    e.preventDefault();
    giro -= e.deltaX * 0.06;
  }, { passive: false });

  // no con 'resize': en el celular salta cada vez que se esconde la barra del navegador
  new ResizeObserver(() => (medir(), atardecer())).observe(escena);
  addEventListener('scroll', atardecer, { passive: true });
  medir();
  atardecer();
  requestAnimationFrame(cuadro);

  // Nube que salta con el golpe: se abre hacia afuera del centro
  const nube = (x: number, y: number) => {
    const fuera = (x / escena.clientWidth - 0.5) * 2;
    for (let k = 0; k < (tactil ? 4 : 8); k++) {
      const p = document.createElement('i');
      const r = 7 + Math.random() * 11;
      p.style.cssText = `left:${x}px;top:${y}px;width:${r}vmax;height:${r * 0.7}vmax`;
      polvo.append(p);
      const dx = fuera * (5 + Math.random() * 13) + (Math.random() - 0.5) * 15, dy = -3 - Math.random() * 10;
      p.animate(
        [
          { transform: 'translate(-50%,-20%) scale(.3)', opacity: 0 },
          { transform: `translate(calc(-50% + ${dx * 0.65}vmax),calc(-40% + ${dy}vmax)) scale(1.05)`, opacity: 0.95, offset: 0.2 },
          { transform: `translate(calc(-50% + ${dx}vmax),calc(-40% + ${dy * 0.55}vmax)) scale(1.9)`, opacity: 0 },
        ],
        { duration: 1300 + Math.random() * 900, easing: 'cubic-bezier(.1,.75,.25,1)' },
      ).finished.then(() => p.remove(), () => p.remove());
    }
  };

  const trazos = [...palabra.querySelectorAll('path')];
  // El golpe del bloque: tiembla la vista y las nubes se hunden y vuelven despacio
  const golpe = () => {
    const s = innerHeight * 0.017;
    escena.animate(
      (tactil ? [0, 1, 0] : [0, 1, -0.62, 0.38, -0.2, 0.09, 0]).map((k, n) => ({ transform: `translate(${(n % 2 ? 0.35 : -0.35) * k * s}px,${k * s}px) scale(${1 + Math.abs(k) * 0.02})` })),
      { duration: 620, easing: 'ease-out' },
    );
    for (const [el, d] of [[frente, 5], [$('.nubes'), 1.6]] as const)
      el.animate([{ translate: '0 0' }, { translate: `0 ${d}%`, offset: 0.13, easing: 'cubic-bezier(.3,0,.2,1)' }, { translate: `0 ${-d * 0.18}%`, offset: 0.62, easing: 'ease-in-out' }, { translate: '0 0' }], {
        duration: 1500, easing: 'ease-out', composite: 'add',
      });
  };
  // La letra llega con peso: se hunde en la nube y sube lento a su lugar. No rebota.
  const posar = (i: number) => {
    hero.dataset.estado = 'cayendo';
    const l = trazos[i];
    l.style.opacity = '1';
    l.animate(
      [
        { transform: 'translateY(0) scaleY(1)', easing: 'cubic-bezier(.1,.7,.3,1)' },
        { transform: 'translateY(20px) scaleY(.955)', offset: 0.14, easing: 'cubic-bezier(.35,0,.2,1)' },
        { transform: 'translateY(0) scaleY(1)' },
      ],
      { duration: 1050 },
    );
    if (!i) golpe();
    const b = l.getBoundingClientRect(), c = escena.getBoundingClientRect();
    nube(b.left + b.width / 2 - c.left, b.bottom - c.top - b.height * 0.08);
  };
  // Sin avión, BILAIR cae entero desde arriba
  const caer = () => {
    const alto = palabra.getBoundingClientRect().bottom * (1000 / palabra.clientWidth);
    trazos.forEach((l, i) => {
      l.style.opacity = '1';
      l.animate([{ transform: `translateY(${-alto}px)` }, { transform: 'none' }], {
        duration: 560, delay: 260, easing: 'cubic-bezier(.55,0,.95,.5)', fill: 'backwards',
      }).onfinish = () => posar(i);
    });
  };

  const llegar = () => {
    const t0 = performance.now(), dur = 2300;
    const f = (t: number) => {
      const k = lim((t - t0) / dur);
      entrada = Math.pow(1 - k, 4);
      if (k < 1) requestAnimationFrame(f);
      else entrada = 0;
    };
    requestAnimationFrame(f);
  };

  // El avión se ve una vez por visita; si recargás la página, de nuevo
  const conAvion = () => {
    try {
      const [n] = performance.getEntriesByType('navigation') as PerformanceNavigationTiming[];
      const visto = sessionStorage.getItem('vuelo') && n?.type !== 'reload';
      sessionStorage.setItem('vuelo', '1');
      return !visto;
    } catch {
      return true;
    }
  };

  void (async () => {
    const lejos = () => scrollY > innerHeight * 0.5;
    if (quieto.matches || lejos()) {
      entrada = 0;
      hero.dataset.estado = 'quieto';
      return;
    }
    const imgs = [...hero.querySelectorAll<HTMLImageElement>('.cielo,.nubes,.frente'), ...items.slice(0, 6).map((x) => x.firstElementChild as HTMLImageElement)];
    const listas = Promise.race([Promise.allSettled(imgs.map((i) => i.decode())), espera(3000)]);
    let tarde = false;
    const vuelo = conAvion()
      ? await Promise.race([
          import('./avion').then((m) => m.prepararVuelo($('.cabina'), palabra.firstElementChild!, (n) => escena.style.setProperty('--mira', n.toFixed(4)))).then((v) => (tarde ? (v.cerrar(), null) : v)).catch(() => null),
          espera(6000).then(() => ((tarde = true), null)),
        ])
      : null;
    await listas;
    let posadas = 0;
    if (vuelo && !lejos()) {
      hero.dataset.estado = 'volando';
      trazos.forEach((l) => (l.style.opacity = '0'));
      // tocar, bajar o apretar una tecla saltea el vuelo
      const corte = new AbortController();
      for (const e of ['pointerdown', 'wheel', 'keydown', 'touchmove']) addEventListener(e, () => vuelo.cerrar(), { passive: true, signal: corte.signal });
      await vuelo.volar((i) => (posadas++, posar(i)));
      corte.abort();
    } else vuelo?.cerrar();
    hero.dataset.estado = 'cayendo';
    if (posadas) {
      trazos.forEach((l) => (l.style.opacity = '1'));
      await espera(420);
    } else {
      caer();
      await espera(1350);
    }
    llegar();
    hero.dataset.estado = 'listo';
  })();
}
