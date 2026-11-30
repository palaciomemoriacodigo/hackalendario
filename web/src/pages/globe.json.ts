import type { APIRoute } from 'astro';
import { loadCatalog } from '../lib/catalog';
import { buildGlobeData } from '../lib/globe';

// Built once with the site: the land dots and one beacon per country with events.
// The live globe on the home page reads it; both languages share the same file.
export const GET: APIRoute = () =>
  new Response(JSON.stringify(buildGlobeData(loadCatalog().events)), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
