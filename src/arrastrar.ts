// Arrastrar una fila con el mouse: sigue la mano y al soltar resbala hasta acomodarse en una prenda.
// En el celular no hace falta, el dedo ya mueve la fila.
export function arrastrar(riel: HTMLElement) {
  let id = -1, x0 = 0, s0 = 0, xa = 0, ta = 0, vel = 0, movio = false, cuadro = 0;
  const frenar = () => {
    cancelAnimationFrame(cuadro);
    cuadro = 0;
    riel.classList.remove('arrastrando');
  };
  // que el navegador no se lleve la foto
  riel.addEventListener('dragstart', (e) => e.preventDefault());
  riel.addEventListener('pointerdown', (e) => {
    frenar();
    movio = false;
    if (e.pointerType !== 'mouse' || e.button || riel.scrollWidth <= riel.clientWidth + 4) return;
    id = e.pointerId;
    x0 = xa = e.clientX;
    s0 = riel.scrollLeft;
    ta = e.timeStamp;
    vel = 0;
  });
  riel.addEventListener('wheel', () => cuadro && frenar(), { passive: true });
  addEventListener('pointermove', (e) => {
    if (e.pointerId !== id) return;
    if (!movio) {
      if (Math.abs(e.clientX - x0) < 6) return;
      movio = true;
      riel.setPointerCapture(id);
      riel.classList.add('arrastrando');
    }
    riel.scrollLeft = s0 + x0 - e.clientX;
    const dt = Math.max(1, e.timeStamp - ta);
    vel += ((xa - e.clientX) / dt - vel) * Math.min(1, dt / 40);
    xa = e.clientX;
    ta = e.timeStamp;
  });
  const soltar = (e: PointerEvent) => {
    if (e.pointerId !== id) return;
    id = -1;
    if (!movio) return;
    if (e.timeStamp - ta > 90) vel = 0; // la mano se quedó quieta antes de soltar
    const max = riel.scrollWidth - riel.clientWidth, desde = riel.scrollLeft;
    const libre = Math.min(max, Math.max(0, desde + vel * 380));
    const margen = parseFloat(getComputedStyle(riel).scrollPaddingLeft) || 0;
    const paradas = [...riel.children].map((li) => Math.min(max, Math.max(0, (li as HTMLElement).offsetLeft - riel.offsetLeft - margen)));
    const hasta = max - libre < 40 ? max : paradas.reduce((a, b) => (Math.abs(b - libre) < Math.abs(a - libre) ? b : a), 0);
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
      riel.scrollLeft = hasta;
      return frenar();
    }
    const t0 = performance.now(), dur = Math.min(900, 380 + Math.abs(hasta - desde) * 0.7);
    const paso = (t: number) => {
      const k = Math.min(1, Math.max(0, (t - t0) / dur));
      riel.scrollLeft = desde + (hasta - desde) * (1 - Math.pow(1 - k, 4));
      if (k < 1) cuadro = requestAnimationFrame(paso);
      else frenar();
    };
    cuadro = requestAnimationFrame(paso);
  };
  addEventListener('pointerup', soltar);
  addEventListener('pointercancel', soltar);
  // soltar después de arrastrar no abre la prenda
  riel.addEventListener('click', (e) => {
    if (!movio) return;
    movio = false;
    e.stopPropagation();
    e.preventDefault();
  }, true);
}
