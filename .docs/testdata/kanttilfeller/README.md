# Kanttilfeller (PRD §7)

Hver mappe tester én regel. Alle tekster er fiktive.

| Mappe | Regel | Forventet resultat |
|---|---|---|
| `ulikt-sprak/` | FR-3: CV og annonse på ulike språk | Ingen analyse; beskjed om at bare tekster på samme språk sammenlignes |
| `tredje-sprak/` | FR-3: tekst på støttet språk mangler | Ingen analyse; beskjed om at bare norsk og engelsk støttes |
| `kort-tekst/` | FR-3: under 30 ord | Ingen analyse; beskjed om at språket ikke kan avgjøres |
| `pdf-uten-tekst/` | FR-2: PDF uten lesbar tekst | Beskjed om å lime inn teksten i stedet |

Alle fire skal virke i demomodus og uten API-nøkkel (språk og PDF-lesing gjøres i kode, NFR-11).
