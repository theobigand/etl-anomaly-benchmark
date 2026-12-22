import { readFileSync, readdirSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it } from "vitest";
import { App } from "../App";
import { evaluatePilotCapacity } from "../lib/capacity";
import { runBatchSimulation } from "../lib/simulator";
import type { SiteBundle } from "../types";

const SITE_ROOT = resolve(process.cwd());
const DATA_DIR = join(SITE_ROOT, "public", "data");

function loadCommittedBundle(): SiteBundle {
  const read = <T,>(name: string): T =>
    JSON.parse(readFileSync(join(DATA_DIR, name), "utf-8")) as T;
  return {
    facts: read("facts.json"),
    datasets: read("datasets.json"),
    architecture: read("architecture.json"),
    technologies: read("technologies.json"),
    benchmark: read("benchmark_results.json"),
    observability: read("observability_lab.json"),
    aiops: read("aiops_lab.json"),
    program: read("exploratory_program.json"),
  };
}

const BUNDLE = loadCommittedBundle();

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <App initialBundle={BUNDLE} />
    </MemoryRouter>,
  );
}

afterEach(() => {
  cleanup();
});

describe("Interactive Thesis Explorer routes", () => {
  const routes: Array<[string, RegExp]> = [
    ["/", /Controlled Batch-Level and Protocol-Aware/i],
    ["/architecture", /Dual-Plane Architecture, Technology Stack, and ADRs/i],
    ["/datasets", /Corpus Utilization, 12-State Readiness, and 235-Group Explorer/i],
    ["/simulator", /ETL Batch Fault Injection and Detector Family Simulator/i],
    ["/experiments", /Protocol Contracts \(P-TAB to P-NEST\) and Coupled Pilot Capacity/i],
    ["/observability", /Observability Lab, Live Grafana 13\.3\.2 Renders, and 11 Runbooks/i],
    ["/aiops", /Operational NLP Template Shift and Five-Way Multimodal Fusion/i],
    ["/program", /Group Coverage and Recurrence Between the First and Third Exploratory Studies/i],
    ["/studies", /Protocols, Arms, Contrasts, Costs and Failures of the Exploratory Studies/i],
    ["/results", /Empirical Benchmark Tables, PR Curves, Per-Type Matrix, and Decision Guide/i],
    ["/reproducibility", /Verification Pyramid, Mutation Governance, and Cryptographic Fingerprints/i],
    ["/publications", /Academic Paper, Defense Presentation, and Provenance Matrix/i],
  ];

  for (const [route, heading] of routes) {
    it(`renders ${route} cleanly`, () => {
      renderAt(route);
      expect(screen.getByRole("heading", { level: 1, name: heading })).toBeInTheDocument();
    });
  }
});

describe("Interactive controls and domain logic", () => {
  it("filters the 235-group registry by search and protocol", () => {
    renderAt("/datasets");
    expect(screen.getByText(/235 of 235 groups/i)).toBeInTheDocument();
    const search = screen.getByLabelText(/Search group, cluster, domain, or source/i);
    fireEvent.change(search, { target: { value: "openalex" } });
    expect(screen.getByText(/1 of 235 groups/i)).toBeInTheDocument();
    fireEvent.change(search, { target: { value: "" } });
    fireEvent.change(screen.getByLabelText(/^Protocol$/i), { target: { value: "P-REL" } });
    expect(screen.getByText(/36 of 235 groups/i)).toBeInTheDocument();
  });

  it("produces deterministic fault-specific detector specialization in the simulator", () => {
    const missing = runBatchSimulation({
      schema: "customers",
      seed: 42,
      fault: "missing",
      severity: 1.0,
      contamination: 0.1,
    });
    const ruleEv = missing.evaluations.find((e) => e.family === "Declarative rules")!;
    expect(ruleEv.recall).toBe(1.0);

    const dup = runBatchSimulation({
      schema: "customers",
      seed: 42,
      fault: "duplicate",
      severity: 1.0,
      contamination: 0.1,
    });
    const dedupEv = dup.evaluations.find((e) => e.family === "Transform stage")!;
    expect(dedupEv.recall).toBe(1.0);
  });

  it("matches reconciled coupled pilot capacity arithmetic for Options A, B, and C", () => {
    const optA = evaluatePilotCapacity({
      pilotSize: 24,
      excludeAllExposed: true,
      comparisonsK: 1,
      designEffect: 1.3,
    });
    expect(optA).toMatchObject({ holdoutAvailable: 95, requiredClusters: 84, margin: 11, feasible: true });

    const strictK3 = evaluatePilotCapacity({
      pilotSize: 24,
      excludeAllExposed: true,
      comparisonsK: 3,
      designEffect: 1.3,
    });
    expect(strictK3).toMatchObject({ holdoutAvailable: 95, requiredClusters: 111, margin: -16, feasible: false });

    const optC = evaluatePilotCapacity({
      pilotSize: 24,
      excludeAllExposed: false,
      comparisonsK: 3,
      designEffect: 1.3,
    });
    expect(optC).toMatchObject({ holdoutAvailable: 119, requiredClusters: 111, margin: 8, feasible: true });
  });

  it("advances the 11-step Guided Walkthrough and toggles light/dark theme", () => {
    renderAt("/");
    fireEvent.click(screen.getByRole("button", { name: /Guided Walkthrough \(11\)/i }));
    expect(screen.getByText(/Step 1 of 11/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /Next Step/i }));
    expect(screen.getByText(/Step 2 of 11/i)).toBeInTheDocument();

    const themeBtn = screen.getByRole("button", { name: /Switch to dark mode/i });
    fireEvent.click(themeBtn);
    expect(document.documentElement.dataset.theme).toBe("dark");
  });

  it("contains zero em dashes and zero badge pills across authored site sources", () => {
    const files: string[] = [join(SITE_ROOT, "index.html")];
    const walk = (dir: string) => {
      for (const entry of readdirSync(dir)) {
        const full = join(dir, entry);
        if (statSync(full).isDirectory()) {
          if (entry !== "__tests__") walk(full);
        } else if (/\.(ts|tsx|css)$/.test(entry)) {
          files.push(full);
        }
      }
    };
    walk(join(SITE_ROOT, "src"));
    for (const file of files) {
      const text = readFileSync(file, "utf-8");
      expect(text, `em dash in ${file}`).not.toContain("\u2014");
      expect(text, `badge pill in ${file}`).not.toContain(".badge");
    }
  });
});
