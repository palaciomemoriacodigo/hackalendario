import { geoArea, geoCentroid, geoContains, geoGraticule10, geoOrthographic, geoPath } from 'd3-geo';
import type { Feature, MultiPolygon, Polygon } from 'geojson';
import { feature } from 'topojson-client';
import type { GeometryCollection, Topology } from 'topojson-specification';
import countries110m from 'world-atlas/countries-110m.json';
import land110m from 'world-atlas/land-110m.json';
import type { CatalogEvent } from './types';

export const GLOBE_SIZE = 800;

/** Where the globe looks when the page opens: the Iberian Peninsula. */
export const GLOBE_VIEW = { longitude: -14, latitude: 36 };

const landTopology = land110m as unknown as Topology<{ land: GeometryCollection }>;
const land = feature(landTopology, landTopology.objects.land);

/**
 * Builds the SVG paths of a still globe. It is what the page shows before the live globe
 * starts, and all it shows without JavaScript.
 * Runs at build time only: the page ships three path strings and no map library.
 */
export function buildGlobe() {
  const projection = geoOrthographic()
    .rotate([-GLOBE_VIEW.longitude, -GLOBE_VIEW.latitude, 0])
    .translate([GLOBE_SIZE / 2, GLOBE_SIZE / 2])
    .scale(GLOBE_SIZE / 2 - 2)
    .clipAngle(90)
    .precision(0.4);
  const path = geoPath(projection).digits(0);

  return {
    sphere: path({ type: 'Sphere' }) ?? '',
    graticule: path(geoGraticule10()) ?? '',
    land: path(land) ?? '',
  };
}

// ---- Data for the live globe ------------------------------------------------------------

/** Points spread evenly over the sphere; the ones on land become the dots of the globe. */
const SAMPLES = 16000;

function landDots(): number[] {
  const dots: number[] = [];
  const golden = Math.PI * (3 - Math.sqrt(5));
  for (let index = 0; index < SAMPLES; index += 1) {
    const y = 1 - (2 * (index + 0.5)) / SAMPLES;
    const latitude = (Math.asin(y) * 180) / Math.PI;
    const longitude = ((((index * golden * 180) / Math.PI + 180) % 360) + 360) % 360 - 180;
    // Antarctica is left out: it holds no events and would weigh the globe down.
    if (latitude > -60 && geoContains(land, [longitude, latitude])) {
      dots.push(Math.round(longitude * 10), Math.round(latitude * 10));
    }
  }
  return dots;
}

/** Names the map data spells differently from the standard English country name. */
const MAP_NAMES: Record<string, string> = {
  US: 'United States of America',
  TR: 'Turkey',
  BA: 'Bosnia and Herz.',
  DO: 'Dominican Rep.',
  CD: 'Dem. Rep. Congo',
  CG: 'Congo',
  CI: "Côte d'Ivoire",
};

/** Places too small to appear in a 1:110m map. */
const SMALL_PLACES: Record<string, [number, number]> = {
  SG: [103.8, 1.35],
  HK: [114.2, 22.3],
  LU: [6.1, 49.8],
  MT: [14.4, 35.9],
};

type CountryShape = Feature<Polygon | MultiPolygon, { name: string }>;

const countryTopology = countries110m as unknown as Topology<{ countries: GeometryCollection<{ name: string }> }>;
const countryShapes = (
  feature(countryTopology, countryTopology.objects.countries) as unknown as { features: CountryShape[] }
).features;
const englishNames = new Intl.DisplayNames(['en'], { type: 'region' });

/** Centre of the largest piece of a country, so overseas territories do not drag it out to sea. */
function countryPoint(code: string): [number, number] | null {
  if (SMALL_PLACES[code]) return SMALL_PLACES[code];
  const name = MAP_NAMES[code] ?? englishNames.of(code);
  const shape = countryShapes.find((candidate) => candidate.properties.name === name);
  if (!shape) return null;
  const pieces: Polygon[] =
    shape.geometry.type === 'Polygon'
      ? [shape.geometry]
      : shape.geometry.coordinates.map((coordinates) => ({ type: 'Polygon', coordinates }));
  const largest = pieces.reduce((best, piece) => (geoArea(piece) > geoArea(best) ? piece : best));
  const [longitude, latitude] = geoCentroid(largest);
  return [longitude, latitude];
}

export interface GlobeData {
  /** Longitude and latitude of each land dot, in tenths of a degree, flattened. */
  dots: number[];
  /** One beacon per country that hosts events. */
  beacons: { country: string; longitude: number; latitude: number; events: number }[];
}

export function buildGlobeData(events: CatalogEvent[]): GlobeData {
  const perCountry = new Map<string, number>();
  for (const event of events) {
    const country = event.location.country;
    if (country) perCountry.set(country, (perCountry.get(country) ?? 0) + 1);
  }
  const beacons = [...perCountry]
    .map(([country, count]) => {
      const point = countryPoint(country);
      return (
        point && {
          country,
          longitude: Math.round(point[0] * 10) / 10,
          latitude: Math.round(point[1] * 10) / 10,
          events: count,
        }
      );
    })
    .filter((beacon): beacon is GlobeData['beacons'][number] => Boolean(beacon))
    .sort((a, b) => b.events - a.events);

  return { dots: landDots(), beacons };
}
