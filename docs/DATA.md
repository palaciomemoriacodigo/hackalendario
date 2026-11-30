# Data model

The source of truth is `pipeline/src/hackalendario/models.py`. The JSON Schema in
`schema/hackathon.schema.json` is generated from it (`uv run hackalendario schema`) and CI fails
if the two drift apart.

## Where the data lives

`main` is protected and only changes through reviewed pull requests, so the daily catalog is
committed to its own branch, **`data`**, by the `Update data` workflow. On `main`, `data/` holds
only an empty placeholder used by tests and local development. The site is always built with
the files from the `data` branch.

## Files

| File | Content |
| --- | --- |
| `data/hackathons.json` | Open and upcoming events: what the site loads |
| `data/archive/<year>.json` | Events that finished during that year |
| `data/meta.json` | Time of the last run, counts and the result of each source. `withdrawn` counts the events left out because their source was switched off |
| `config/themes.yaml`, `config/tech.yaml` | Controlled vocabularies, editable without touching code |
| `config/sources.yaml` | Which sources are switched on |

## Event fields

| Field | Meaning |
| --- | --- |
| `id` | Stable identifier, `<source>:<id at the source>` |
| `title`, `organizer`, `summary` | Plain text; summary is 200 characters at most |
| `url` | Page of the event (always `https`): the official one when the source gives it, otherwise the event's page at the source |
| `sources[]` | Platforms where the event is listed |
| `type` | `hackathon`, `data_competition`, `science_challenge`, `bounty`, `ideathon` |
| `format` | `online`, `in_person`, `hybrid`, `unknown` |
| `location` | City, country (ISO 3166-1 alpha-2), continent, coordinates |
| `dates` | Registration opening and deadline, start, submission deadline, end; stored in UTC. A source that gives only days is stored as 00:00:00 UTC for the start and 23:59:59 UTC for the end |
| `prize` | Amount in USD, original amount and currency, cash yes/no/unknown |
| `cost.entry_fee` | `free`, `paid` (with amount and currency) or `unknown` |
| `cost.paid_requirements` | Paid tools, APIs, cloud, hardware or travel needed besides the fee, with a status `none`/`some`/`unknown` |
| `eligibility.audiences` | `anyone`, `students` (level not stated by the source), `university_students`, `high_school_students`, `professionals`, `researchers`, `startups`, `invite_only`. Empty means not confirmed |
| `eligibility` (rest) | Allowed and excluded countries, minimum age, and a note with the source's own wording |
| `team` | Whether one person can take part alone (`yes`/`no`/`unknown`), team size limits |
| `beginner_friendly` | `yes`/`no`/`unknown` |
| `registration` | `open`, `waitlist`, `closed` or `unknown`. Set by hand, only when the event's own page says in words whether it still admits entrants. A deadline that has passed is not recorded here: the site works it out from `dates` |
| `verified` | Present when a maintainer checked the event's own website: the day (`checked`) and the page (`url`). See below |
| `themes[]`, `tech[]` | Slugs from the vocabularies in `config/` |
| `languages[]` | Languages the event runs in (ISO 639-1) |
| `first_seen`, `last_seen`, `content_hash` | Traceability |

The status of an event (open, upcoming, closing soon, finished) is not stored: it is derived
from the dates, so it never goes stale between two updates.

## Guarantees enforced by the model

- No markup or control characters in any text field.
- Only `https` links.
- Unknown fields are rejected.
- A fee amount is only allowed when the fee status is `paid`, and needs a currency.
- Paid requirements are listed if and only if their status is `some`.
- `anyone` cannot be combined with a restricted audience.
- Event ids are unique within a catalog.

## One event, several sources

When two sources list the same event (same name ignoring case and punctuation, same start day),
it is published once. The listing kept is the one from the source that comes first in the
collector registry, and its `sources` field remembers every source that listed it.
`schema/labels.json` (generated) holds the Spanish and English names of themes and technologies
for the website.

## Facts checked by hand

No source publishes what most events cost or who may enter them. `config/verified.yaml` holds
what a maintainer read on the event's own website: entry fee, other costs, audience, minimum
age, team rules and whether beginners are welcome, with the page and the day it was read.

- Each entry is matched to an event by `id` and applied on every run, after the sources.
- A checked fact replaces the source's value for the same field; fields the entry does not
  mention keep the source's value.
- The event then carries `verified`, and the site shows "Checked on its website" with the date.
- Only what the page states for that edition is written down. A fact the page does not state
  is left out and stays unknown.
- Nothing is collected by a program: a person opens the page. Text is never copied, only facts.
- `data/meta.json` lists in `verified_unused` the entries whose event is over; they can be
  deleted from the file.

## Events added by hand

`config/events.yaml` holds events a maintainer added from the event's own website, mainly
events in Spain that no source lists. An entry has the fields of an event plus:

- `id`: `curated:<slug>`.
- `checked`: the day the website was read. The event carries it as `verified`, like a
  hand-checked fact.
- `replaces`: ids of listings from a source that the organizer's website contradicts (a wrong
  date, an old edition). They are dropped from the catalog.

These events appear with `curated` in `sources`, win over a source that lists the same
event, and leave the catalog when they are over; `data/meta.json` lists in
`curated_finished` the entries that can be deleted.
