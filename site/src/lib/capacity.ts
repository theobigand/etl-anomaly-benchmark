export interface CapacityInput {
  pilotSize: 16 | 24 | 32;
  excludeAllExposed: boolean;
  comparisonsK: 1 | 3;
  designEffect: 1.0 | 1.3;
}

export interface CapacityResult {
  holdoutAvailable: number;
  requiredClusters: number;
  margin: number;
  feasible: boolean;
  planningRatio: number;
  matchedOption: string;
}

// Reconciled exact counts from docs/roadmap/OWNER_DECISIONS.md Section 1a & verification/reviewer_package_153.md
const HOLDOUT_TABLE: Record<16 | 24 | 32, { strict57: number; exclude5: number; r: number }> = {
  16: { strict57: 103, exclude5: 127, r: 1.55 },
  24: { strict57: 95, exclude5: 119, r: 1.4 },
  32: { strict57: 87, exclude5: 111, r: 1.33 },
};

const REQUIRED_DE13: Record<16 | 24 | 32, Record<1 | 3, number>> = {
  16: { 1: 102, 3: 136 },
  24: { 1: 84, 3: 111 },
  32: { 1: 76, 3: 101 },
};

const REQUIRED_DE10: Record<16 | 24 | 32, Record<1 | 3, number>> = {
  16: { 1: 78, 3: 105 },
  24: { 1: 64, 3: 85 },
  32: { 1: 58, 3: 78 },
};

export function evaluatePilotCapacity(input: CapacityInput): CapacityResult {
  const row = HOLDOUT_TABLE[input.pilotSize];
  const holdoutAvailable = input.excludeAllExposed ? row.strict57 : row.exclude5;
  const requiredClusters =
    input.designEffect === 1.3
      ? REQUIRED_DE13[input.pilotSize][input.comparisonsK]
      : REQUIRED_DE10[input.pilotSize][input.comparisonsK];
  const margin = holdoutAvailable - requiredClusters;
  let matchedOption = "Custom combination";
  if (input.pilotSize === 24 && input.excludeAllExposed && input.comparisonsK === 1) {
    matchedOption = "Option A (Recommended strict hygiene)";
  } else if (input.pilotSize === 16 && input.excludeAllExposed && input.comparisonsK === 1) {
    matchedOption = "Option B (Max strict holdout)";
  } else if (input.pilotSize === 24 && !input.excludeAllExposed && input.comparisonsK === 3) {
    matchedOption = "Option C (3-contrast stratified sensitivity)";
  }
  return {
    holdoutAvailable,
    requiredClusters,
    margin,
    feasible: margin >= 0,
    planningRatio: row.r,
    matchedOption,
  };
}
