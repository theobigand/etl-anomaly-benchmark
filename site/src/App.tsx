import { useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { loadSiteBundle } from "./data/loader";
import { AiopsPage } from "./pages/AiopsPage";
import { ArchitecturePage } from "./pages/ArchitecturePage";
import { DatasetsPage } from "./pages/DatasetsPage";
import { ExperimentsPage } from "./pages/ExperimentsPage";
import { ObservabilityPage } from "./pages/ObservabilityPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ProgramPage } from "./pages/ProgramPage";
import { PublicationsPage } from "./pages/PublicationsPage";
import { ReproducibilityPage } from "./pages/ReproducibilityPage";
import { ResultsPage } from "./pages/ResultsPage";
import { StudiesPage } from "./pages/StudiesPage";
import { SimulatorPage } from "./pages/SimulatorPage";
import type { SiteBundle } from "./types";

export function App({ initialBundle }: { initialBundle?: SiteBundle }) {
  const [bundle, setBundle] = useState<SiteBundle | null>(initialBundle ?? null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (initialBundle) return;
    let active = true;
    loadSiteBundle()
      .then((data) => {
        if (active) setBundle(data);
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : String(err));
      });
    return () => {
      active = false;
    };
  }, [initialBundle]);

  if (error) {
    return (
      <main className="main">
        <h1>Failed to load thesis data</h1>
        <p className="muted">{error}</p>
      </main>
    );
  }

  if (!bundle) {
    return (
      <main className="main" aria-busy="true">
        <p className="kicker">Loading committed thesis evidence...</p>
      </main>
    );
  }

  return (
    <Layout scientificFingerprint={bundle.facts.fingerprints.scientific}>
      <Routes>
        <Route path="/" element={<OverviewPage bundle={bundle} />} />
        <Route path="/architecture" element={<ArchitecturePage bundle={bundle} />} />
        <Route path="/datasets" element={<DatasetsPage bundle={bundle} />} />
        <Route path="/simulator" element={<SimulatorPage />} />
        <Route path="/experiments" element={<ExperimentsPage bundle={bundle} />} />
        <Route path="/observability" element={<ObservabilityPage bundle={bundle} />} />
        <Route path="/aiops" element={<AiopsPage bundle={bundle} />} />
        <Route path="/program" element={<ProgramPage bundle={bundle} />} />
        <Route path="/studies" element={<StudiesPage bundle={bundle} />} />
        <Route path="/results" element={<ResultsPage bundle={bundle} />} />
        <Route path="/reproducibility" element={<ReproducibilityPage bundle={bundle} />} />
        <Route path="/publications" element={<PublicationsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
