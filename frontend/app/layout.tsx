import type { Metadata } from "next";
import { DemoBanner } from "@/components/DemoBanner";
import { Fanelinje } from "@/components/Fanelinje";
import { FokusVedSidebytte } from "@/components/FokusVedSidebytte";
import { TopBar } from "@/components/TopBar";
import { AnalyseKontekst } from "@/lib/AnalyseKontekst";
import { KontoKontekst } from "@/lib/KontoKontekst";
import { TEMA_SKRIPT } from "@/lib/tema";
import "./globals.css";

export const metadata: Metadata = {
  title: "Seksti-sju",
  description: "Se hvor godt CV-en din treffer en stillingsannonse.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    // suppressHydrationWarning: temaskriptet setter data-theme før React hydrerer.
    <html lang="nb" className="h-full antialiased" suppressHydrationWarning>
      <head>
        <script dangerouslySetInnerHTML={{ __html: TEMA_SKRIPT }} />
      </head>
      <body className="min-h-full">
        <a href="#innhold" className="hopp-til-innhold">
          Hopp til innhold
        </a>
        <AnalyseKontekst>
          <KontoKontekst>
            <div className="@container flex min-h-dvh flex-col">
              <DemoBanner />
              <TopBar />
              <main
                id="innhold"
                tabIndex={-1}
                // Under 700 px får innholdet bunnmarg for den faste fanelinjen (64 px), så ingenting skjules.
                className="mx-auto w-full max-w-side flex-1 px-side-pad-mobil pt-2 pb-[calc(4rem+2rem+env(safe-area-inset-bottom))] @bred:px-side-pad @bred:pb-8"
              >
                {children}
              </main>
              <Fanelinje />
            </div>
            <FokusVedSidebytte />
          </KontoKontekst>
        </AnalyseKontekst>
      </body>
    </html>
  );
}
