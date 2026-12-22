import { useEffect, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";

export interface WalkthroughStep {
  step: number;
  route: string;
  title: string;
  guidance: string;
}

export const WALKTHROUGH_STEPS: WalkthroughStep[] = [
  {
    step: 1,
    route: "/",
    title: "Thesis Scope and Dual-Plane Separation",
    guidance:
      "Start with the five epistemic scopes separating frozen scientific evidence (Plane A) from live containerized observability and exploratory synthetic AIOps (Plane B).",
  },
  {
    step: 2,
    route: "/architecture",
    title: "Dual-Plane Architecture and 17 ADRs",
    guidance:
      "Click any node in the interactive 3-plane diagram to inspect repository paths, browse the 17 Architecture Decision Records, and read the telemetry overhead table.",
  },
  {
    step: 3,
    route: "/datasets",
    title: "235-Group Dataset Registry v2",
    guidance:
      "Search and filter all 235 acquired provenance groups by category (C1 to C6), protocol (P-TAB through P-NEST), and exposure class. Click any row to open its full schema summary.",
  },
  {
    step: 4,
    route: "/datasets",
    title: "12-State Readiness vs. Scientific Freeze",
    guidance:
      "Compare the 235 technically executable groups (245/246 passing dry runs, 37/37 verified relational views) against the 47 batch-approved groups. No confirmatory run exists; exploratory evaluations are listed under Exploratory Program.",
  },
  {
    step: 5,
    route: "/simulator",
    title: "Interactive ETL Fault Injection Simulator",
    guidance:
      "Switch fault classes, severity (0.5x to 4x), and contamination threshold on deterministic batches to observe why rules, deduplication, Z-score, and multivariate models specialize.",
  },
  {
    step: 6,
    route: "/experiments",
    title: "Protocol Contracts and Coupled Pilot Capacity",
    guidance:
      "Inspect the 85/88 technical vs. 0/88 approved for confirmatory use in the detector-unit applicability matrix and toggle Options A, B, and C in the coupled pilot capacity calculator (DE = 1.3).",
  },
  {
    step: 7,
    route: "/observability",
    title: "Live Containerized OpenTelemetry and Grafana 13.3.2",
    guidance:
      "Review all 11 live Docker E2E checks, zoom into the 3 genuine Grafana 13.3.2 dashboard renders, and filter the 11 operational failure runbooks.",
  },
  {
    step: 8,
    route: "/aiops",
    title: "Leak-Audited Corpus v2 and Local TF-IDF NLP",
    guidance:
      "Inspect the 960-episode synthetic Corpus v2 (0 findings across 8 leakage classes) and observe how classical local TF-IDF drops from 0.6946 on seen templates to 0.1989 on unseen text.",
  },
  {
    step: 9,
    route: "/aiops",
    title: "Five-Way Multimodal Fusion Trade-Offs",
    guidance:
      "Compare data_only, logs_only, metrics_traces, all_telemetry, and hybrid configurations: hybrid reaches 1.00 recall across all four domains on synthetic episodes while exposing 56.25 FAB/100.",
  },
  {
    step: 10,
    route: "/results",
    title: "Empirical 17-Detector Results and Practitioner Guide",
    guidance:
      "Explore the worked benchmark tables, 4-panel native PR curves, Cividis per-type recall heatmap, and interactive fault-to-control practitioner recommender.",
  },
  {
    step: 11,
    route: "/publications",
    title: "Verification Pyramid, Paper PDF, and Slide Deck",
    guidance:
      "Review the reconstructed paper, launch the HTML defense presentation, copy BibTeX, and verify claim-to-evidence lineage.",
  },
];

const NAV_ITEMS = [
  { to: "/", label: "Overview" },
  { to: "/architecture", label: "Architecture" },
  { to: "/datasets", label: "Dataset Groups" },
  { to: "/simulator", label: "Fault Simulator" },
  { to: "/experiments", label: "Protocols & Pilot" },
  { to: "/observability", label: "Observability" },
  { to: "/aiops", label: "AIOps Lab" },
  { to: "/program", label: "Exploratory Program" },
  { to: "/studies", label: "Exploratory Studies" },
  { to: "/results", label: "Results" },
  { to: "/reproducibility", label: "Verification" },
  { to: "/publications", label: "Paper & Slides" },
];

export function Layout({
  children,
  scientificFingerprint,
}: {
  children: React.ReactNode;
  scientificFingerprint: string;
}) {
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    const cur = document.documentElement.dataset.theme;
    return cur === "dark" ? "dark" : "light";
  });
  const [menuOpen, setMenuOpen] = useState(false);
  const [tourOpen, setTourOpen] = useState(false);
  const [tourIndex, setTourIndex] = useState(0);
  const navigate = useNavigate();
  const location = useLocation();

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try {
      localStorage.setItem("etl-theme", theme);
    } catch {
      // Ignore storage failures in restricted contexts
    }
  }, [theme]);

  useEffect(() => {
    setMenuOpen(false);
  }, [location.pathname]);

  const toggleTheme = () => setTheme((prev) => (prev === "light" ? "dark" : "light"));

  const goTour = (nextIdx: number) => {
    const clamped = Math.max(0, Math.min(WALKTHROUGH_STEPS.length - 1, nextIdx));
    setTourIndex(clamped);
    const target = WALKTHROUGH_STEPS[clamped].route;
    if (location.pathname !== target) {
      navigate(target);
    }
  };

  const openTour = () => {
    setTourOpen(true);
    goTour(0);
  };

  const currentStep = WALKTHROUGH_STEPS[tourIndex];

  return (
    <div className="shell">
      <a className="skip-link" href="#main-content">
        Skip to main content
      </a>

      <header className="topbar">
        <div className="topbar-inner">
          <NavLink className="brand" to="/">
            <span className="brand-mark">ESILV Thesis</span>
            <span className="brand-title">ETL Anomaly Benchmark</span>
          </NavLink>

          <div className="topbar-actions">
            <button
              type="button"
              className={`btn btn-sm ${tourOpen ? "active-tab" : ""}`}
              onClick={() => (tourOpen ? setTourOpen(false) : openTour())}
              aria-expanded={tourOpen}
            >
              {tourOpen ? "Close Walkthrough" : "Guided Walkthrough (11)"}
            </button>
            <button
              type="button"
              className="btn btn-sm"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === "light" ? "dark" : "light"} mode`}
            >
              {theme === "light" ? "Dark Mode" : "Light Mode"}
            </button>
            <button
              type="button"
              className="btn btn-sm mobile-menu-btn"
              onClick={() => setMenuOpen((o) => !o)}
              aria-expanded={menuOpen}
              aria-controls="primary-nav"
            >
              {menuOpen ? "Close Menu" : "Menu"}
            </button>
          </div>
        </div>

        <nav className="nav-rail" aria-label="Primary navigation">
          <div id="primary-nav" className={`nav-rail-inner ${menuOpen ? "open" : ""}`}>
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === "/"}
                className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
              >
                {item.label}
              </NavLink>
            ))}
          </div>
        </nav>
      </header>

      {tourOpen && (
        <aside className="walkthrough-bar" aria-label="Guided 11-step thesis walkthrough">
          <div className="walkthrough-inner">
            <div>
              <div className="walkthrough-kicker">
                Guided Walkthrough: Step {currentStep.step} of {WALKTHROUGH_STEPS.length} (
                {currentStep.route})
              </div>
              <div className="walkthrough-title">{currentStep.title}</div>
              <p className="walkthrough-text">{currentStep.guidance}</p>
            </div>
            <div className="walkthrough-controls">
              <button
                type="button"
                className="btn btn-sm"
                disabled={tourIndex === 0}
                onClick={() => goTour(tourIndex - 1)}
              >
                Previous
              </button>
              <button
                type="button"
                className="btn btn-sm btn-primary"
                disabled={tourIndex === WALKTHROUGH_STEPS.length - 1}
                onClick={() => goTour(tourIndex + 1)}
              >
                Next Step
              </button>
              <button type="button" className="btn btn-sm" onClick={() => setTourOpen(false)}>
                Dismiss
              </button>
            </div>
          </div>
        </aside>
      )}

      <main id="main-content" className="main">
        {children}
      </main>

      <footer className="footer">
        <div className="footer-inner">
          <div>
            <strong>ETL Anomaly Benchmark</strong> | Theo Bigand, ESILV M2 Data &amp; AI | Static
            explorer synchronized with committed repository evidence
          </div>
          <div className="mono-inline">
            SCIENTIFIC_FINGERPRINT: {scientificFingerprint.slice(0, 12)}...
            {scientificFingerprint.slice(-6)} |{" "}
            <a
              href="https://github.com/theobigand/etl-anomaly-benchmark"
              target="_blank"
              rel="noreferrer"
            >
              GitHub Repository
            </a>
          </div>
        </div>
      </footer>
    </div>
  );
}
