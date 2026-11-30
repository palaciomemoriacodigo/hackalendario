// Mirrors pipeline/src/hackalendario/models.py (schema/hackathon.schema.json).
// Only the fields the site renders are typed here.

export type EventType =
  | 'hackathon'
  | 'data_competition'
  | 'science_challenge'
  | 'bounty'
  | 'ideathon';
export type EventFormat = 'online' | 'in_person' | 'hybrid' | 'unknown';
export type TriState = 'yes' | 'no' | 'unknown';
export type FeeStatus = 'free' | 'paid' | 'unknown';
export type RequirementStatus = 'none' | 'some' | 'unknown';
export type Audience =
  | 'anyone'
  | 'students'
  | 'university_students'
  | 'high_school_students'
  | 'professionals'
  | 'researchers'
  | 'startups'
  | 'invite_only';

export interface CatalogEvent {
  id: string;
  title: string;
  organizer?: string | null;
  summary?: string | null;
  url: string;
  sources: { name: string; url: string }[];
  type: EventType;
  format: EventFormat;
  location: { city?: string | null; country?: string | null };
  dates: {
    registration_deadline?: string | null;
    starts_at?: string | null;
    submission_deadline?: string | null;
    ends_at?: string | null;
  };
  cost: {
    entry_fee: { status: FeeStatus; amount?: number | null; currency?: string | null };
    paid_requirements_status: RequirementStatus;
    paid_requirements: { kind: string; name: string }[];
  };
  eligibility: { audiences: Audience[]; countries_allowed: string[]; min_age?: number | null };
  prize: { note?: string | null; amount_usd?: number | null };
  themes: string[];
  team: { solo_allowed: TriState };
  beginner_friendly?: TriState;
  /** Set by hand when the event's own page says whether it still admits entrants. */
  registration?: 'open' | 'waitlist' | 'closed' | 'unknown';
  /** Set when a maintainer checked cost and eligibility on the event's own website. */
  verified?: { checked: string; url: string } | null;
}

export interface Catalog {
  schema_version: number;
  generated_at: string;
  count: number;
  events: CatalogEvent[];
}
