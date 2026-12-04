// Generert — ikke rediger.
// Lages av `npm run typer` (repo-roten) fra Pydantic-modellene i backend/app/api/skjema.py.

export interface paths {
    "/api/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Hent Status */
        get: operations["hent_status_api_status_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/demo/testpar": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Hent Testpar */
        get: operations["hent_testpar_api_demo_testpar_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/analyse": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Analyser */
        post: operations["analyser_api_analyse_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/forbedre": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Forbedre */
        post: operations["forbedre_api_forbedre_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/cv/pdf": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Last Opp Pdf */
        post: operations["last_opp_pdf_api_cv_pdf_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/konto": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Registrer */
        post: operations["registrer_api_konto_post"];
        /** Slett Konto */
        delete: operations["slett_konto_api_konto_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/konto/logg-inn": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Logg Inn */
        post: operations["logg_inn_api_konto_logg_inn_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/konto/logg-ut": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Logg Ut */
        post: operations["logg_ut_api_konto_logg_ut_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/konto/meg": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Meg */
        get: operations["meg_api_konto_meg_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/analyser": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Analyser */
        get: operations["list_analyser_api_analyser_get"];
        put?: never;
        /** Lagre Analyse */
        post: operations["lagre_analyse_api_analyser_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/analyser/{analyse_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Hent Analyse */
        get: operations["hent_analyse_api_analyser__analyse_id__get"];
        /** Oppdater Analyse */
        put: operations["oppdater_analyse_api_analyser__analyse_id__put"];
        post?: never;
        /**
         * Slett Analyse
         * @description Sletter analysen for godt (FR-23); `IKKE_FUNNET` når den ikke tilhører kontoen.
         */
        delete: operations["slett_analyse_api_analyser__analyse_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/cver": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List Cver */
        get: operations["list_cver_api_cver_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/cver/{lagret_cv_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Hent Cv */
        get: operations["hent_cv_api_cver__lagret_cv_id__get"];
        put?: never;
        post?: never;
        /**
         * Slett Cv
         * @description Sletter den lagrede CV-en og analysene som bruker den (FR-23).
         */
        delete: operations["slett_cv_api_cver__lagret_cv_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/gap": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Tilbakevendende Gap */
        get: operations["tilbakevendende_gap_api_gap_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/mine-data": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Mine Data */
        get: operations["mine_data_api_mine_data_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /**
         * AnalyseForesporsel
         * @description `POST /api/analyse` (AD-21). Innholdsgrenser sjekkes i services, ikke her (AD-15).
         *
         *     Ukjente felter (f.eks. `testpar_id`) avvises med `UGYLDIG_FORESPORSEL`.
         */
        AnalyseForesporsel: {
            /** Cv */
            cv: string;
            /** Annonse */
            annonse: string;
            /** Nokkelord */
            nokkelord?: string[] | null;
            /** Nokkelord Token */
            nokkelord_token?: string | null;
            /** Forrige Cv */
            forrige_cv?: string | null;
        };
        /**
         * AnalyseOversiktUt
         * @description En rad i `GET /api/analyser`, nyeste først. `opprettet` er ISO 8601 i UTC.
         */
        AnalyseOversiktUt: {
            /** Id */
            id: string;
            /** Navn */
            navn: string;
            /** Score */
            score: number;
            /**
             * Sprak
             * @enum {string}
             */
            sprak: "nb" | "en";
            /** Opprettet */
            opprettet: string;
            /** Lagret Cv Id */
            lagret_cv_id: string;
        };
        /**
         * AnalyseResultat
         * @description Analysekontrakten (AD-21). Samme form i Resultat, Forbedre, lagring og historikk.
         */
        AnalyseResultat: {
            /** Cv */
            cv: string;
            /** Annonse */
            annonse: string;
            /**
             * Sprak
             * @enum {string}
             */
            sprak: "nb" | "en";
            /** Stillingstittel */
            stillingstittel: string;
            /** Nokkelord */
            nokkelord: components["schemas"]["NokkelordResultat"][];
            /** Score */
            score: number;
            fordeling: components["schemas"]["Fordeling"];
            /** Gap */
            gap: number[];
            /** Merknader */
            merknader: "FA_NOKKELORD"[];
            /** Nokkelord Token */
            nokkelord_token: string;
            /** Nokkelord Gjenbrukt */
            nokkelord_gjenbrukt: boolean;
            /** Trinn2 Tilgjengelig */
            trinn2_tilgjengelig: boolean;
            endring: components["schemas"]["Endring"] | null;
        };
        /** AvsnittUt */
        AvsnittUt: {
            /** Setninger */
            setninger: components["schemas"]["Setning"][];
            /** Sitater */
            sitater: components["schemas"]["Sitat"][];
        };
        /** Body_last_opp_pdf_api_cv_pdf_post */
        Body_last_opp_pdf_api_cv_pdf_post: {
            /** Fil */
            fil: string;
        };
        /** BrevdisposisjonUt */
        BrevdisposisjonUt: {
            /** Innledning */
            innledning: components["schemas"]["Setning"][];
            /** Motivasjon */
            motivasjon: components["schemas"]["Setning"][];
            /** Relevant Erfaring */
            relevant_erfaring: components["schemas"]["ErfaringspunktUt"][];
            /** Avslutning */
            avslutning: components["schemas"]["Setning"][];
        };
        /** BrevutkastUt */
        BrevutkastUt: {
            /** Avsnitt */
            avsnitt: components["schemas"]["AvsnittUt"][];
        };
        /**
         * CvSvar
         * @description `POST /api/cv/pdf` (AD-22): den kanoniske teksten som ble lest ut av PDF-en.
         */
        CvSvar: {
            /** Cv */
            cv: string;
        };
        /** EndretNokkelord */
        EndretNokkelord: {
            /** Indeks */
            indeks: number;
            /**
             * Fra
             * @enum {string}
             */
            fra: "treff" | "delvis_treff" | "ikke_funnet";
            /**
             * Til
             * @enum {string}
             */
            til: "treff" | "delvis_treff" | "ikke_funnet";
        };
        /** Endring */
        Endring: {
            /** Forrige Score */
            forrige_score: number;
            /** Ny Score */
            ny_score: number;
            /** Endrede */
            endrede: components["schemas"]["EndretNokkelord"][];
        };
        /** ErfaringspunktUt */
        ErfaringspunktUt: {
            /** Setninger */
            setninger: components["schemas"]["Setning"][];
            /** Sitater */
            sitater: components["schemas"]["Sitat"][];
        };
        /** FeilElement */
        FeilElement: {
            /** Kode */
            kode: string;
            /** Felt */
            felt?: string | null;
            /** Detaljer */
            detaljer?: {
                [key: string]: unknown;
            } | null;
        };
        /** FeilSvar */
        FeilSvar: {
            /** Feil */
            feil: components["schemas"]["FeilElement"][];
        };
        /**
         * ForbedreForesporsel
         * @description `POST /api/forbedre` (AD-20). Aldri klassifisering, score eller sitater fra klienten.
         *
         *     Manglende eller ugyldig `nokkelord_token` gir `NOKKELORD_UGYLDIG` fra servicen.
         */
        ForbedreForesporsel: {
            /** Cv */
            cv: string;
            /** Annonse */
            annonse: string;
            /** Nokkelord */
            nokkelord?: string[] | null;
            /** Nokkelord Token */
            nokkelord_token?: string | null;
            /**
             * Skrivemodus
             * @enum {string}
             */
            skrivemodus: "foresla" | "skriv_om";
        };
        /**
         * ForbedreSvar
         * @description Svaret fra `POST /api/forbedre` (AD-20). Felter som ikke hører til modusen er tomme.
         */
        ForbedreSvar: {
            /**
             * Skrivemodus
             * @enum {string}
             */
            skrivemodus: "foresla" | "skriv_om";
            /**
             * Sprak
             * @enum {string}
             */
            sprak: "nb" | "en";
            /** Forslag */
            forslag: components["schemas"]["ForslagUt"][];
            /** Sporsmal */
            sporsmal: components["schemas"]["Sporsmal"][];
            brevdisposisjon: components["schemas"]["BrevdisposisjonUt"] | null;
            /** Omskrivinger */
            omskrivinger: components["schemas"]["OmskrivingUt"][];
            brevutkast: components["schemas"]["BrevutkastUt"] | null;
        };
        /** Fordeling */
        Fordeling: {
            /** Treff */
            treff: number;
            /** Delvis Treff */
            delvis_treff: number;
            /** Ikke Funnet */
            ikke_funnet: number;
        };
        /** ForslagUt */
        ForslagUt: {
            /** Nokkelord Indeks */
            nokkelord_indeks: number;
            sitat: components["schemas"]["Sitat"];
            /** Rad */
            rad: string;
        };
        /**
         * GapSvar
         * @description `GET /api/gap`: tilbakevendende gap, størst først. Regnes ut ved lesing, lagres aldri.
         */
        GapSvar: {
            /** Gap */
            gap: components["schemas"]["TilbakevendendeGapUt"][];
        };
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /**
         * InnloggingForesporsel
         * @description `POST /api/konto/logg-inn`. Feil adresse og feil passord gir samme svar
         *     (`FEIL_INNLOGGING`); grensene her er bare ytre vern mot store kropper.
         */
        InnloggingForesporsel: {
            /** Epost */
            epost: string;
            /** Passord */
            passord: string;
        };
        /**
         * KontoForesporsel
         * @description `POST /api/konto`. Alt annet enn `samtykke: true` regnes som manglende samtykke
         *     (`SAMTYKKE_MANGLER`); e-post og passord sjekkes i `services/konto.py`.
         */
        KontoForesporsel: {
            /** Epost */
            epost: string;
            /** Passord */
            passord: string;
            /**
             * Samtykke
             * @default false
             */
            samtykke: boolean;
        };
        /** KontoSvar */
        KontoSvar: {
            konto: components["schemas"]["KontoUt"];
        };
        /** KontoUt */
        KontoUt: {
            /** Id */
            id: string;
            /** Epost */
            epost: string;
        };
        /**
         * LagreAnalyseForesporsel
         * @description `POST /api/analyser` og `PUT /api/analyser/{id}` (AD-19).
         *
         *     Aldri score eller klassifisering fra klienten: tjeneren regner analysen på nytt med
         *     nøkkelordene fra et gyldig token (ellers `NOKKELORD_UGYLDIG`). `trinn2` er svaret fra
         *     `POST /api/forbedre` slik klienten fikk det; sitatene kontrolleres på nytt mot CV-en
         *     (`SITATKONTROLL_FEILET`). `navn` må ha 1–120 tegn etter at mellomrom først og sist er
         *     fjernet; det sjekkes i servicen. Ukjente felter (f.eks. `score`) avvises.
         *
         *     Lengdene her er bare ytre vern mot store kropper (`UGYLDIG_FORESPORSEL`); de egentlige
         *     innholdsgrensene (15 000 tegn i annonsen, 120 i navnet) sjekkes i services (AD-15).
         */
        LagreAnalyseForesporsel: {
            /** Navn */
            navn: string;
            /** Cv */
            cv: string;
            /** Annonse */
            annonse: string;
            /** Nokkelord */
            nokkelord: string[];
            /** Nokkelord Token */
            nokkelord_token: string;
            /** Lagret Cv Id */
            lagret_cv_id?: string | null;
            trinn2?: components["schemas"]["ForbedreSvar"] | null;
        };
        /**
         * LagretAnalyseSvar
         * @description Den lagrede analysen og CV-en den peker på. Klienten sender `lagret_cv_id` med neste
         *     lagring i samme økt, så samme CV ikke lagres to ganger (AD-19).
         */
        LagretAnalyseSvar: {
            /** Id */
            id: string;
            /** Navn */
            navn: string;
            /** Lagret Cv Id */
            lagret_cv_id: string;
        };
        /**
         * LagretAnalyseUt
         * @description `GET /api/analyser/{id}`: øyeblikksbildet slik det ble lagret, aldri regnet på nytt.
         */
        LagretAnalyseUt: {
            /** Id */
            id: string;
            /** Navn */
            navn: string;
            /**
             * Sprak
             * @enum {string}
             */
            sprak: "nb" | "en";
            /** Opprettet */
            opprettet: string;
            resultat: components["schemas"]["AnalyseResultat"];
            trinn2: components["schemas"]["ForbedreSvar"] | null;
            /** Lagret Cv Id */
            lagret_cv_id: string;
        };
        /**
         * LagretCvOversiktUt
         * @description En rad i `GET /api/cver`, uten tekst.
         */
        LagretCvOversiktUt: {
            /** Id */
            id: string;
            /**
             * Sprak
             * @enum {string}
             */
            sprak: "nb" | "en";
            /** Opprettet */
            opprettet: string;
        };
        /**
         * LagretCvUt
         * @description `GET /api/cver/{id}`: den lagrede CV-en med tekst. Teksten brukes aldri som
         *     `lagret_cv_id` i trinn 1 eller 2; klienten poster den som vanlig tekst (AD-19).
         */
        LagretCvUt: {
            /** Id */
            id: string;
            /**
             * Sprak
             * @enum {string}
             */
            sprak: "nb" | "en";
            /** Opprettet */
            opprettet: string;
            /** Cv */
            cv: string;
        };
        /**
         * MineDataCvUt
         * @description En lagret CV i Mine data: `utdrag` er de første 80 tegnene av teksten.
         */
        MineDataCvUt: {
            /** Id */
            id: string;
            /**
             * Sprak
             * @enum {string}
             */
            sprak: "nb" | "en";
            /** Opprettet */
            opprettet: string;
            /** Utdrag */
            utdrag: string;
        };
        /**
         * MineDataKontoUt
         * @description Det som er lagret om selve kontoen. Tidspunktene er ISO 8601 i UTC.
         */
        MineDataKontoUt: {
            /** Epost */
            epost: string;
            /** Samtykke Tid */
            samtykke_tid: string;
            /** Opprettet */
            opprettet: string;
        };
        /**
         * MineDataUt
         * @description `GET /api/mine-data`: alt som er lagret om kontoen, nyeste først. Antallet CV-er og
         *     analyser er det samme som antallet rader i databasen.
         */
        MineDataUt: {
            konto: components["schemas"]["MineDataKontoUt"];
            /** Cver */
            cver: components["schemas"]["MineDataCvUt"][];
            /** Analyser */
            analyser: components["schemas"]["AnalyseOversiktUt"][];
        };
        /** NokkelordResultat */
        NokkelordResultat: {
            /** Indeks */
            indeks: number;
            /** Tekst */
            tekst: string;
            /**
             * Klassifisering
             * @enum {string}
             */
            klassifisering: "treff" | "delvis_treff" | "ikke_funnet";
            sitat: components["schemas"]["Sitat"] | null;
            /** Synonym */
            synonym: string | null;
            annonse_sitat: components["schemas"]["Sitat"] | null;
        };
        /** OmskrivingUt */
        OmskrivingUt: {
            /** Nokkelord Indeks */
            nokkelord_indeks: number;
            sitat: components["schemas"]["Sitat"];
            /** Omskrevet */
            omskrevet: string;
        };
        /**
         * Setning
         * @description En setning i brevet eller brevdisposisjonen.
         *
         *     `markert_nokkelord` er det første nøkkelordet som er Ikke funnet som setningen nevner
         *     (etter Treff-regelen, også via synonym), i nøkkelordenes rekkefølge; ellers `None`.
         */
        Setning: {
            /** Tekst */
            tekst: string;
            /** Markert Nokkelord */
            markert_nokkelord: string | null;
        };
        /**
         * Sitat
         * @description Segmenter av sitatet, aldri tegnposisjoner (AD-21).
         */
        Sitat: {
            /** Deler */
            deler: components["schemas"]["SitatDel"][];
        };
        /** SitatDel */
        SitatDel: {
            /** Tekst */
            tekst: string;
            /** Uthevet */
            uthevet: boolean;
        };
        /**
         * Sporsmal
         * @description Spørsmål for et nøkkelord som er Ikke funnet. Teksten står i `meldinger.ts`.
         */
        Sporsmal: {
            /**
             * Type
             * @constant
             */
            type: "sporsmal";
            /** Nokkelord Indeks */
            nokkelord_indeks: number;
        };
        /** StatusSvar */
        StatusSvar: {
            /** Demomodus */
            demomodus: boolean;
            /** Prompt Versjon */
            prompt_versjon: string;
            /** Modell */
            modell: string;
        };
        /**
         * TestparSvar
         * @description Et testpar for demoskjermen. Fasiten er aldri med (AD-8).
         */
        TestparSvar: {
            /** Id */
            id: string;
            /** Fagfelt */
            fagfelt: string;
            /** Stillingstittel */
            stillingstittel: string;
            /**
             * Sprak
             * @enum {string}
             */
            sprak: "nb" | "en";
            /** Cv */
            cv: string;
            /** Annonse */
            annonse: string;
        };
        /**
         * TilbakevendendeGapUt
         * @description Et nøkkelord som er Ikke funnet i `antall` av kontoens `av` lagrede analyser på
         *     `sprak` («SQL: Ikke funnet i 3 av 5 analyser»). `tekst` er formen fra den nyeste av dem.
         */
        TilbakevendendeGapUt: {
            /** Tekst */
            tekst: string;
            /**
             * Sprak
             * @enum {string}
             */
            sprak: "nb" | "en";
            /** Antall */
            antall: number;
            /** Av */
            av: number;
        };
        /** ValidationError */
        ValidationError: {
            /** Location */
            loc: (string | number)[];
            /** Message */
            msg: string;
            /** Error Type */
            type: string;
            /** Input */
            input?: unknown;
            /** Context */
            ctx?: Record<string, never>;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    hent_status_api_status_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["StatusSvar"];
                };
            };
        };
    };
    hent_testpar_api_demo_testpar_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["TestparSvar"][];
                };
            };
        };
    };
    analyser_api_analyse_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AnalyseForesporsel"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AnalyseResultat"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Bad Gateway */
            502: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Gateway Timeout */
            504: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    forbedre_api_forbedre_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ForbedreForesporsel"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ForbedreSvar"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Too Many Requests */
            429: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Bad Gateway */
            502: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Gateway Timeout */
            504: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    last_opp_pdf_api_cv_pdf_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "multipart/form-data": components["schemas"]["Body_last_opp_pdf_api_cv_pdf_post"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CvSvar"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    registrer_api_konto_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["KontoForesporsel"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KontoSvar"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Conflict */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    slett_konto_api_konto_delete: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    logg_inn_api_konto_logg_inn_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["InnloggingForesporsel"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KontoSvar"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    logg_ut_api_konto_logg_ut_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    meg_api_konto_meg_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["KontoSvar"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    list_analyser_api_analyser_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AnalyseOversiktUt"][];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    lagre_analyse_api_analyser_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LagreAnalyseForesporsel"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LagretAnalyseSvar"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Bad Gateway */
            502: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    hent_analyse_api_analyser__analyse_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                analyse_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LagretAnalyseUt"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    oppdater_analyse_api_analyser__analyse_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                analyse_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LagreAnalyseForesporsel"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LagretAnalyseSvar"];
                };
            };
            /** @description Bad Request */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Unprocessable Entity */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Bad Gateway */
            502: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    slett_analyse_api_analyser__analyse_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                analyse_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    list_cver_api_cver_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LagretCvOversiktUt"][];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    hent_cv_api_cver__lagret_cv_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                lagret_cv_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LagretCvUt"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    slett_cv_api_cver__lagret_cv_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                lagret_cv_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Not Found */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    tilbakevendende_gap_api_gap_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["GapSvar"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
    mine_data_api_mine_data_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["MineDataUt"];
                };
            };
            /** @description Unauthorized */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
            /** @description Internal Server Error */
            500: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FeilSvar"];
                };
            };
        };
    };
}
