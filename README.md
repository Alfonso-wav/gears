# GEARS

**Cómo funciona un ordenador, pieza a pieza.** Una vista explosionada interactiva en 3D: gira la rueda (o desliza) para desmontar el PC paso a paso y haz clic en cualquier pieza para entrar en ella, hasta siete niveles de profundidad:

> Ordenador › Procesador › Chiplet › Núcleo › Puerta lógica › Transistor › Cristal de silicio

- **Nivel 1:** el ordenador completo.
- **Nivel 2:** 8 componentes (CPU, disipador, RAM, gráfica, SSD, fuente, placa base, ventilador).
- **Nivel 3:** 36 piezas internas (sustrato, chip DRAM, bobinas, condensadores, ranuras…).
- **Nivel 4:** 64 vistas al microscopio (transistor GAA, celdas DRAM y SRAM, cadena NAND 3D, bumps, dominios magnéticos…).
- **Circuitos y chips:** cada placa de circuito (placa base, gráfica, RAM, SSD, fuente) se abre capa a capa, con sus vías, condensadores y chapado; y dentro de los bloques del núcleo y de la GPU, una puerta lógica NAND → sus transistores → el cristal de silicio dopado.

Todos los modelos son originales, generados por código en Blender.

## Estructura

| Carpeta | Contenido |
|---|---|
| `blender/` | Scripts de Blender (bpy) que generan los modelos: `build_pc.py`, `build_components.py`, `build_subcomponents.py` (+ `sub_generators.py`, `sub_builders.py`, `deep_builders*.py`) y la librería común `gears_lib.py` |
| `web/` | La web: Vite + three.js. Historias y textos en `web/src/*.js`, modelos GLB (Draco) en `web/public/models/` |

## Desarrollo

```bash
cd web
npm install
npm run dev          # http://127.0.0.1:5173
```

Regenerar los modelos (Blender 5.x, ruta configurada en `web/package.json`):

```bash
npm run model           # el PC
npm run components      # nivel 2
npm run subcomponents   # niveles 3 en adelante
```

## Publicación

Cada push a `main` construye la web y la publica en GitHub Pages (`.github/workflows/pages.yml`).
