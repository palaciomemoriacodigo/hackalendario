// @ts-check
import { defineConfig } from 'astro/config';

// The site is fully static: no server, no client-side secrets.
export default defineConfig({
  site: 'https://palaciomemoriacodigo.github.io',
  base: '/hackalendario',
  trailingSlash: 'always',
  i18n: {
    defaultLocale: 'es',
    locales: ['es', 'en'],
    routing: { prefixDefaultLocale: false },
  },
  security: {
    // Emits a Content-Security-Policy <meta> with hashes for Astro's own styles and scripts.
    // Nothing is loaded from other origins.
    csp: {
      directives: [
        "default-src 'self'",
        "img-src 'self' data:",
        "font-src 'self'",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
      ],
    },
  },
});
