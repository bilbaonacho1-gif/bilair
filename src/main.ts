/**
 * Presentación de BILAIR: un video de 6 segundos y, al terminar, el logo sobre el cielo.
 * Estados de .film: loading → playing → end. Si el video no puede arrancar, se muestra el final.
 */
import { closeRoom, openRoom, warmRoom } from './vestidor';

const film = document.querySelector<HTMLElement>('.film')!;
const video = film.querySelector<HTMLVideoElement>('video')!;
const skip = film.querySelector<HTMLButtonElement>('[data-skip]')!;
const replay = film.querySelector<HTMLButtonElement>('[data-replay]')!;

/** Segundo en que el logo ya quedó quieto en el cuadro: ahí entran la frase y el botón */
const SETTLED = 5.25;
/** Tiene que coincidir con el @media de style.css */
const tall = matchMedia('(max-aspect-ratio: 6/5)');
const calm = matchMedia('(prefers-reduced-motion: reduce)');

type State = 'loading' | 'playing' | 'settled' | 'end';
const set = (s: State) => (film.dataset.state = s);

const source = () => `/film/bilair-${tall.matches ? 'vertical' : 'horizontal'}.mp4`;

let raf = 0;
function watch() {
  if (film.dataset.state === 'playing' && video.currentTime >= SETTLED) set('settled');
  if (film.dataset.state === 'playing') raf = requestAnimationFrame(watch);
}

function finish() {
  cancelAnimationFrame(raf);
  clearTimeout(giveUp);
  video.pause();
  set('end');
  warmRoom();
}

async function play() {
  set('loading');
  if (!video.src.endsWith(source())) video.src = source();
  video.currentTime = 0;
  try {
    await video.play();
  } catch {
    finish(); // el navegador no deja reproducir solo (por ejemplo, ahorro de batería)
  }
}

let giveUp = 0;
video.addEventListener('playing', () => {
  if (film.dataset.state !== 'loading') return;
  clearTimeout(giveUp);
  set('playing');
  cancelAnimationFrame(raf);
  watch();
});
video.addEventListener('ended', finish);
video.addEventListener('error', finish);
skip.addEventListener('click', finish);
replay.addEventListener('click', () => void play());
addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && film.dataset.state !== 'end') finish();
});
// Si se gira el teléfono a mitad del video, el encuadre ya no sirve: se pasa al final
tall.addEventListener('change', () => film.dataset.state !== 'end' && finish());

// Del cielo al vestidor. Con #vestidor en la dirección se entra directo
const enter = () => {
  if (film.dataset.state !== 'end') finish();
  film.dataset.away = '';
  film.inert = true;
  openRoom();
};
const leave = () => {
  delete film.dataset.away;
  film.inert = false;
  closeRoom();
};
film.querySelector('[data-enter]')!.addEventListener('click', () => {
  history.pushState(null, '', '#vestidor');
  enter();
});
document.querySelector('[data-leave]')!.addEventListener('click', () => {
  history.pushState(null, '', location.pathname + location.search);
  leave();
});
addEventListener('popstate', () => (location.hash === '#vestidor' ? enter() : leave()));

if (location.hash === '#vestidor') enter();
else if (calm.matches) finish();
else {
  // Con una conexión muy lenta no se deja a nadie esperando
  giveUp = window.setTimeout(() => film.dataset.state === 'loading' && finish(), 9000);
  void play();
}

// Al final, el cielo acompaña apenas el movimiento del mouse
if (matchMedia('(hover: hover)').matches && !calm.matches) {
  addEventListener('pointermove', (e) => {
    film.style.setProperty('--px', String(e.clientX / innerWidth - 0.5));
    film.style.setProperty('--py', String(e.clientY / innerHeight - 0.5));
  });
}
