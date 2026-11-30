import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import type { Catalog } from './types';

// The catalog is read at build time from the repository's data/ folder.
// HACKALENDARIO_CATALOG lets a local preview point at another file (for example a test fixture).
const CATALOG_PATH = resolve(
  process.cwd(),
  process.env.HACKALENDARIO_CATALOG ?? '../data/hackathons.json',
);

const DAY_MS = 24 * 60 * 60 * 1000;

/** Display name and home page of each source, for attribution. */
export const SOURCES: Record<string, { label: string; url: string }> = {
  'dev-events': { label: 'dev.events', url: 'https://dev.events/' },
  hackhq: { label: 'HackHQ', url: 'https://github.com/Hack-HQ/hackhq' },
};

const DEFAULTS = {
  sources: [],
  format: 'unknown',
  location: {},
  dates: {},
  cost: {
    entry_fee: { status: 'unknown' },
    paid_requirements_status: 'unknown',
    paid_requirements: [],
  },
  eligibility: { audiences: [], countries_allowed: [] },
  team: { solo_allowed: 'unknown' },
  prize: {},
  themes: [],
} as const;

export function loadCatalog(): Catalog {
  const raw = JSON.parse(readFileSync(CATALOG_PATH, 'utf-8'));
  const events = (raw.events ?? []).map((event: Record<string, unknown>) => {
    const cost = (event.cost ?? {}) as Record<string, unknown>;
    return {
      ...DEFAULTS,
      ...event,
      cost: { ...DEFAULTS.cost, ...cost },
      eligibility: { ...DEFAULTS.eligibility, ...((event.eligibility ?? {}) as object) },
      team: { ...DEFAULTS.team, ...((event.team ?? {}) as object) },
    };
  });
  const catalog = { ...raw, events } as Catalog;
  // The pipeline already archives finished events; this guards a site built from stale data.
  const cutoff = Date.now() - DAY_MS;
  catalog.events = catalog.events.filter((event) => {
    const last = event.dates.ends_at ?? event.dates.submission_deadline ?? event.dates.starts_at;
    return !last || new Date(last).getTime() >= cutoff;
  });
  return catalog;
}

/** Sources present in the catalog, in a stable order, for the attribution line. */
export function sourcesIn(catalog: Catalog): { label: string; url: string }[] {
  const names = new Set(catalog.events.flatMap((event) => event.sources.map((s) => s.name)));
  return [...names].sort().flatMap((name) => (SOURCES[name] ? [SOURCES[name]] : []));
}

/** Only https links are ever rendered, whatever the data file says. */
export function safeUrl(url: string): string | null {
  try {
    return new URL(url).protocol === 'https:' ? url : null;
  } catch {
    return null;
  }
}
