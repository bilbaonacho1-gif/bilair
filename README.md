# BILAIR

Página de presentación: un avión negro llega sobre un mar de nubes, pasa por encima con BIL bajo un ala y AIR bajo la otra, y las letras quedan en el cielo formando el logo. Al final se entra al vestidor o a la tienda (bilair.com.ar).

## Página

- `index.html`, `src/main.ts`, `src/style.css`. Vite y TypeScript, sin framework.
- `npm install`, `npm run dev`, `npm run build`. Vercel publica `main`.
- Los videos y las imágenes están en `public/film`: una versión horizontal (16:9) y otra vertical para celulares.
- Si el navegador no puede reproducir el video, o si la persona pidió menos movimiento, se muestra directamente el cuadro final.

## Vestidor

Un perchero y un maniquí sobre las nubes (`src/vestidor.ts`; se entra directo con `/#vestidor`). Se elige una prenda del perchero, el maniquí se la pone, y se puede girar y cambiar de color.

- Son renders por capas sobre un lienzo de 2240 × 2000: fondo, una imagen por percha y el maniquí en 48 ángulos por prenda y color. Están en `public/vestidor`.
- `src/perchero.json`: prendas del perchero y su lugar. `src/colores.json`: nombre y tono de cada pastilla.
- Las prendas son lisas y de muestra. Cómo regenerarlas: `film/vestidor/LEEME.md`.

## Película

Está en `film/` y se genera con `film/render.sh`:

- `choreo.py`: recorrido del avión y de la cámara, y momento en que se despegan las letras.
- `scene.py`: avión, luces y letras en Blender (Cycles).
- `clouds.py`: nubes volumétricas y cielo.
- `comp.py`, `full.py`, `salida.py`: composición, color y archivos para la web.

Si cambian el tamaño o la posición del logo en `choreo.py` (`logo`, `logo_y`), hay que actualizar `--logo-w` y `--logo-y` en `src/style.css`.

## Créditos

Avión: “Airbus A319” de [Pincel de Alas](https://sketchfab.com/3d-models/airbus-a319-pincel-de-alas-1a63d67a03be499393f2171f646ccecf), licencia [CC BY 4.0](http://creativecommons.org/licenses/by/4.0/), repintado y modificado.

La versión anterior del sitio (ropero, drops, mapa, Virtual Fit) está en el commit `d1e5fdc`.
