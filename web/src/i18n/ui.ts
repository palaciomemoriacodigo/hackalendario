import type { FacetName } from '../lib/facets';
import type { Audience, EventFormat, EventType, FeeStatus, TriState } from '../lib/types';

export const LOCALES = ['es', 'en'] as const;
export type Locale = (typeof LOCALES)[number];
export const DEFAULT_LOCALE: Locale = 'es';

interface Dictionary {
  meta: { title: string; description: string };
  nav: { skip: string; catalog: string; filters: string; code: string; otherLanguage: string };
  hero: {
    title: string;
    lead: string;
    cta: (n: number) => string;
    recommend: string;
    quickLabel: string;
    quick: { free: string; online: string; students: string; data: string };
    updated: (date: string) => string;
  };
  globe: { hint: string; tipOne: string; tipMany: string };
  status: { emptyTitle: string; emptyBody: string; updated: string };
  catalog: {
    title: string;
    count: (n: number) => string;
    columns: { event: string; dates: string; where: string; cost: string; who: string };
    openAt: (source: string) => string;
    via: (source: string) => string;
    checked: (date: string) => string;
    onlyFrom: (countries: string) => string;
    minAge: (age: number) => string;
    deadline: string;
    registerBy: string;
    /** Added by the page next to a deadline, from today's date. */
    timeLeft: { days: string; day: string; today: string; closed: string };
    live: string;
    /** Shown only when the event's own page says so. */
    registration: { waitlist: string; closed: string };
    startTo: (date: string) => string;
    prize: string;
    noDate: string;
    countSome: string;
    countSomeOne: string;
  };
  search: {
    label: string;
    query: string;
    placeholder: string;
    facets: Record<FacetName, string>;
    any: string;
    from: string;
    to: string;
    reset: string;
    sort: { label: string; start: string; deadline: string; prize: string; match: string };
    noneTitle: string;
    noneBody: string;
  };
  filters: { title: string; lead: string; rows: { name: string; values: string }[] };
  promise: { title: string; items: { name: string; body: string }[] };
  footer: { by: string; licences: string; repo: string; sources: string; notice: string };
  type: Record<EventType, string>;
  format: Record<EventFormat, string>;
  fee: Record<FeeStatus, string>;
  extras: { some: string; none: string; unknown: string };
  audience: Record<Audience, string>;
  /** Shown where a source does not publish a fact. */
  unconfirmed: string;
  solo: Record<TriState, string>;
  /** What the visitor looks for. It is compared with the catalog in the browser and sent nowhere. */
  profile: {
    title: string;
    lead: string;
    active: string;
    role: { legend: string; any: string; university: string; high_school: string; professional: string; researcher: string };
    themes: string;
    types: string;
    format: { legend: string; any: string; online: string; near: string };
    country: string;
    countryAny: string;
    countryOther: string;
    more: { legend: string; free: string; solo: string; beginner: string };
    remember: string;
    clear: string;
    note: string;
    /** Used by the page to explain each match; {n} and {x} are filled in there. */
    result: {
      empty: string;
      fits: string;
      fitsOne: string;
      showRest: string;
      hideRest: string;
      score: string;
      yes: string;
      unknown: string;
      no: string;
      yesAudience: string;
      noAudience: string;
      unknownAudience: string;
      noCountry: string;
      unknownTheme: string;
      yesOnline: string;
      yesNear: string;
      noInPerson: string;
      noAbroad: string;
      unknownFormat: string;
      unknownNear: string;
      unknownPlace: string;
      yesFree: string;
      noPaid: string;
      unknownFee: string;
      yesSolo: string;
      noTeam: string;
      unknownSolo: string;
      yesBeginner: string;
      unknownBeginner: string;
      noClosed: string;
    };
  };
}

export const ui: Record<Locale, Dictionary> = {
  es: {
    meta: {
      title: 'Hackalendario: buscador de hackathons, competiciones de datos y retos científicos',
      description:
        'Encuentra hackathons, competiciones de datos y retos científicos de todo el mundo. Filtra por coste, por quién puede participar, país, idioma y tema. Se actualiza cada día.',
    },
    nav: {
      skip: 'Saltar al contenido',
      catalog: 'Catálogo',
      filters: 'Datos de cada evento',
      code: 'Código en GitHub',
      otherLanguage: 'English',
    },
    hero: {
      title: 'El calendario de hackathons, competiciones de datos y retos científicos',
      lead: 'Un solo buscador para saber dónde competir. Cada evento indica cuánto cuesta, quién puede participar y hasta cuándo hay plazo.',
      cta: (n) => (n === 1 ? 'Ver el evento' : `Ver los ${n} eventos`),
      recommend: 'Recomiéndame eventos',
      quickLabel: 'O empieza por',
      quick: {
        free: 'Inscripción gratis',
        online: 'Online',
        students: 'Para estudiantes',
        data: 'Competiciones de datos',
      },
      updated: (date) => `Actualizado el ${date}`,
    },
    globe: {
      hint: 'Arrastra el globo para girarlo. Cada faro es un país con eventos: púlsalo para filtrar.',
      tipOne: '{c}: 1 evento',
      tipMany: '{c}: {n} eventos',
    },
    status: {
      emptyTitle: 'El catálogo se está preparando',
      emptyBody:
        'Ahora mismo no hay eventos publicados. El catálogo se actualiza cada día a partir de las fuentes activas.',
      updated: 'Datos actualizados el',
    },
    catalog: {
      title: 'Catálogo',
      count: (n) => (n === 1 ? '1 evento' : `${n} eventos`),
      columns: {
        event: 'Evento',
        dates: 'Fechas',
        where: 'Dónde',
        cost: 'Coste',
        who: 'Quién puede participar',
      },
      openAt: (source) => `Ver el evento en ${source}`,
      via: (source) => `vía ${source}`,
      checked: (date) => `Comprobado en su web el ${date}`,
      onlyFrom: (countries) => `Solo para residentes en ${countries}`,
      minAge: (age) => `Edad mínima: ${age} años`,
      deadline: 'Entrega hasta el',
      registerBy: 'Inscripción hasta el',
      timeLeft: {
        days: 'quedan {n} días',
        day: 'queda 1 día',
        today: 'último día',
        closed: 'plazo cerrado',
      },
      live: 'En curso',
      registration: {
        waitlist: 'Inscripción cerrada, con lista de espera',
        closed: 'Inscripción cerrada',
      },
      startTo: (date) => `hasta el ${date}`,
      prize: 'Premio',
      noDate: 'Sin fecha confirmada',
      countSome: '{n} de {m} eventos',
      countSomeOne: '1 de {m} eventos',
    },
    search: {
      label: 'Buscar y filtrar eventos',
      query: 'Buscar',
      placeholder: 'Nombre, organizador, ciudad o tema',
      facets: {
        format: 'Formato',
        country: 'País',
        theme: 'Tema',
        type: 'Tipo',
        fee: 'Coste',
        who: 'Quién puede participar',
      },
      any: 'Todos',
      from: 'Desde',
      to: 'Hasta',
      reset: 'Quitar filtros',
      sort: {
        label: 'Ordenar por',
        start: 'Inicio',
        deadline: 'Plazo',
        prize: 'Premio (USD)',
        match: 'Encaje',
      },
      noneTitle: 'Ningún evento coincide',
      noneBody: 'Prueba con menos palabras o quita algún filtro.',
    },
    filters: {
      title: 'Qué se indica de cada evento',
      lead: 'Cada dato sale de la fuente indicada en el evento. Lo que la fuente no publica se marca como «sin confirmar», nunca se supone. En algunos eventos hemos leído además su web oficial: llevan la nota «Comprobado en su web» con la fecha. Un filtro solo aparece cuando hay eventos que distinguir con él.',
      rows: [
        { name: 'Tipo', values: 'Hackathon, competición de datos, reto científico, bounty, ideatón' },
        {
          name: 'Coste',
          values:
            'Inscripción gratis, de pago o sin confirmar. Aparte se indica si hacen falta herramientas, APIs, nube o viajes de pago',
        },
        {
          name: 'Quién puede participar',
          values:
            'Cualquiera, estudiantes, universitarios, estudiantes de instituto, profesionales, investigadores, startups o solo por invitación',
        },
        { name: 'Participación individual', values: 'Se puede ir solo, hace falta equipo o sin confirmar' },
        { name: 'Formato', values: 'Online, presencial o híbrido' },
        { name: 'Lugar', values: 'Continente, país y ciudad' },
        { name: 'Idioma', values: 'El idioma en que se desarrolla el evento' },
        { name: 'Tema', values: 'IA, datos, ciencia, salud, clima, finanzas, web3, ciberseguridad y más' },
        { name: 'Tecnologías', values: 'Python, SQL, JavaScript, Rust, modelos de lenguaje, nube…' },
        { name: 'Plazo y premio', values: 'Abiertos ahora, cierran pronto, importe del premio' },
      ],
    },
    promise: {
      title: 'Cómo se mantiene',
      items: [
        {
          name: 'Se actualiza cada día',
          body: 'Un proceso automático revisa las fuentes una vez al día y publica los cambios.',
        },
        {
          name: 'Siempre enlaza a la fuente',
          body: 'Cada evento lleva a la página de donde sale el dato. Aquí no te inscribes en nada.',
        },
        {
          name: 'Sin cuentas ni cookies',
          body: 'No hace falta registrarse y no se usan cookies de seguimiento.',
        },
      ],
    },
    footer: {
      by: 'Un proyecto personal de Alberto Ortiz Becerril, sin ánimo de lucro.',
      licences: 'Código con licencia MIT. Datos compilados con licencia CC BY 4.0.',
      repo: 'Repositorio en GitHub',
      sources: 'Datos de eventos recogidos de',
      notice: 'Aviso legal y privacidad',
    },
    type: {
      hackathon: 'Hackathon',
      data_competition: 'Competición de datos',
      science_challenge: 'Reto científico',
      bounty: 'Bounty',
      ideathon: 'Ideatón',
    },
    format: {
      online: 'Online',
      in_person: 'Presencial',
      hybrid: 'Híbrido',
      unknown: 'Formato sin confirmar',
    },
    fee: { free: 'Inscripción gratis', paid: 'Inscripción de pago', unknown: 'Coste sin confirmar' },
    extras: {
      some: 'Requiere además',
      none: 'Sin otros gastos',
      unknown: 'Otros gastos sin confirmar',
    },
    audience: {
      anyone: 'Cualquiera',
      students: 'Estudiantes',
      university_students: 'Universitarios',
      high_school_students: 'Estudiantes de instituto',
      professionals: 'Profesionales',
      researchers: 'Investigadores',
      startups: 'Startups',
      invite_only: 'Solo por invitación',
    },
    unconfirmed: 'Sin confirmar',
    solo: {
      yes: 'Se puede participar solo',
      no: 'Hace falta equipo',
      unknown: 'Participación individual sin confirmar',
    },
    profile: {
      title: 'Recomiéndame eventos',
      lead: 'Marca lo que buscas y la lista se ordena por lo que mejor te encaja.',
      active: 'Activo',
      role: {
        legend: 'Quién eres',
        any: 'No lo indico',
        university: 'Universitario',
        high_school: 'Estudiante de instituto',
        professional: 'Profesional',
        researcher: 'Investigador',
      },
      themes: 'Temas que te interesan',
      types: 'Tipo de evento',
      format: { legend: 'Dónde', any: 'Me da igual', online: 'Solo online', near: 'Online o en mi país' },
      country: 'Vives en',
      countryAny: 'Sin indicar',
      countryOther: 'Otro país',
      more: {
        legend: 'Además',
        free: 'Solo con inscripción gratis',
        solo: 'Voy sin equipo',
        beginner: 'Es mi primera vez',
      },
      remember: 'Recordar en este navegador',
      clear: 'Borrar perfil',
      note: 'Tu perfil se queda en tu navegador y no se envía a ningún sitio. La recomendación solo usa datos confirmados: lo que un evento no publica aparece como «sin confirmar» y nunca lo descarta. Aún no se pregunta por lenguajes o tecnologías porque el catálogo no recoge ese dato.',
      result: {
        empty: 'Todavía no has marcado nada.',
        fits: '{n} eventos encajan con tu perfil.',
        fitsOne: '1 evento encaja con tu perfil.',
        showRest: 'Mostrar también los {n} que no encajan',
        hideRest: 'Ocultar los {n} que no encajan',
        score: 'Encaje {n} %',
        yes: 'Coincide:',
        unknown: 'Sin confirmar:',
        no: 'No encaja:',
        yesAudience: 'admite tu perfil',
        noAudience: 'es para {x}',
        unknownAudience: 'quién puede participar',
        noCountry: 'solo admite participantes de {x}',
        unknownTheme: 'tema',
        yesOnline: 'se puede seguir online',
        yesNear: 'es en tu país',
        noInPerson: 'es presencial',
        noAbroad: 'es presencial en otro país',
        unknownFormat: 'formato',
        unknownNear: 'si es en tu país (indica dónde vives)',
        unknownPlace: 'dónde se celebra',
        yesFree: 'inscripción gratis',
        noPaid: 'la inscripción es de pago',
        unknownFee: 'coste',
        yesSolo: 'se puede ir solo',
        noTeam: 'hace falta equipo',
        unknownSolo: 'si se puede ir solo',
        yesBeginner: 'apto para principiantes',
        unknownBeginner: 'si es apto para principiantes',
        noClosed: 'inscripción cerrada',
      },
    },
  },
  en: {
    meta: {
      title: 'Hackalendario: find hackathons, data competitions and science challenges',
      description:
        'Find hackathons, data competitions and science challenges worldwide. Filter by cost, who can take part, country, language and topic. Updated daily.',
    },
    nav: {
      skip: 'Skip to content',
      catalog: 'Catalog',
      filters: 'What each event shows',
      code: 'Code on GitHub',
      otherLanguage: 'Español',
    },
    hero: {
      title: 'The calendar of hackathons, data competitions and science challenges',
      lead: 'One search to find where to compete. Every event says what it costs, who can take part and when the deadline is.',
      cta: (n) => (n === 1 ? 'See the event' : `See all ${n} events`),
      recommend: 'Recommend me events',
      quickLabel: 'Or start with',
      quick: {
        free: 'Free entry',
        online: 'Online',
        students: 'For students',
        data: 'Data competitions',
      },
      updated: (date) => `Updated on ${date}`,
    },
    globe: {
      hint: 'Drag the globe to turn it. Each beacon is a country with events: select one to filter.',
      tipOne: '{c}: 1 event',
      tipMany: '{c}: {n} events',
    },
    status: {
      emptyTitle: 'The catalog is being prepared',
      emptyBody:
        'There are no published events right now. The catalog is updated every day from the active sources.',
      updated: 'Data updated on',
    },
    catalog: {
      title: 'Catalog',
      count: (n) => (n === 1 ? '1 event' : `${n} events`),
      columns: {
        event: 'Event',
        dates: 'Dates',
        where: 'Where',
        cost: 'Cost',
        who: 'Who can take part',
      },
      openAt: (source) => `See the event on ${source}`,
      via: (source) => `via ${source}`,
      checked: (date) => `Checked on its website on ${date}`,
      onlyFrom: (countries) => `Only for residents of ${countries}`,
      minAge: (age) => `Minimum age: ${age}`,
      deadline: 'Submit by',
      registerBy: 'Register by',
      timeLeft: {
        days: '{n} days left',
        day: '1 day left',
        today: 'last day',
        closed: 'closed',
      },
      live: 'Happening now',
      registration: {
        waitlist: 'Registration closed, waiting list open',
        closed: 'Registration closed',
      },
      startTo: (date) => `to ${date}`,
      prize: 'Prize',
      noDate: 'No confirmed date',
      countSome: '{n} of {m} events',
      countSomeOne: '1 of {m} events',
    },
    search: {
      label: 'Search and filter events',
      query: 'Search',
      placeholder: 'Name, organizer, city or topic',
      facets: {
        format: 'Format',
        country: 'Country',
        theme: 'Topic',
        type: 'Type',
        fee: 'Cost',
        who: 'Who can take part',
      },
      any: 'All',
      from: 'From',
      to: 'To',
      reset: 'Clear filters',
      sort: {
        label: 'Sort by',
        start: 'Start',
        deadline: 'Deadline',
        prize: 'Prize (USD)',
        match: 'Best match',
      },
      noneTitle: 'No event matches',
      noneBody: 'Try fewer words or remove a filter.',
    },
    filters: {
      title: 'What each event shows',
      lead: 'Every fact comes from the source shown on the event. Whatever the source does not publish is marked “unconfirmed”, never assumed. For some events we have also read the official website: they carry the note “Checked on its website” with the date. A filter only appears when there are events to tell apart with it.',
      rows: [
        { name: 'Type', values: 'Hackathon, data competition, science challenge, bounty, ideathon' },
        {
          name: 'Cost',
          values:
            'Free entry, paid entry or unconfirmed. Paid tools, APIs, cloud or travel are listed separately',
        },
        {
          name: 'Who can take part',
          values:
            'Anyone, students, university students, high-school students, professionals, researchers, startups or invite only',
        },
        { name: 'Taking part alone', values: 'Solo entries allowed, team required or unconfirmed' },
        { name: 'Format', values: 'Online, in person or hybrid' },
        { name: 'Place', values: 'Continent, country and city' },
        { name: 'Language', values: 'The language the event runs in' },
        { name: 'Topic', values: 'AI, data, science, health, climate, finance, web3, cybersecurity and more' },
        { name: 'Technologies', values: 'Python, SQL, JavaScript, Rust, language models, cloud…' },
        { name: 'Deadline and prize', values: 'Open now, closing soon, prize amount' },
      ],
    },
    promise: {
      title: 'How it is kept up to date',
      items: [
        {
          name: 'Updated every day',
          body: 'An automated process checks the sources once a day and publishes what changed.',
        },
        {
          name: 'Always links to the source',
          body: 'Every event leads to the page the data comes from. You never sign up for anything here.',
        },
        {
          name: 'No accounts, no cookies',
          body: 'There is nothing to register for and no tracking cookies are used.',
        },
      ],
    },
    footer: {
      by: 'A personal, non-profit project by Alberto Ortiz Becerril.',
      licences: 'Code under the MIT licence. Compiled data under CC BY 4.0.',
      repo: 'Repository on GitHub',
      sources: 'Event data collected from',
      notice: 'Legal notice and privacy',
    },
    type: {
      hackathon: 'Hackathon',
      data_competition: 'Data competition',
      science_challenge: 'Science challenge',
      bounty: 'Bounty',
      ideathon: 'Ideathon',
    },
    format: {
      online: 'Online',
      in_person: 'In person',
      hybrid: 'Hybrid',
      unknown: 'Format unconfirmed',
    },
    fee: { free: 'Free entry', paid: 'Paid entry', unknown: 'Cost unconfirmed' },
    extras: {
      some: 'Also requires',
      none: 'No other costs',
      unknown: 'Other costs unconfirmed',
    },
    audience: {
      anyone: 'Anyone',
      students: 'Students',
      university_students: 'University students',
      high_school_students: 'High-school students',
      professionals: 'Professionals',
      researchers: 'Researchers',
      startups: 'Startups',
      invite_only: 'Invite only',
    },
    unconfirmed: 'Unconfirmed',
    solo: {
      yes: 'Solo entries allowed',
      no: 'Team required',
      unknown: 'Solo entry unconfirmed',
    },
    profile: {
      title: 'Recommend me events',
      lead: 'Tick what you are looking for and the list is ordered by what fits you best.',
      active: 'On',
      role: {
        legend: 'Who you are',
        any: 'Not saying',
        university: 'University student',
        high_school: 'High school student',
        professional: 'Professional',
        researcher: 'Researcher',
      },
      themes: 'Topics you care about',
      types: 'Kind of event',
      format: { legend: 'Where', any: 'Anywhere', online: 'Online only', near: 'Online or in my country' },
      country: 'You live in',
      countryAny: 'Not saying',
      countryOther: 'Another country',
      more: {
        legend: 'Also',
        free: 'Free entry only',
        solo: 'I have no team',
        beginner: 'It is my first time',
      },
      remember: 'Remember in this browser',
      clear: 'Clear profile',
      note: 'Your profile stays in your browser and is sent nowhere. The recommendation only uses confirmed facts: what an event does not publish is shown as “unconfirmed” and never rules it out. Languages and technologies are not asked yet because the catalog does not hold that fact.',
      result: {
        empty: 'You have not ticked anything yet.',
        fits: '{n} events fit your profile.',
        fitsOne: '1 event fits your profile.',
        showRest: 'Also show the {n} that do not fit',
        hideRest: 'Hide the {n} that do not fit',
        score: '{n}% match',
        yes: 'Matches:',
        unknown: 'Unconfirmed:',
        no: 'Does not fit:',
        yesAudience: 'open to you',
        noAudience: 'it is for {x}',
        unknownAudience: 'who can take part',
        noCountry: 'only open to entrants from {x}',
        unknownTheme: 'topic',
        yesOnline: 'can be followed online',
        yesNear: 'it is in your country',
        noInPerson: 'it is in person',
        noAbroad: 'it is in person in another country',
        unknownFormat: 'format',
        unknownNear: 'whether it is in your country (say where you live)',
        unknownPlace: 'where it is held',
        yesFree: 'free entry',
        noPaid: 'entry is paid',
        unknownFee: 'cost',
        yesSolo: 'solo entries allowed',
        noTeam: 'a team is required',
        unknownSolo: 'whether you can go solo',
        yesBeginner: 'beginner friendly',
        unknownBeginner: 'whether it suits beginners',
        noClosed: 'registration closed',
      },
    },
  },
};

/** Where the legal notice lives in each language, under the locale's own root. */
export const NOTICE_PATH: Record<Locale, string> = { es: 'aviso-legal/', en: 'legal-notice/' };

/** Builds a link inside the site, honouring the configured base path and the locale prefix. */
export function localePath(locale: Locale, path = ''): string {
  const base = import.meta.env.BASE_URL.replace(/\/$/, '');
  const prefix = locale === DEFAULT_LOCALE ? '' : `/${locale}`;
  return `${base}${prefix}/${path}`;
}
