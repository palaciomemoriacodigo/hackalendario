import labels from '../../../schema/labels.json';
import { type Locale, ui } from '../i18n/ui';
import type { CatalogEvent } from './types';

export interface FacetOption {
  value: string;
  label: string;
  count: number;
}

export type FacetName = 'format' | 'country' | 'theme' | 'type' | 'fee' | 'who';

type Labels = Record<string, { es: string; en: string }>;
const THEMES = labels.themes as Labels;

/** Lower case, without accents: "Ciberseguridad en Málaga" matches "malaga". */
export function normalize(text: string): string {
  return text
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase();
}

export function themeLabel(slug: string, locale: Locale): string {
  return THEMES[slug]?.[locale] ?? slug;
}

export function countryLabel(code: string, locale: Locale): string {
  return new Intl.DisplayNames([locale], { type: 'region' }).of(code) ?? code;
}

/** Audience values of an event; an empty list is the explicit "unknown". */
export function audiencesOf(event: CatalogEvent): string[] {
  return event.eligibility.audiences.length ? event.eligibility.audiences : ['unknown'];
}

function tally(values: string[][], label: (value: string) => string): FacetOption[] {
  const counts = new Map<string, number>();
  for (const value of values.flat()) counts.set(value, (counts.get(value) ?? 0) + 1);
  return [...counts]
    .map(([value, count]) => ({ value, label: label(value), count }))
    .sort((a, b) => a.label.localeCompare(b.label));
}

/**
 * The filters worth showing. A filter only appears when the catalog has at least two
 * different values for it: a control that cannot change the result is not shown.
 */
export function buildFacets(
  events: CatalogEvent[],
  locale: Locale,
): Partial<Record<FacetName, FacetOption[]>> {
  const t = ui[locale];
  const all: Record<FacetName, FacetOption[]> = {
    format: tally(
      events.map((e) => [e.format]),
      (v) => t.format[v as keyof typeof t.format],
    ),
    country: tally(
      events.map((e) => (e.location.country ? [e.location.country] : [])),
      (v) => countryLabel(v, locale),
    ),
    theme: tally(
      events.map((e) => e.themes),
      (v) => themeLabel(v, locale),
    ),
    type: tally(
      events.map((e) => [e.type]),
      (v) => t.type[v as keyof typeof t.type],
    ),
    fee: tally(
      events.map((e) => [e.cost.entry_fee.status]),
      (v) => t.fee[v as keyof typeof t.fee],
    ),
    who: tally(events.map(audiencesOf), (v) =>
      v === 'unknown' ? t.unconfirmed : t.audience[v as keyof typeof t.audience],
    ),
  };
  return Object.fromEntries(
    Object.entries(all).filter(([, options]) => options.length >= 2),
  ) as Partial<Record<FacetName, FacetOption[]>>;
}
