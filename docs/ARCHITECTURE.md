# Architecture

Hackalendario is one public repository and no server.

```
sources ──▶ pipeline/ (Python, once a day in GitHub Actions)
              collect → normalize → dedupe → enrich → validate
                                   │
                                   ▼
                     data/*.json (committed to the `data` branch)
                                   │
                                   ▼
                    web/ (Astro static build) ──▶ GitHub Pages
```

## Pieces

| Piece | Choice | Why |
| --- | --- | --- |
| Data pipeline | Python 3.12, Pydantic, managed with `uv` | One strict model validates every event and generates the published JSON Schema |
| Storage | JSON files on the `data` branch | Hundreds to a few thousand events need no database; git gives history for free; `main` stays protected |
| Orchestration | GitHub Actions | Free for public repositories |
| Site | Astro, TypeScript, plain CSS | Static HTML, almost no JavaScript, few dependencies to audit |
| Hosting | GitHub Pages | Static files only |

## The daily run

`Update data` (`.github/workflows/update-data.yml`) runs once a day and on demand, in three jobs:

1. **Collect** (read-only): starts from the published catalog, runs `hackalendario run`, validates.
   This job parses untrusted input, so it has no write access to anything.
2. **Publish** (`contents: write`): commits the JSON files to the `data` branch with
   `scripts/publish-data.sh`. Nothing else is ever written.
3. **Deploy**: rebuilds the site with that catalog and publishes it to GitHub Pages.

If every enabled source fails, the run fails, nothing is published and the site keeps the
previous catalog. An event that drops out of a feed stays listed until it is over.

## The recommendation

"Recommend me events" (`web/src/components/Profile.astro`) runs entirely in the visitor's
browser: there is no server to send a profile to. The visitor says who they are, which topics
and kinds of event they want, where, and whether it must be free, playable alone or suited to a
first time. Each event is then compared with that, using only facts the catalog states:

- A known fact that contradicts the profile rules the event out, and the row says why (it is
  for another audience, in person abroad, paid, team only, closed).
- A known fact that agrees adds its weight to the match, shown as a percentage with the reasons.
- An unknown fact never rules an event out and never counts as a match: it is listed as
  unconfirmed.

The profile is kept in the tab (`sessionStorage`) so it survives a reload or a change of
language, and in `localStorage` only when the visitor ticks "remember in this browser". It is
not in the address bar, so sharing a link never shares it. Programming languages are not asked
because the catalog does not hold that fact for enough events yet.

## Principles

1. **Unknown stays unknown.** Cost, eligibility and solo participation are three-state facts
   (`yes`/`no`/`unknown`, `free`/`paid`/`unknown`). The pipeline never guesses.
2. **Everything external is untrusted.** Text from sources is stored as plain text, links must be
   `https`, unknown fields are rejected. See `SECURITY.md`.
3. **One failing source never breaks the site.** Collectors run in isolation; a failed one keeps
   its last good data.
4. **Zero running cost.** Nothing in the design can generate a bill.
5. **Spanish first.** The interface defaults to Spanish, with English at `/en/`. Event titles are
   kept in their original language.

## Phases

| Phase | Deliverable |
| --- | --- |
| 0 | Repository structure, data model, CI, minimal site deployed |
| 1 | Collectors, enrichment, merge, daily update (first source live); then search with basic filters |
| 2 | Language and technology filters, collections, RSS and calendar feeds, saved events |
| 3 | Profile and explainable affinity score (done), natural-language search in the browser |
| 4 | Optional free language-model layer on top of the natural-language search |
| 5 | Launch: analytics without cookies, social images, announcement |
