# App de InsuMasa (insumasa.com.ar)

- `index.html`: la app principal (catálogo y pedidos). Se publica en Netlify al hacer push a `main`; cada publicación gasta 15 créditos, así que Gonzalo decide cuándo publicar.
- `escuelas/index.html`: la app para comedores de escuelas y geriátricos (insumasa.com.ar/escuelas). **No se edita a mano**: se genera con
  `python3 herramientas/escuelas/build.py`, que copia `index.html`, deja solo los rubros y tamaños chicos para comedores, y suma
  Muy Barato (`herramientas/escuelas/muybarato.json`) y las bebidas de Leoni (`herramientas/escuelas/bebidas.json`, precio = costo, se vende con `MARGEN_BEBIDAS`).
  **Cada vez que cambie `index.html` (precios, ocultos, nombres), correr el build antes de publicar**, para que escuelas quede al día.
