# ADR 0001: Static site with data stored as JSON in the repository

Date: 2026-11-28 · Status: accepted

## Context

Hackalendario must cost nothing to run, must not expose anything a visitor could attack or modify,
and must update itself every day without manual work. The catalog holds hundreds to a few
thousand events.

## Decision

- No server and no database. The catalog is a JSON file committed to the repository.
- A scheduled GitHub Actions workflow rewrites the data once a day.
- The site is generated as static files with Astro and served by GitHub Pages.
- Styling is plain CSS with design tokens rather than a CSS framework, to keep the dependency
  list short.
- The interface defaults to Spanish, with English under `/en/`.

## Consequences

- Visitors can only read: there is no write path, no login and no stored personal data.
- Git history doubles as an audit log of every data change.
- Anything that needs a secret (for example a language-model key) cannot live in the site and
  needs a separate, minimal proxy. That is deferred to phase 4 and stays optional.
- If the project ever carries advertising or a paid plan, hosting has to move away from
  GitHub Pages, which is a configuration change.
