# Forventet: PDF uten tekst

`cv-uten-tekst.pdf` er en tom side uten tekstlag, som et skannet bilde. Appen sier at den ikke fant tekst og ber studenten lime inn CV-en som tekst (FR-2, UJ-1). Ingen analyse kjøres.

Merk: PDF-en er laget for hånd. Den første versjonen manglet xref-tabell og `startxref`, så pypdf kunne ikke åpne den; den er erstattet med en gyldig tom side (én A4-side uten innhold, med fullstendig xref-tabell).
