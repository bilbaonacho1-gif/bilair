# Bilair

Web de Bilair: https://bilair.vercel.app. La compra se hace en la tienda (www.bilair.com.ar); esta página solo la enlaza y la lee.

- `src/hero.ts`: el atardecer, la caída del logo y el carrusel curvo.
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

Un drop nuevo se agrega en `arte/catalogo.py` (`ORDEN` y `drop()`), en `src/drops.ts` y en el menú de `index.html`.

## El atardecer

Las nubes son un render propio (`arte/nubes.py`, con `numba` y `scipy`):

```
python arte/atardecer.py cielo  trabajo/cielo.png  1600 900  52 6 200  0    60000 .75
python arte/atardecer.py nubes  trabajo/nubes.png  2400 1350 52 6 200  0    60000 .5 .55
python arte/atardecer.py frente trabajo/frente.png 2400 1350 52 6 -100 3000 4000  .5 .62
python arte/capas.py trabajo
```
