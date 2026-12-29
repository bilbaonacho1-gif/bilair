# Bilair

Web de Bilair: https://bilair.vercel.app. La compra se hace en la tienda (www.bilair.com.ar); esta página solo la enlaza y la lee.

- `src/hero.ts`: el atardecer, la caída del logo y el carrusel curvo.
- `src/avion.ts`: el avión sale del sol con BIL en un ala y AIR en la otra, pasa por encima y suelta las letras, que se arman como BILAIR frente a la cámara y caen en bloque sobre las nubes (three.js, se carga aparte y se libera al terminar). Los tiempos están arriba del archivo. Se ve una vez por visita.
- `src/fluir.ts`: une la página en un solo cielo. Desplazamiento con inercia (Lenis), bancos de nubes entre secciones, prendas que entran deslizándose y barra que toma el color de lo que tiene detrás.
- `src/carrito.ts` y `api/carrito.js`: carrito propio, guardado en el navegador. Al finalizar, `api/carrito.js` revisa el stock, carga las prendas en un carrito de la tienda (Tiendanube) y devuelve el enlace para pagarlo. El pago, el envío y el pedido siguen siendo de la tienda.
- `arte/bancos.py`: genera `noche.webp`, `dia.webp` y `dia-lejos.webp` a partir de `nubes.png` y `frente.png`.
- `arte/capucha.py`: baja la estampa de los buzos Metrópolis, Hostia y Valencia para que quede debajo de la capucha. Deja las imágenes corregidas en `arte/buzos/`; `catalogo.py` y `recortes.py` las usan en lugar de las de la tienda. Va antes que esos dos.
- `arte/corte.py`: recorta la prenda del fondo blanco de la tienda. Las fotos `m*.webp` son transparentes y con sombra; el fondo es `--tela` en `style.css`.
- `src/arrastrar.ts`: arrastrar las filas con el mouse. `src/fluir.ts` también pinta las barras del navegador del celular; en pantallas táctiles no se mueve nada por código pegado al scroll.
- `src/gente.ts`: «Así se lleva», fotos con las prendas etiquetadas. Para mostrar el Instagram de alguien, agregarle `ig: 'usuario'`.
- `src/drops.ts`: los drops, del más nuevo al más viejo. Acá se elige la foto de campaña de cada uno.
- `src/ficha.ts`: la ficha de cada prenda.
- `api/producto.js`: función de Vercel que lee precio y talles al momento desde la ficha pública de la tienda. Si falla, la ficha muestra lo de `src/catalogo.json`.

```
npm install
npm run dev
```

`npm run dev` no levanta `api/`; ahí se ven los datos del catálogo guardado.

## Sumar o actualizar productos

Con Python 3.11 y `numpy pillow opencv-python-headless`:

```
python arte/bajar.py trabajo       # baja las fichas y fotos públicas de la tienda
python arte/catalogo.py trabajo    # arma src/catalogo.json y public/prendas/
python arte/recortes.py trabajo    # prendas del carrusel (la lista está en el archivo)
```

Las fotos de «Así se lleva» se eligen en `arte/gente.txt` y se generan con `python arte/gente.py trabajo`.

Un drop nuevo se agrega en `arte/catalogo.py` (`ORDEN` y `drop()`), en `src/drops.ts` y en el menú de `index.html`.

## El atardecer

Las nubes son un render propio (`arte/nubes.py`, con `numba` y `scipy`):

```
python arte/atardecer.py cielo  trabajo/cielo.png  1600 900  52 6 200  0    60000 .75
python arte/atardecer.py nubes  trabajo/nubes.png  2400 1350 52 6 200  0    60000 .5 .55
python arte/atardecer.py frente trabajo/frente.png 2400 1350 52 6 -100 3000 4000  .5 .62
python arte/capas.py trabajo
```

## El avión

`arte/avion/original.glb` es “Airbus A319” de [Pincel de Alas](https://sketchfab.com/3d-models/airbus-a319-pincel-de-alas-1a63d67a03be499393f2171f646ccecf), licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), sin tren de aterrizaje y repintado. El crédito al pie de la página es obligatorio mientras se use. Para regenerar `public/avion/avion.glb`:

```
npm i --no-save @gltf-transform/core@4 @gltf-transform/extensions@4 @gltf-transform/functions@4 @gltf-transform/cli@4 meshoptimizer
node arte/avion/a-plano.mjs arte/avion/original.glb plano.glb
python arte/avion/modelo.py plano.glb limpio.glb   # necesita trimesh y networkx
npx gltf-transform optimize limpio.glb public/avion/avion.glb --compress meshopt --texture-compress false --simplify false --palette false
```
