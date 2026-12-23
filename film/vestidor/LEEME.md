# Vestidor (en prueba)

Perchero y maniquí sobre las nubes. Todavía no está en la página.

- `cloth.py <tee|pants|hoodie|teeH|hoodieH>`: moldes y simulación de tela (`H` = colgada de la percha). Guarda `*.npz`. El pantalón va primero: la remera y el buzo se simulan encima.
- `key.py <escala> <muestras> <salida.png> <tee|hoodie>`: render de la imagen. Después, `kcomp.py <salida.png>` agrega las nubes y el color.
- Usa el mismo entorno que `../render.sh`, más `shapely`.

El cuerpo (`base.obj`, `default.mhskel`, `weights.mhw`) es de MakeHuman, dominio público (CC0).
