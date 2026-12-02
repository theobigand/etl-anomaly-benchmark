export type SimSchema = "customers" | "transactions" | "sensors";
export type FaultKind =
  | "missing"
  | "duplicate"
  | "univariate"
  | "multivariate"
  | "drift"
  | "invalid";

export interface SimRow {
  rowId: number;
  entity: string;
  x1: number | null;
  x2: number | null;
  code: string;
  isFault: boolean;
  faultNote: string;
}

export interface DetectorEval {
  family: string;
  detector: string;
  recall: number;
  precision: number;
  cleanFpr: number;
  flaggedCount: number;
  verdict: string;
}

export interface SimulationOutput {
  rows: SimRow[];
  totalRows: number;
  faultRows: number;
  evaluations: DetectorEval[];
}

function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function gaussian(rng: () => number): number {
  const u1 = Math.max(1e-9, rng());
  const u2 = rng();
  return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
}

export function runBatchSimulation(params: {
  schema: SimSchema;
  seed: number;
  fault: FaultKind;
  severity: number;
  contamination: number;
}): SimulationOutput {
  const { schema, seed, fault, severity, contamination } = params;
  const rng = mulberry32(seed * 7919 + 42);
  const n = 120;
  const baseMean = schema === "customers" ? 50 : schema === "transactions" ? 120 : -70;
  const baseSd = schema === "customers" ? 10 : schema === "transactions" ? 25 : 4;
  const validCodes =
    schema === "customers"
      ? ["FR", "DE", "ES", "NL"]
      : schema === "transactions"
        ? ["POS", "WEB", "ATM"]
        : ["OK", "WARN"];

  const rows: SimRow[] = [];
  for (let i = 0; i < n; i++) {
    const z = gaussian(rng);
    const x1 = Number((baseMean + z * baseSd).toFixed(2));
    const x2 = Number((x1 * 0.85 + gaussian(rng) * baseSd * 0.25).toFixed(2));
    rows.push({
      rowId: i + 1,
      entity: `${schema.slice(0, 3).toUpperCase()}-${String(1000 + i)}`,
      x1,
      x2,
      code: validCodes[i % validCodes.length],
      isFault: false,
      faultNote: "nominal",
    });
  }

  // Inject 10 fault rows deterministically (positions near end for drift)
  const faultIdx =
    fault === "drift"
      ? Array.from({ length: 12 }, (_, k) => n - 12 + k)
      : [14, 27, 39, 52, 64, 77, 88, 96, 105, 113];

  for (const idx of faultIdx) {
    const row = rows[idx];
    row.isFault = true;
    if (fault === "missing") {
      row.x1 = null;
      row.faultNote = "null in required numeric field";
    } else if (fault === "duplicate") {
      const src = rows[Math.max(0, idx - 5)];
      row.entity = src.entity;
      row.x1 = src.x1;
      row.x2 = src.x2;
      row.code = src.code;
      row.faultNote = `exact duplicate of row ${src.rowId}`;
    } else if (fault === "univariate") {
      row.x1 = Number((baseMean + (5.5 * severity + 1.5) * baseSd).toFixed(2));
      row.faultNote = `single-column spike (${severity}x)`;
    } else if (fault === "multivariate") {
      row.x1 = Number((baseMean + 1.8 * severity * baseSd).toFixed(2));
      row.x2 = Number((baseMean - 2.1 * severity * baseSd).toFixed(2));
      row.faultNote = `broken x1/x2 correlation (${severity}x)`;
    } else if (fault === "drift") {
      row.x1 = Number((Number(row.x1) + 1.6 * severity * baseSd).toFixed(2));
      row.x2 = Number((Number(row.x2) + 1.4 * severity * baseSd).toFixed(2));
      row.faultNote = `recent batch mean shift (${severity}x)`;
    } else if (fault === "invalid") {
      row.code = "ZZ_INVALID";
      row.x1 = Number((-999 * severity).toFixed(2));
      row.faultNote = "invalid domain code + sentinel value";
    }
  }

  // Train-only reference stats from first 60 clean rows
  const ref = rows.slice(0, 60).filter((r) => !r.isFault && r.x1 !== null && r.x2 !== null);
  const mean1 = ref.reduce((acc, r) => acc + (r.x1 as number), 0) / ref.length;
  const mean2 = ref.reduce((acc, r) => acc + (r.x2 as number), 0) / ref.length;
  const sd1 = Math.sqrt(
    ref.reduce((acc, r) => acc + ((r.x1 as number) - mean1) ** 2, 0) / ref.length,
  );
  const sd2 = Math.sqrt(
    ref.reduce((acc, r) => acc + ((r.x2 as number) - mean2) ** 2, 0) / ref.length,
  );

  // Score each detector family
  const seenKey = new Map<string, number>();
  for (const r of rows) {
    const key = `${r.entity}|${r.x1}|${r.x2}|${r.code}`;
    seenKey.set(key, (seenKey.get(key) ?? 0) + 1);
  }

  const ruleFlags = rows.map((r) => r.x1 === null || !validCodes.includes(r.code));
  const dedupFlags = rows.map(
    (r) => (seenKey.get(`${r.entity}|${r.x1}|${r.x2}|${r.code}`) ?? 0) > 1,
  );
  const zThresh = Math.max(1.8, 3.2 - contamination * 4);
  const zFlags = rows.map((r) => {
    if (r.x1 === null || r.x2 === null) return false;
    return Math.abs(r.x1 - mean1) / sd1 > zThresh || Math.abs(r.x2 - mean2) / sd2 > zThresh;
  });

  // Residual-based joint multivariate score thresholded by contamination quantile
  const mvScores = rows.map((r) => {
    const v1 = r.x1 ?? mean1;
    const v2 = r.x2 ?? mean2;
    const z1 = (v1 - mean1) / sd1;
    const z2 = (v2 - mean2) / sd2;
    const corrResidual = Math.abs(z2 - 0.85 * z1) * 1.9;
    return Math.sqrt(z1 * z1 + z2 * z2) * 0.45 + corrResidual;
  });
  const sortedScores = [...mvScores].sort((a, b) => b - a);
  const cutIdx = Math.max(1, Math.min(n - 1, Math.round(n * contamination)));
  const mvCut = sortedScores[cutIdx - 1];
  const mvFlags = mvScores.map((s) => s >= mvCut);

  // Windowed drift monitor (trailing 12-row mean vs reference mean)
  const tail = rows.slice(n - 12).filter((r) => r.x1 !== null);
  const tailMean = tail.reduce((acc, r) => acc + (r.x1 as number), 0) / Math.max(1, tail.length);
  const driftTriggered = Math.abs(tailMean - mean1) / sd1 > 0.9;
  const driftFlags = rows.map((_, i) => driftTriggered && i >= n - 12);

  const summarize = (family: string, detector: string, flags: boolean[]): DetectorEval => {
    let tp = 0;
    let fp = 0;
    let fn = 0;
    let tn = 0;
    rows.forEach((r, idx) => {
      if (r.isFault && flags[idx]) tp++;
      else if (!r.isFault && flags[idx]) fp++;
      else if (r.isFault && !flags[idx]) fn++;
      else tn++;
    });
    const recall = tp + fn > 0 ? tp / (tp + fn) : 0;
    const precision = tp + fp > 0 ? tp / (tp + fp) : 0;
    const cleanFpr = fp + tn > 0 ? fp / (fp + tn) : 0;
    const verdict =
      recall >= 0.8 && cleanFpr <= 0.12
        ? "Primary owner"
        : recall >= 0.5
          ? "Partial coverage"
          : "Blind / weak";
    return {
      family,
      detector,
      recall,
      precision,
      cleanFpr,
      flaggedCount: tp + fp,
      verdict,
    };
  };

  return {
    rows,
    totalRows: n,
    faultRows: faultIdx.length,
    evaluations: [
      summarize("Declarative rules", "Great Expectations contract", ruleFlags),
      summarize("Transform stage", "Deterministic deduplication", dedupFlags),
      summarize("Statistical rule", "Z-score per-column fence", zFlags),
      summarize("Multivariate ML", "Joint residual / IF proxy", mvFlags),
      summarize("Windowed monitor", "Trailing batch KS/mean monitor", driftFlags),
    ],
  };
}
