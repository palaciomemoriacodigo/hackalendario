# Cómo participar

## Qué se acepta

- **Avisos de datos incorrectos** en eventos que ya aparecen (formulario «Dato incorrecto»).
- **Avisos de fallos** de la web (formulario «Fallo de la web»).
- **Pull requests de código** que arreglen un fallo o mejoren un recolector, la web o la documentación.

## Qué no se acepta

- **Propuestas de eventos nuevos de terceros.** El catálogo se alimenta solo de fuentes
  automáticas revisadas, para que nadie pueda colar un evento fraudulento.
- Cambios directos en `data/`: esos ficheros los escribe el proceso automático.

## Reglas para el código

- Todo cambio entra por *pull request* y necesita la CI en verde y la aprobación del mantenedor.
- La rama `main` está protegida: no admite *push* directo ni *force-push*.
- Mensajes de commit en formato [Conventional Commits](https://www.conventionalcommits.org/).
- Código y comentarios en inglés. Textos de la interfaz en español e inglés (`web/src/i18n/ui.ts`).
- Antes de abrir el PR:

  ```bash
  cd pipeline && uv run ruff check . && uv run ruff format --check . && uv run pytest
  cd ../web && npm run check && npm run build
  ```

## Reglas para los recolectores

Un recolector nuevo solo se activa después de revisar los términos de uso y el `robots.txt`
de la fuente y anotarlo en `docs/SOURCES.md`. Todos cumplen:

- una pasada al día, con pausas entre peticiones;
- un `User-Agent` que identifica el proyecto y enlaza a este repositorio;
- solo se guardan hechos (título, fechas, premio, etiquetas, lugar) y el enlace oficial;
- nada de HTML: los textos se guardan como texto plano y los enlaces deben ser `https`.

## Seguridad

No abras un *issue* público para un problema de seguridad. Lee [`SECURITY.md`](SECURITY.md).
