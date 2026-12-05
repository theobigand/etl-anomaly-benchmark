import type { SiteBundle } from "../types";

export function assetUrl(relPath: string): string {
  const base = import.meta.env.BASE_URL || "/";
  const cleanBase = base.endsWith("/") ? base : `${base}/`;
  const cleanRel = relPath.startsWith("/") ? relPath.slice(1) : relPath;
  return `${cleanBase}${cleanRel}`;
}

async function fetchJson<T>(relPath: string): Promise<T> {
  const res = await fetch(assetUrl(relPath));
  if (!res.ok) {
    throw new Error(`Failed to load ${relPath}: HTTP ${res.status}`);
  }
  return (await res.json()) as T;
}

export async function loadSiteBundle(): Promise<SiteBundle> {
  const [facts, datasets, architecture, technologies, benchmark, observability, aiops, program] =
    await Promise.all([
      fetchJson<SiteBundle["facts"]>("data/facts.json"),
      fetchJson<SiteBundle["datasets"]>("data/datasets.json"),
      fetchJson<SiteBundle["architecture"]>("data/architecture.json"),
      fetchJson<SiteBundle["technologies"]>("data/technologies.json"),
      fetchJson<SiteBundle["benchmark"]>("data/benchmark_results.json"),
      fetchJson<SiteBundle["observability"]>("data/observability_lab.json"),
      fetchJson<SiteBundle["aiops"]>("data/aiops_lab.json"),
      fetchJson<SiteBundle["program"]>("data/exploratory_program.json"),
    ]);
  return { facts, datasets, architecture, technologies, benchmark, observability, aiops, program };
}
