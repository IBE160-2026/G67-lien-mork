"""Promptmaler. Endres en mal, økes PROMPT_VERSJON og svarene spilles inn på nytt (AD-8)."""

# "2": første ekte promptmal for nøkkelord (story 2.1).
# "3": utdanningskrav og ordtelling (story 2.2); versjon 2 ga «Bachelor i … og …» med 5 ord.
# "4": annonsens språk avgjøres i kode og står i brukermeldingen (story 2.2); versjon 3 ga
#      norske nøkkelord for en engelsk annonse.
# "5": lengdegrensen på tre ord går foran annonsens ordlyd (story 2.2); versjon 4 ga et
#      gradsnavn på fem ord for 01-okonomi.
# "6": bygger på 4; høyst 15 nøkkelord (de viktigste) og lengdegrense med nøytralt eksempel
#      (story 2.2). Versjon 5 ga over 15 nøkkelord og kopierte eksemplet «bachelorgrad».
PROMPT_VERSJON = "6"
