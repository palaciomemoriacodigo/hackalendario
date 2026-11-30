# Sources

A source is enabled in `config/sources.yaml` only after its terms of use and `robots.txt` have
been reviewed and the result is written below. The decision belongs to the maintainer, and
the rule is strict: **only sources with a clear footing are collected**. The configuration
enforces it: a source whose review status is not `clear` cannot be enabled.

Enabled today: **dev.events** (RSS feed, hackathon category) and **HackHQ** (MIT-licensed data
file, without the listings it took from Devpost, MLH or Luma).

Switching a source off withdraws it: at the next run its listings leave the catalog and the
archive, instead of staying until each event is over.

Third-party event submissions are not accepted: the catalog is fed by automated sources only.

## Rules every collector follows

- One pass per day, with pauses between requests.
- A `User-Agent` that names the project and links to this repository.
- `robots.txt` is respected. A source that forbids collection or asks for removal is switched off.
- Only facts are kept (title, dates, prize, tags, location) plus the link to the official page.
  No long texts, no copied images.
- A test with a recorded response, to notice the day a source changes its format.

## Review of 2026-11-28

This is a reading of public pages by a non-lawyer, not legal advice. "Not read" means the page
could not be retrieved, not that it has no restrictions. Terms change: each review carries its date.

### Clear footing

| Source | `robots.txt` | Terms | How to collect | Notes |
| --- | --- | --- | --- | --- |
| datos.gob.es (events) | `/es/eventos` allowed; query strings blocked except `?page=` | Legal notice permits reuse, including commercial, citing Ley 37/2007. Conditions: cite the source, keep the update date, do not distort, do not imply endorsement | Listing pages, plain URL and `?page=` only | Spain. Mixed content (talks, conferences): keep only contests, datathons and hackathons. Attribution line required |
| dev.events | `Allow: /` | No terms page found. The site publishes its own RSS feed for following new events, filterable by category | The RSS feed with `category=hackathon` only | Feed holds the 100 most recently added events. Has a Spain listing. Operator: DevEvents LLC |

| HackHQ | Not applicable: the file is read from the public GitHub repository | Repository published under the MIT licence, which permits use, copy and redistribution with the licence notice | The data file `.github/scripts/listings.json` | Community-curated. Its own `source` field shows where each listing came from: listings taken from Devpost, MLH or Luma, and any listing that links to them, are left out. Licence notice kept in `THIRD_PARTY_NOTICES.md` |

### No prohibition found, no explicit permission either

| Source | `robots.txt` | Terms | How to collect | Notes |
| --- | --- | --- | --- | --- |
| MLH | `/events` and `/seasons` allowed; account, admin and GraphQL paths blocked | Not read (page could not be retrieved) | Season events page | Mostly student, in-person events: label the audience |
| Devfolio | No restrictions | Terms of use read: no clause on automated access; only a ban on disrupting the platform | Public listing | India and web3 |
| lablab.ai | `Allow: /` for generic agents; declares search and reference use allowed, AI training not; named AI crawlers blocked | Not read | Public listing | AI hackathons, online, free |
| Taikai | Only `/auth` blocked | Not read | Public listing | Used in Portugal and Spain |
| Unstop | `/hackathons/` and `/api/public/*` allowed; rest of `/api/` blocked | Not read | Public listing or public API paths only | India |
| Hack Club Hackathons | No `robots.txt` | Site and backend are MIT-licensed software; the public JSON API is described as serving its own front-end, with no statement on reuse of the data | Public JSON API | High-school hackathons. Clean, structured data, but no explicit permission for the data itself |
| Codabench | No `robots.txt` | Not read | Public JSON API | About 1,600 public competitions, many of them tests or class exercises: needs curation |
| HackTrack EU (Euro-Hackathons) | Not applicable | README states MIT, but the repository has no licence file; its listings come from Luma | README table or its API | Europe. Not collected: the data originates in a platform whose terms restrict reuse |

### Do not collect without written permission

| Source | `robots.txt` | Terms | Decision |
| --- | --- | --- | --- |
| Devpost | No path restrictions | Terms of service (updated 2025-12-05) forbid bots, scripts or other automated methods to scrape, crawl or spider the site, and copying its content without written consent | Off. Ask Devpost for permission; until then, no collector |
| Luma | Not read | Terms require access only through its publicly supported interfaces and written permission to reproduce site content | Off |
| Kaggle | Not applicable | Terms of use (effective 2025-06-22), read on 2026-11-30: the services are for personal, non-commercial use and not for the benefit of third parties; scraping by manual or automated means and copying a significant portion of the content are ruled out; content may not be published without its owner's consent, even where a feature lets you download it | Off |
| Eventbrite | Search pages not blocked, but common script user-agents are | Not read (page could not be retrieved). Has separate API terms | Off until the terms are read |

### Not reviewed yet

DoraHacks, ETHGlobal (their `robots.txt` could not be retrieved), DrivenData, AIcrowd, Zindi,
NASA Space Apps, EU challenge portals.

## Decisions (2026-11-28)

1. **dev.events: enabled.** Only its RSS feed is read. On the review date it listed 11 hackathons.
   The feed does not state cost, eligibility or team size, so those show as unconfirmed.
2. **datos.gob.es: approved, collector deferred.** Its events section is editorial and sparse:
   on the review date the newest entry was five months old and none was upcoming. A collector
   is worth writing when it can also read the deadline from each contest's page.
2b. **HackHQ: enabled** (same day, later). Explicit licence, and only the listings that do not
   come from a restricted platform. On the review date that was 23 active hackathons, mostly
   university events in the United States and Canada. HackHQ's editors add a note to many
   titles ("Student Hackathon", "College Hackathon", "High School Hackathon"); that label is
   kept as the audience, with HackHQ's wording in `eligibility.note`. Nothing is deduced from
   the name of an event, and cost is never read from free text.
3. **MLH, Devfolio, lablab.ai, Taikai, Unstop, Hack Club, Codabench, HackTrack EU: off.** Nothing was found against collecting them,
   but there is no explicit permission either, so they do not meet the project's rule. The way to
   move one to `clear` is a written permission from the platform, or terms that expressly allow it.
4. **Kaggle: off.** Its terms rule out republishing its listings (table above), so it is
   treated like Devpost. A competition that also has an official page of its organizer outside
   Kaggle can be added by hand in `config/events.yaml`, from that page and linking to it.
5. **Devpost, Luma, Eventbrite: off.**

## Facts checked by hand (2026-11-29)

Cost and audience are missing from every enabled source except where noted above, so they
are checked by hand on each event's own website and kept in `config/verified.yaml` (format
in `docs/DATA.md`). This is not a source and involves no collector: a maintainer opens the
public page of the event, as any visitor would, and writes down the facts it states in their
own words, with the address of the page and the date. No text is copied and no site is read
by a program on a schedule.

## Events added by hand (2026-11-29)

The enabled sources list almost no events in Spain, the audience of this project, and no
legally clear Spanish source was found. `config/events.yaml` fills that gap by hand: a
maintainer who learns of an event (from the news, a search or word of mouth) opens the
event's own website and writes the entry. The method and its limits are those of the
hand-checked facts above: public pages read by a person, facts only, no text copied, no
program visiting sites on a schedule, and no submissions from third parties.

A directory of hackathons in Spain turned up during the search
(`spain-hackathons.77-90-0-90.sslip.io`). It is **not used**: it says its listings come from
Eventbrite, Devpost, Luma and Meetup, platforms this project keeps out.

## Recurring events to look at again (2026-11-30)

`config/watchlist.yaml` lists where the organizers of recurring events announce their next
edition: student hackathons in Spain, open-data contests of public administrations, blind
challenges in computational chemistry, dashboard contests. It is a reminder for maintainers
and nothing in it is published. `hackalendario watchlist` prints the pages due for another look,
every 30 days; an edition enters the catalog only through `config/events.yaml`, once its own
page gives dates.

The first entries were compiled in November 2026 from secondary sources. Their `usually`
hints are unverified, which is why they stay out of the catalog. Events whose only page is on
a platform this project keeps out (Devpost, Luma, lablab.ai) are not listed.
