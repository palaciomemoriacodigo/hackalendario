# Hackalendario

[![Hackalendario: el calendario de hackathons y retos científicos](docs/hackalendario.png)](https://palaciomemoriacodigo.github.io/hackalendario/)

**Entra en la web: https://palaciomemoriacodigo.github.io/hackalendario/**

Buscador abierto de **hackathons, competiciones de datos y retos científicos** de todo el mundo.
Cada evento indica cuánto cuesta, quién puede participar y hasta cuándo hay plazo.

[English](README.en.md)

> Estado: fase 1. El catálogo se actualiza cada día a partir de dos fuentes y de eventos añadidos a mano y la web tiene
> buscador y filtros con dirección compartible.

## Qué ofrece

- **Un solo catálogo** que reúne eventos de varias plataformas, sin duplicados.
- **Coste a la vista:** inscripción gratis, de pago o sin confirmar, y aparte si hacen falta herramientas, APIs, nube o viajes de pago.
- **Quién puede participar:** cualquiera, universitarios, profesionales, investigadores… y si se puede ir solo o hace falta equipo.
- **Lo que no se sabe, se dice:** un dato que la fuente no publica se marca como «sin confirmar». Nunca se supone.
- **Recomendación a tu medida:** marcas quién eres y qué buscas y la lista se ordena por lo que mejor te encaja, explicando por qué. Se calcula en tu navegador y tu perfil no se envía a ningún sitio.
- **Actualización diaria** y enlace siempre a la fuente de cada dato.
- **Solo fuentes con base legal clara:** una plataforma cuyos términos no lo permiten no se recoge.
- **Sin cuentas ni cookies de seguimiento.**

## Cómo funciona

Todo vive en este repositorio y no hay servidor:

1. Un proceso en Python (`pipeline/`) recoge los eventos de cada fuente una vez al día, los normaliza a un único esquema y los valida.
2. El resultado se guarda como JSON en la rama `data` (la rama `main` solo cambia por *pull request*).
3. La web (`web/`, hecha con Astro) se genera como ficheros estáticos y se publica en GitHub Pages.

Más detalle en [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/DATA.md`](docs/DATA.md) y [`docs/SOURCES.md`](docs/SOURCES.md).

## Estructura

| Carpeta | Contenido |
| --- | --- |
| `pipeline/` | Paquete Python: modelo de datos, validación y (fase 1) recolectores |
| `config/` | Fuentes activas y vocabularios de temas y tecnologías |
| `data/` | Marcador vacío en `main`; el catálogo publicado vive en la rama `data` |
| `scripts/` | Publicación del catálogo en la rama `data` |
| `schema/` | JSON Schema del catálogo, generado desde el modelo |
| `web/` | Sitio estático (Astro), en español e inglés |
| `worker/` | Reservado para la búsqueda en lenguaje natural (fase 4) |
| `docs/` | Arquitectura, datos, fuentes y decisiones de diseño |

## Desarrollo

```bash
# Pipeline
cd pipeline
uv sync
uv run pytest
uv run hackalendario validate

# Web
cd web
npm ci
npm run dev      # http://localhost:4321/hackalendario/
npm run build
```

## Participar

Se agradecen avisos de fallos y de datos incorrectos mediante los formularios de *issues*.
El catálogo se alimenta solo de fuentes automáticas: no se aceptan propuestas de eventos de terceros.
Lee [`CONTRIBUTING.md`](CONTRIBUTING.md) y [`SECURITY.md`](SECURITY.md).

## Licencia

Código bajo licencia [MIT](LICENSE). Datos compilados bajo [CC BY 4.0](LICENSE-DATA.md), con atribución a la fuente de cada evento. Avisos de terceros en [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

Un proyecto personal de Alberto Ortiz Becerril, de código abierto y sin ánimo de lucro. [Aviso legal y privacidad](https://palaciomemoriacodigo.github.io/hackalendario/aviso-legal/).
