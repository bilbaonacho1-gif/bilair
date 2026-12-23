#!/usr/bin/env bash
# Vuelve a generar la presentación completa (unas dos horas en 4 núcleos). Correr dentro de film/.
set -e
uv venv -p 3.13 venv && uv pip install -p venv/bin/python bpy==5.3.1 numpy scipy numba pillow opencv-python-headless fonttools brotli OpenEXR
npm i --no-save @gltf-transform/core @gltf-transform/extensions meshoptimizer sharp && node preparar-modelo.mjs
venv/bin/python fonts.py
mkdir -p ../public/film
for v in h v; do
  venv/bin/python scene.py $v pl_$v 0:155 24 1   # avión y letras (Blender)
  venv/bin/python full.py $v 0 1                 # nubes, cielo y composición
  venv/bin/python salida.py $v ../public/film    # video e imágenes para la web
done
