# worker/

Reserved for phase 4: an optional, free language-model layer on top of the natural-language
search that already runs in the browser. Nothing is deployed from here yet.

Constraints it must meet before it is built:

- it can never generate a bill (free plan with no payment method attached);
- visitors need no key, no account and no download;
- when its free quota runs out the site keeps working with the in-browser search.
