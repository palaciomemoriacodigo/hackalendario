# Hackalendario

[![Hackalendario: the calendar of hackathons and science challenges](docs/hackalendario-en.png)](https://palaciomemoriacodigo.github.io/hackalendario/en/)

**Open the site: https://palaciomemoriacodigo.github.io/hackalendario/en/**

An open search for **hackathons, data competitions and science challenges** worldwide.
Every event says what it costs, who can take part and when the deadline is.

[Español](README.md)

> Status: phase 1. The catalog is updated daily from two sources plus events added by hand and the site has search
> and filters with a shareable address.

## What it offers

- **One catalog** that gathers events from several platforms, deduplicated.
- **Cost up front:** free entry, paid entry or unconfirmed, plus whether paid tools, APIs, cloud or travel are needed.
- **Who can take part:** anyone, university students, professionals, researchers… and whether solo entries are allowed.
- **Unknown means unknown:** a fact the source does not publish is marked "unconfirmed". It is never assumed.
- **Recommendations that fit you:** say who you are and what you are looking for and the list is ordered by what fits you best, with the reasons. It is worked out in your browser and your profile is sent nowhere.
- **Daily updates**, always linking to the source of each fact.
- **Only sources with a clear legal footing:** a platform whose terms do not allow it is not collected.
- **No accounts, no tracking cookies.**

## How it works

Everything lives in this repository and there is no server:

1. A Python process (`pipeline/`) collects events from each source once a day, normalizes them to a single schema and validates them.
2. The result is stored as JSON on the `data` branch (`main` only changes through pull requests).
3. The site (`web/`, built with Astro) is generated as static files and published on GitHub Pages.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/DATA.md`](docs/DATA.md) and [`docs/SOURCES.md`](docs/SOURCES.md).

## Development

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

## Contributing

Bug reports and data corrections are welcome through the issue forms.
The catalog is fed by automated sources only: event submissions from third parties are not accepted.
Read [`CONTRIBUTING.md`](CONTRIBUTING.md) and [`SECURITY.md`](SECURITY.md).

## Licence

Code under the [MIT](LICENSE) licence. Compiled data under [CC BY 4.0](LICENSE-DATA.md), with attribution to each event's source. Third-party notices in [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

A personal, open-source, non-profit project by Alberto Ortiz Becerril. [Legal notice and privacy](https://palaciomemoriacodigo.github.io/hackalendario/en/legal-notice/).
