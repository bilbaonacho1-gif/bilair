import { ICONO, PALABRA } from './logo';
import { montarHero } from './hero';
import { montarDrops } from './drops';
import { montarCarrito } from './carrito';
import { abrirFicha } from './ficha';
import { fluir } from './fluir';

const letras = PALABRA.map((d) => `<path d="${d}"/>`).join('');
const palabra = `<svg viewBox="0 0 1000 190" fill-rule="evenodd" aria-hidden="true">${letras}</svg>`;

document.querySelector('.marca')!.innerHTML = `<svg viewBox="0 0 1000 672" aria-hidden="true"><path fill-rule="evenodd" d="${ICONO}"/></svg>${palabra}`;
document.querySelector('.palabra')!.innerHTML = palabra;
document.querySelector('.firma')!.innerHTML = palabra;

montarDrops(document.querySelector('.drops')!, abrirFicha);
montarHero(document.querySelector('.hero')!, abrirFicha);
montarCarrito();
fluir();

// la página queda quieta mientras haya una ficha o el carrito abierto
for (const d of document.querySelectorAll('dialog'))
  d.addEventListener('close', () => document.documentElement.classList.toggle('fija', !!document.querySelector('dialog[open]')));
