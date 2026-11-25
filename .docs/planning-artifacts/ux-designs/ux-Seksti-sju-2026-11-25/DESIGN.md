---
title: "DESIGN: CV- og søknadsassistent"
status: final
created: 2026-11-25
updated: 2026-11-25
name: Seksti-sju
description: Myke kort. Runde, tydelige kort med fet vekt, score som ring, og åpenhet om KI som to merker: stiplet «KI» og heldekkende «Kode». Lys og mørk modus.
colors:
  canvas: '#EEF2FF'
  surface: '#FFFFFF'
  ink: '#1B1F3B'
  ink-muted: '#4B5075'
  line: '#D5DBF7'
  line-strong: '#7A80AD'
  accent: '#3A3FD6'
  on-accent: '#FFFFFF'
  hit: '#0B5D36'
  hit-bg: '#D9F5E5'
  partial: '#6B3F00'
  partial-bg: '#FFECCB'
  gap: '#A1172B'
  gap-bg: '#FFE0E4'
  canvas-dark: '#11132A'
  surface-dark: '#1B1E3F'
  ink-dark: '#EEF0FF'
  ink-muted-dark: '#B4B9E6'
  line-dark: '#323761'
  line-strong-dark: '#6A71AD'
  accent-dark: '#A9ADFF'
  on-accent-dark: '#1B1E3F'
  hit-dark: '#8CEBB4'
  hit-bg-dark: '#12382A'
  partial-dark: '#FFD488'
  partial-bg-dark: '#3E2C0C'
  gap-dark: '#FFA3B0'
  gap-bg-dark: '#431A25'
typography:
  wordmark:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 21px
    fontWeight: 900
    letterSpacing: -0.02em
  display:
    fontFamily: 'system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif'
    fontSize: 34px
    fontWeight: 900
    lineHeight: 1.1
    letterSpacing: -0.03em
  display-mobile:
    fontSize: 26px
    fontWeight: 900
    lineHeight: 1.1
    letterSpacing: -0.03em
  heading:
    fontSize: 26px
    fontWeight: 900
    lineHeight: 1.2
    letterSpacing: -0.02em
  group-title:
    fontSize: 20px
    fontWeight: 900
    lineHeight: 1.3
  item-title:
    fontSize: 17px
    fontWeight: 900
    lineHeight: 1.3
  body:
    fontSize: 16px
    fontWeight: 500
    lineHeight: 1.5
  lead:
    fontSize: 16px
    fontWeight: 600
    lineHeight: 1.5
  quote:
    fontSize: 14px
    fontWeight: 500
    lineHeight: 1.5
  note:
    fontSize: 13px
    fontWeight: 600
    lineHeight: 1.5
  status-label:
    fontSize: 12px
    fontWeight: 800
    lineHeight: 1.4
  pill-label:
    fontSize: 12px
    fontWeight: 900
    letterSpacing: 0.03em
  stat-number:
    fontSize: 40px
    fontWeight: 900
    lineHeight: 1
    letterSpacing: -0.03em
  stat-number-mobile:
    fontSize: 32px
    fontWeight: 900
    lineHeight: 1
    letterSpacing: -0.03em
  ring-number:
    fontSize: 54px
    fontWeight: 900
    lineHeight: 1
    letterSpacing: -0.04em
  button:
    fontSize: 16px
    fontWeight: 800
    lineHeight: 1.2
  mono:
    fontFamily: 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'
    fontSize: 13px
    fontWeight: 500
    lineHeight: 1.5
rounded:
  sm: 12px
  md: 16px
  lg: 18px
  xl: 20px
  card: 24px
  full: 9999px
spacing:
  '1': 4px
  '2': 6px
  '3': 10px
  '4': 12px
  '5': 16px
  '6': 20px
  '7': 28px
  '8': 32px
  page-max: 940px
  page-pad: 28px
  page-pad-mobile: 12px
  tap-min: 44px
  button-height: 48px
components:
  ring-score:
    size: 180px
    thickness: 23px
    trackColor: '{colors.line}'
    segmentHit: '{colors.hit}'
    segmentPartial: '{colors.partial}'
    numberColor: '{colors.ink}'
    numberTypography: '{typography.ring-number}'
    captionColor: '{colors.ink-muted}'
    captionTypography: '{typography.note}'
    backgroundColor: '{colors.surface}'
  stat-tile-hit:
    backgroundColor: '{colors.hit-bg}'
    textColor: '{colors.hit}'
    rounded: '{rounded.lg}'
    padding: '{spacing.4}'
    numberTypography: '{typography.stat-number}'
    labelTypography: '{typography.status-label}'
  stat-tile-partial:
    backgroundColor: '{colors.partial-bg}'
    textColor: '{colors.partial}'
    rounded: '{rounded.lg}'
    padding: '{spacing.4}'
  stat-tile-gap:
    backgroundColor: '{colors.gap-bg}'
    textColor: '{colors.gap}'
    rounded: '{rounded.lg}'
    padding: '{spacing.4}'
  classification-card:
    backgroundColor: '{colors.surface}'
    borderColor: '{colors.hit}'
    borderWidth: 2px
    rounded: '{rounded.card}'
    padding: '{spacing.6}'
    titleTypography: '{typography.group-title}'
    titleTextColor: '{colors.ink}'
    iconSize: 32px
    summaryMinHeight: '{spacing.tap-min}'
  keyword-item:
    backgroundColor: '{colors.canvas}'
    rounded: '{rounded.md}'
    padding: '{spacing.4}'
    titleTypography: '{typography.item-title}'
    titleTextColor: '{colors.ink}'
  status-badge-hit:
    backgroundColor: '{colors.hit-bg}'
    textColor: '{colors.hit}'
    rounded: '{rounded.full}'
    typography: '{typography.status-label}'
    padding: 2px 10px
  status-badge-partial:
    backgroundColor: '{colors.partial-bg}'
    textColor: '{colors.partial}'
    rounded: '{rounded.full}'
    typography: '{typography.status-label}'
    padding: 2px 10px
  status-badge-gap:
    backgroundColor: '{colors.gap-bg}'
    textColor: '{colors.gap}'
    rounded: '{rounded.full}'
    typography: '{typography.status-label}'
    padding: 2px 10px
  pill-ki:
    backgroundColor: transparent
    textColor: '{colors.accent}'
    borderColor: '{colors.accent}'
    borderWidth: 2px
    borderStyle: dashed
    rounded: '{rounded.full}'
    typography: '{typography.pill-label}'
    padding: 2px 10px
    prefix: '✦ '
  pill-kode:
    backgroundColor: '{colors.accent}'
    textColor: '{colors.on-accent}'
    borderColor: '{colors.accent}'
    borderWidth: 2px
    borderStyle: solid
    rounded: '{rounded.full}'
    typography: '{typography.pill-label}'
    padding: 2px 10px
  quote:
    textColor: '{colors.ink}'
    typography: '{typography.quote}'
    highlightFontWeight: 900
    highlightDecoration: underline
    highlightThickness: 2px
    highlightOffset: 2px
    highlightColor: '{colors.ink}'
  button-primary:
    backgroundColor: '{colors.accent}'
    textColor: '{colors.on-accent}'
    typography: '{typography.button}'
    rounded: '{rounded.full}'
    height: '{spacing.button-height}'
    padding: 0 22px
    focusRingColor: '{colors.accent}'
  button-secondary:
    backgroundColor: '{colors.surface}'
    textColor: '{colors.accent}'
    borderColor: '{colors.accent}'
    borderWidth: 2px
    typography: '{typography.button}'
    rounded: '{rounded.full}'
    height: '{spacing.button-height}'
    padding: 0 22px
  text-area:
    backgroundColor: '{colors.surface}'
    textColor: '{colors.ink}'
    placeholderColor: '{colors.ink-muted}'
    borderColor: '{colors.line-strong}'
    borderWidth: 2px
    focusBorderColor: '{colors.accent}'
    errorBorderColor: '{colors.gap}'
    typography: '{typography.body}'
    rounded: '{rounded.md}'
    padding: '{spacing.4}'
    minHeight: 160px
  file-drop:
    backgroundColor: '{colors.canvas}'
    textColor: '{colors.ink}'
    borderColor: '{colors.line-strong}'
    borderWidth: 2px
    borderStyle: dashed
    activeBorderColor: '{colors.accent}'
    rounded: '{rounded.md}'
    padding: '{spacing.6}'
    minHeight: 96px
  demo-banner:
    backgroundColor: '{colors.partial-bg}'
    textColor: '{colors.partial}'
    borderColor: '{colors.partial}'
    borderWidth: 2px
    typography: '{typography.note}'
    rounded: '{rounded.md}'
    padding: '10px 16px'
menu-panel:    backgroundColor: '{colors.surface}'    textColor: '{colors.ink}'    borderColor: '{colors.line-strong}'    borderWidth: 2px    rounded: '{rounded.lg}'    padding: '12px 16px'    itemMinHeight: '{spacing.tap-min}'  flagged-sentence:    backgroundColor: '{colors.partial-bg}'    textColor: '{colors.partial}'    borderColor: '{colors.partial}'    borderWidth: 2px    rounded: '{rounded.md}'    padding: '8px 12px'    icon: '⚠ foran teksten'
  top-bar:
    backgroundColor: '{colors.canvas}'
    textColor: '{colors.ink}'
    wordmarkTypography: '{typography.wordmark}'
    padding: 16px 28px
    paddingMobile: 12px 16px
    contextPillBackground: '{colors.surface}'
    contextPillBorder: '{colors.line-strong}'
    contextPillRounded: '{rounded.full}'
  bottom-tab-bar:
    backgroundColor: '{colors.surface}'
    borderColor: '{colors.line-strong}'
    borderWidth: 2px 0 0 0
    height: 64px
    tabInactiveColor: '{colors.ink-muted}'
    tabActiveColor: '{colors.accent}'
    activeIndicator: 'pill-formet bakgrunn {colors.canvas} bak ikon + fet etikett'
    labelTypography: '{typography.status-label}'
    tabMinHeight: '{spacing.tap-min}'
  state-card:
    backgroundColor: '{colors.surface}'
    textColor: '{colors.ink}'
    borderColor: '{colors.line-strong}'
    borderWidth: 2px
    rounded: '{rounded.xl}'
    padding: '12px 16px'
  state-card-success:
    backgroundColor: '{colors.hit-bg}'
    textColor: '{colors.hit}'
    borderColor: '{colors.hit}'
  state-card-error:
    backgroundColor: '{colors.surface}'
    textColor: '{colors.ink}'
    borderColor: '{colors.gap}'
    iconColor: '{colors.gap}'
---

## Brand & Style

Seksti-sju skal føles som et moderne, vennlig verktøy for studenter, ikke som et rekrutteringssystem. «Myke kort» betyr runde kort med tydelige kanter, fet vekt på alt som skal leses først, og stor, rolig plass rundt. Ingen enkelt ting dominerer resultatsiden: scoren som ring og de tre tallene (Treff, Delvis treff, Ikke funnet) er like tunge.

Åpenhet om KI er en del av identiteten, ikke en fotnote. To merker bærer den: **stiplet «✦ KI»** for det språkmodellen har laget, og **heldekkende «Kode»** for det vanlig kode har regnet ut. Stiplet betyr «foreslått, kan variere», heldekkende betyr «fast regel, samme svar hver gang». Merkene er ikke dekor og brukes bare til dette.

Appnavnet «Seksti-sju» settes som ren ordmerke (`{typography.wordmark}`), uten logo.

Konflikter: spinene (denne filen og EXPERIENCE.md) vinner over mocken `mockups/direction-myke-kort.html`. Mocken er et visuelt referansepunkt, ikke en kontrakt. Der den avviker fra tabellene her (for eksempel kantfargen på inndata og de to forklaringsboksene med KI/Kode under scoren), gjelder spinene.

## Colors

Paletten er indigo-tonet og kjølig, med tre statusfarger som alltid følges av ikon og tekst. Mørk modus har egne tokens (`-dark`); komponenttokenene under `components` gjelder lys modus, og mørke verdier byttes 1:1 til tilsvarende `-dark`-token.

- **Canvas** (`{colors.canvas}` / `{colors.canvas-dark}`): sidebakgrunn og bakgrunn for nøkkelordkort inne i grupper.
- **Surface** (`{colors.surface}` / `{colors.surface-dark}`): kort, felt, fanelinje.
- **Ink** (`{colors.ink}`): brødtekst og tall. **Ink muted** (`{colors.ink-muted}`): ledetekst, notater, inaktive faner, plassholder.
- **Line** (`{colors.line}`): dekorative skiller og ringens spor. Aldri eneste markering av en kontroll.
- **Line strong** (`{colors.line-strong}`): kant på felt, filopplasting, øvre kant på fanelinjen og toppfelt-pille. Ny verdi, se kontrastfunn under.
- **Accent** (`{colors.accent}`): primærhandling, lenker, fokusring, KI-/Kode-merker, aktiv fane. **On-accent** er teksten oppå accent-flater.
- **Hit / Partial / Gap** med `-bg`: kun for status (Treff, Delvis treff, Ikke funnet) og for demobanneret (Partial). Brukes aldri til pynt.

Status vises aldri bare med farge: hver status har ikon (✓ ◐ ✕) og tekst.

### Kontrast (WCAG 2.x, beregnet med relativ luminans)

Alle forhold er regnet ut på nytt fra hex-verdiene; tallene i mocken er estimater og avviker noe (for eksempel er Delvis treff 7,75:1, ikke 7,0:1).

**Lys modus**

| Forgrunn | Bakgrunn | Forhold | Bruk | Krav | Status |
|---|---|---|---|---|---|
| `ink` #1B1F3B | `canvas` #EEF2FF | 14,38 | brødtekst på side/nøkkelordkort | 4,5 | OK |
| `ink` | `surface` #FFFFFF | 16,08 | brødtekst på kort, felt | 4,5 | OK |
| `ink-muted` #4B5075 | `canvas` | 6,95 | notater, ledetekst | 4,5 | OK |
| `ink-muted` | `surface` | 7,77 | plassholder, inaktiv fane | 4,5 | OK |
| `accent` #3A3FD6 | `surface` | 7,34 | lenker, KI-merke, sekundærknapp | 4,5 | OK |
| `accent` | `canvas` | 6,56 | lenker på side | 4,5 | OK |
| `on-accent` #FFFFFF | `accent` | 7,34 | primærknapp, Kode-merke | 4,5 | OK |
| `hit` #0B5D36 | `hit-bg` #D9F5E5 | 6,89 | stat-flis, statusmerke Treff | 4,5 | OK |
| `hit` | `surface` | 7,97 | gruppetittel-ikon, kantfarge | 4,5 / 3 | OK |
| `hit` | `canvas` | 7,13 | statustekst på nøkkelordkort | 4,5 | OK |
| `partial` #6B3F00 | `partial-bg` #FFECCB | 7,75 | stat-flis, merke Delvis treff, demobanner | 4,5 | OK |
| `partial` | `surface` / `canvas` | 8,99 / 8,04 | kant og tekst | 4,5 | OK |
| `gap` #A1172B | `gap-bg` #FFE0E4 | 6,37 | stat-flis, merke Ikke funnet | 4,5 | OK |
| `gap` | `surface` / `canvas` | 7,86 / 7,03 | feiltekst, kant | 4,5 | OK |
| `line` #D5DBF7 | `surface` / `canvas` | 1,37 / 1,23 | **kant på felt og kontroller** | 3 (UI) | **FEIL** |
| `line-strong` #7A80AD (foreslått) | `surface` / `canvas` | 3,81 / 3,40 | kant på felt, filopplasting, fanelinje | 3 (UI) | OK |

**Mørk modus**

| Forgrunn | Bakgrunn | Forhold | Bruk | Krav | Status |
|---|---|---|---|---|---|
| `ink-dark` #EEF0FF | `canvas-dark` #11132A | 16,12 | brødtekst | 4,5 | OK |
| `ink-dark` | `surface-dark` #1B1E3F | 14,22 | brødtekst på kort | 4,5 | OK |
| `ink-muted-dark` #B4B9E6 | `canvas-dark` | 9,58 | notater | 4,5 | OK |
| `ink-muted-dark` | `surface-dark` | 8,45 | plassholder, inaktiv fane | 4,5 | OK |
| `accent-dark` #A9ADFF | `surface-dark` | 7,75 | lenker, KI-merke, sekundærknapp | 4,5 | OK |
| `accent-dark` | `canvas-dark` | 8,79 | lenker på side | 4,5 | OK |
| `on-accent-dark` #1B1E3F | `accent-dark` | 7,75 | primærknapp, Kode-merke | 4,5 | OK |
| `hit-dark` #8CEBB4 | `hit-bg-dark` #12382A | 9,02 | stat-flis, merke | 4,5 | OK |
| `hit-dark` | `surface-dark` / `canvas-dark` | 11,24 / 12,74 | kant, statustekst | 4,5 | OK |
| `partial-dark` #FFD488 | `partial-bg-dark` #3E2C0C | 9,57 | stat-flis, merke, demobanner | 4,5 | OK |
| `partial-dark` | `surface-dark` / `canvas-dark` | 11,52 / 13,06 | kant | 4,5 | OK |
| `gap-dark` #FFA3B0 | `gap-bg-dark` #431A25 | 7,87 | stat-flis, merke | 4,5 | OK |
| `gap-dark` | `surface-dark` / `canvas-dark` | 8,53 / 9,66 | feiltekst, kant | 4,5 | OK |
| `line-dark` #323761 | `surface-dark` / `canvas-dark` | 1,42 / 1,61 | **kant på felt og kontroller** | 3 (UI) | **FEIL** |
| `line-strong-dark` #6A71AD (foreslått) | `surface-dark` / `canvas-dark` | 3,51 / 3,98 | kant på felt, filopplasting, fanelinje | 3 (UI) | OK |

**Funn og rettelser**

1. Ingen tekstpar er under 4,5:1 i noen modus.
2. `line` (1,23–1,61:1) er for svak til å markere kanten på tekstfelt, filopplasting, fanelinje og toppfelt-pille (UI-komponenter krever 3:1). Rettet med `line-strong` / `line-strong-dark`. `line` beholdes bare til dekorative skiller og ringens spor; scoren er alltid også oppgitt som tall, så sporet bærer ingen informasjon alene.
3. Ringsegmentene mot sporet er 5,81 (Treff) og 6,55 (Delvis treff) i lys modus, godt over 3:1. Mellom segmentene legges en 2 px strek i `{colors.surface}`, slik at Treff og Delvis treff ikke bare skilles på fargetone; fordelingen står også som tall i flisene.
4. Kantene på statuskort (`hit`, `partial`, `gap` mot `surface`) er over 7:1 og regnes som både dekor og tillatt UI-kontrast.

## Typography

Systemskrift (`system-ui`-stabelen), ingen nedlastede fonter: raskt, lokalt og trygt for kurs og sensor. Vekten er fet av vane: overskrifter og tall 900, brødtekst 500, ledetekst 600, knapper og statusmerker 800. Tallene er store og tunge (`{typography.ring-number}`, `{typography.stat-number}`) fordi de er budskapet.

- Skjermtittel: `{typography.display}` (26 px på mobil, `{typography.display-mobile}`).
- Seksjon på sekundærsider: `{typography.heading}`. Gruppetittel i sammenleggbart kort: `{typography.group-title}`. Nøkkelord: `{typography.item-title}`.
- Brødtekst `{typography.body}`; sitat `{typography.quote}`; notater og bildetekster `{typography.note}`; formelen i «Slik regnes scoren» `{typography.mono}`.
- Brødtekst er aldri under 14 px. Merker og statuslabeler (12 px) er alltid fet og alltid kombinert med ikon.
- Skalering: all tekst i `rem`/relative enheter; siden må tåle 200 % zoom uten tap av innhold.

## Layout & Spacing

Skala: 4 / 6 / 10 / 12 / 16 / 20 / 28 / 32 px (`{spacing.1}` til `{spacing.8}`). Gap mellom kort 10–16 px; kortpolstring 20 px (16 px på mobil).

- Innholdsbredde maks `{spacing.page-max}` (940 px), sentrert. Sidemargin `{spacing.page-pad}` (28 px) på desktop og `{spacing.page-pad-mobile}` (12 px) på mobil.
- Brytepunkt: containerbredde 700 px. Under 700 px er alt én kolonne: hero (ring og flis-rad) stables, nøkkelordkort og KI/Kode-merkerader går til én kolonne, flisene krymper (tall 32 px).
- Over 700 px: hero har ring-kort (260 px) og flisekort side om side; nøkkelord ligger i to kolonner i hver gruppe.
- Minimum 375 px bredde. Ingen horisontal rulling: lange ord og sitat bryter (`overflow-wrap: anywhere`), ingen faste bredder over 100 %.
- Trykkflater minst `{spacing.tap-min}` (44 px) i høyde og bredde; knapper `{spacing.button-height}` (48 px).
- Mobil: fast fanelinje nederst; innholdet får bunnmarg slik at siste element ikke skjules.

## Elevation & Depth

Flatt. Dybde kommer fra kantlinje (2 px) og flatefarge (`surface` mot `canvas`), ikke fra skygger. Ingen skygger på kort, knapper eller fanelinje. Fanelinjen skilles fra innholdet med en 2 px øvre kant i `{colors.line-strong}`. Dialoger (slettebekreftelse) ligger oppå en dempet overflate; de bruker samme kort-stil og en halvtransparent `ink`-skrim, ikke skygge.

## Shapes

Alt er rundt. `{rounded.card}` (24 px) for store kort og gruppekort (20 px på mobil), `{rounded.xl}` (20 px) for tilstandskort, `{rounded.lg}` (18 px) for statistikkfliser, `{rounded.md}` (16 px) for nøkkelordkort, tekstfelt og filopplasting, `{rounded.sm}` (12 px) for små flater, `{rounded.full}` for knapper, merker, pillen i toppfeltet og statusmerker. Ringen er en perfekt sirkel. Ingen skarpe hjørner.

## Components

Visuelle spesifikasjoner. Oppførsel står i EXPERIENCE.md, Component Patterns. Komponentene `bottom-tab-bar`, `top-bar`, `button-secondary`, `text-area`, `file-drop` og `demo-banner` er avledet fra mockens tokens og vist i [key-mobil-navigasjon](mockups/key-mobil-navigasjon.html), [key-analyse-inndata](mockups/key-analyse-inndata.html) og [key-forbedre](mockups/key-forbedre.html). Menypanelet og den markerte setningen er nye komponenter. Alle må sjekkes visuelt ved bygging.

- **Ring score** (`ring-score`): 180 px sirkel, tykkelse 23 px, sporet i `{colors.line}`, Treff-segment i `{colors.hit}`, Delvis treff-segment i `{colors.partial}`, resten er sporet. Tallet i `{typography.ring-number}` midt i sirkelen, «av 100» under i `{typography.note}`. Hele ringen har tekstalternativ «Score 58 av 100». På mobil 180 px, sentrert i eget kort.
- **Stat tile** (`stat-tile-hit`, `stat-tile-partial`, `stat-tile-gap`): tre like store fliser i en rad. Stort tall (`{typography.stat-number}`), under det ikon og navn: «✓ Treff», «◐ Delvis treff», «✕ Ikke funnet». Bakgrunn `-bg`, tekst i statusfargen. På mobil tall 32 px og gap 6 px, men fortsatt tre i rad.
- **Classification card** (`classification-card`): sammenleggbart kort per status. Kant 2 px i statusfargen, bakgrunn `{colors.surface}`. Sammendraget (min 44 px høyt) har rundt ikon (32 px, `-bg` med statusfargen), tittel «Treff · 7» i `{typography.group-title}` og en ▾ til høyre som roterer når den er lukket. Innhold: nøkkelordkort i to kolonner (én på mobil).
- **Keyword item** (`keyword-item`): kort på `{colors.canvas}` med statusmerke øverst, nøkkelord i `{typography.item-title}`, sitat og eventuelt notat.
- **Status badge** (`status-badge-*`): pille med ikon + tekst («✓ Treff»), `-bg` med statusfarge. Alltid både ikon og tekst.
- **KI-pille** (`pill-ki`): gjennomsiktig bakgrunn, 2 px **stiplet** kant og tekst i `{colors.accent}`, tekst «✦ KI». Betyr: laget av språkmodellen.
- **Kode-pille** (`pill-kode`): **heldekkende** `{colors.accent}` med `{colors.on-accent}`-tekst, tekst «Kode». Betyr: regnet ut av vanlig kode. Stiplet kontra heldekkende gjør at forskjellen ikke hviler på farge.
- **Sitat med uthevet treff** (`quote`): sitatet i `{typography.quote}` i «»; treffordet utheves med vekt 900 **og** 2 px understrek (2 px forskyvning), uten farge eller bakgrunn, så uthevingen virker uansett fargesyn og modus.
- **Primærknapp** (`button-primary`): heldekkende accent, hvit/mørk tekst, pille-form, 48 px høy. Fokus: 3 px ring i `{colors.accent}` med 2 px mellomrom. Én primærknapp per skjermbilde.
- **Sekundærknapp** (`button-secondary`): `{colors.surface}` med 2 px accent-kant og accent-tekst. Tekstlenke som tredje nivå: accent, vekt 800, understreket ved fokus og hover.
- **Tekstområde** (`text-area`): `{colors.surface}`, 2 px `{colors.line-strong}`-kant, `{rounded.md}`, min 160 px høy. Fokus: kant `{colors.accent}` pluss fokusring. Feil: kant `{colors.gap}`, ✕-ikon og feiltekst under. Etikett alltid synlig over feltet, aldri bare plassholder. Tegnteller (`{typography.note}`) under.
- **Filopplasting** (`file-drop`): stiplet 2 px `{colors.line-strong}`-kant på `{colors.canvas}`, ikon, tekst «Last opp PDF» og knapp. Aktiv (fil dras over): kant `{colors.accent}`. Valgt fil: filnavn og størrelse med «Fjern».
- **Demobanner** (`demo-banner`): full bredde øverst (over toppfeltet), `{colors.partial-bg}` med `{colors.partial}`-tekst og kant, ikon ⚠ eller «Demo»-merke og kort tekst. Ikke avvisbar.
- **Toppfelt** (`top-bar`): ordmerket «Seksti-sju» til venstre, konteksttekst som pille (`{colors.surface}`, `{colors.line-strong}`-kant) og «Meny» til høyre. På desktop også navigasjonslenker.
- **Fanelinje** (`bottom-tab-bar`): kun på mobil. Fast nederst, `{colors.surface}`, 64 px høy, øvre kant 2 px `{colors.line-strong}`. Hver fane: ikon over etikett, min 44 px. Aktiv fane: `{colors.accent}`, fet etikett og avrundet `{colors.canvas}`-flate bak ikonet (ikke bare farge).
- **Tilstandskort** (`state-card`, `-success`, `-error`): kort for «ny score» (forrige → ny med ↑ poeng), «ingen gap» (grønt, ✓), «ikke lesbar» og andre feil (✕ og tekst, kant i `{colors.gap}`). Tall i delta-visningen: 32 px, vekt 900.

## Do's and Don'ts

Gjør:
- Bruk to merker for åpenhet om KI: stiplet «✦ KI» og heldekkende «Kode». Ingenting annet signaliserer opphav.
- Vis status med ikon og tekst, alltid. Uthev sitat med vekt og understrek, ikke farge.
- Hold de tre tallene like tunge som scoren; ingen enkelt del skal dominere resultatsiden.
- Bruk `{colors.line-strong}` på alt som er en kontroll (felt, filopplasting, fanelinje).
- Test begge moduser og 375 px bredde for hver ny komponent.

Ikke gjør:
- Ikke bruk status- eller accent-farger til pynt, og ikke bruk rødt/grønt alene.
- Ikke bruk skygger, gradienter eller skarpe hjørner.
- Ikke legg inn en forklaringsboks om KI/Kode på resultatsiden; forklaringen ligger på «Slik regnes scoren».
- Ikke bruk `{colors.line}` som eneste kant på en kontroll (1,2–1,6:1).
- Ikke lag en logo; ordmerket er ren tekst.
