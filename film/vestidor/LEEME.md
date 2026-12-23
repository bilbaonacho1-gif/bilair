# Vestidor

Perchero y maniquí sobre las nubes, renderizados por capas. Usa el mismo entorno que `../render.sh`, más `shapely`.

1. `cloth.py <pants|tee|hoodie|teeH|hoodieH>`: moldes y simulación de tela (`H` = colgada de la percha). Guarda `*.npz`. El pantalón va primero: la remera y el buzo se simulan encima.
2. `vest.py fondo capas 40`, `vest.py perchero capas 40`, `vest.py giro_tee capas 40`, `vest.py giro_hoodie capas 40`: renders. Cada giro son 48 ángulos.
3. `vcomp.py capas ../../public/vestidor fondo`, lo mismo con `perchero`, y `vcomp.py capas ../../public/vestidor/giro giro <tee|hoodie>`: imágenes para la web. `perchero.json`, que sale junto con las perchas, va a `src/perchero.json`.

Para sumar o cambiar un color: editar `colores.json` acá (color de la tela) y en `src/` (color de la pastilla), y repetir el paso 3 de los giros (no hace falta volver a renderizar el maniquí). Las prendas del perchero están en `perchero.json`; si cambian, se repite `vest.py perchero`.

El cuerpo (`base.obj`, `default.mhskel`, `weights.mhw`) es de MakeHuman, dominio público (CC0).
