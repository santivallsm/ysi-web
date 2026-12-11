# ¿Y si...?

Pronostica las jornadas que faltan de Primera, Segunda y Primera/Segunda Federación y mira dónde acaba tu equipo.
Web estática (PWA): funciona en el móvil, se puede instalar y va sin conexión.

- `src/app.html`: la app completa (datos y modelo incluidos).
- `tools/build_web.py`: genera `site/` (fuentes propias, iconos, manifest, service worker, imagen para compartir).
- `.github/workflows/pages.yml`: en cada cambio en `main`, genera la web y la publica en GitHub Pages.

App no oficial, sin relación con LaLiga, la RFEF ni los clubes. Datos: football-data.co.uk, openfootball y futboltotal.futbol.

## Abrir o cerrar la web
Actions > **Publica la web** > **Run workflow** > elige `oberta` o `tancada` > Run workflow.
Con `tancada` la dirección sigue funcionando pero solo muestra la pantalla "Tornem aviat". El estado se guarda en el fichero `ESTAT`.
