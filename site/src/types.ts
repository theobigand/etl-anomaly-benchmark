export interface FactsPayload {
  scientific_freeze_active: boolean;
  fingerprints: {
    scientific: string;
    measurement: string;
  };
  readiness: {
    groups_acquired: number;
    clusters_total: number;
    participations_total: number;
    participations_dry_run_passed: number;
    participations_dry_run_total: number;
    groups_structurally_compatible: number;
    groups_technically_executable: number;
    groups_executable: number;
    groups_not_executable: number;
    groups_executed: number;
    groups_exploratory_evaluated: number;
    relational_views_verified: number;
    detector_cells_technical: number;
    detector_cells_total: number;
    detector_cells_approved: number;
    clusters_outcome_exposed: number;
    allocation_cohorts: Record<
      string,
      { clusters: number; groups: number; temporal_batch_overlap_groups: number }
    >;
  };
  fault_inventory: {
    operators: number;
    leaves: number;
    evaluated: number;
    incident_supported: number;
  };
  observability: {
    e2e_steps_verified: number;
    alerts_received: number;
    duckdb_100k_s: number;
    spark_100k_s: number;
    telemetry_overhead_1k_pct: number;
  };
  aiops_v2: {
    corpus_version: string;
    episodes_total: number;
    episodes: { train: number; val: number; test: number };
    nlp_word_logreg_macro_f1: number;
    nlp_seen_macro_f1: number;
    nlp_unseen_macro_f1: number;
    retrieval_mrr: number;
    retrieval_domain_mrr: number;
    fusion_test: Record<
      string,
      {
        recall: number;
        precision: number;
        f1: number;
        auprc: number;
        false_alert_burden_per_100: number;
        coverage: number;
      }
    >;
    fusion_domain_recall: Record<
      string,
      {
        silent_data_quality: number;
        infra_ops: number;
        transform_relational: number;
        complex_multi_stage: number;
      }
    >;
    reassessment: {
      pre_onset_prediction: {
        test_auprc: number;
        progressive_degradation_recall: number;
        sudden_fault_recall: number;
      };
      root_cause_abstention: {
        coverage: number;
        top1_precision_over_diagnosed: number;
        ambiguous_or_unknown_abstention_rate: number;
      };
    };
  };
  verification: {
    fast_tests: number;
    real_tests: number;
    faults: number;
    mutation_killed: number;
    mutation_total: number;
    mutation_survived: number;
    scientific_killed: number;
    scientific_total: number;
    focused_records_current: number;
    focused_records_total: number;
  };
}

export interface DatasetGroup {
  group_id: string;
  cluster_id: string;
  generating_system: string;
  curator: string;
  domain: string;
  schema_family: string;
  categories: string[];
  protocols: string[];
  modalities: string[];
  applicable_units: string[];
  natural_labels: boolean;
  label_origin: string[];
  outcome_exposed: boolean;
  exposure_class: string;
  unit_floor_met: boolean;
  allocation_role: string;
  eligible_strict_unexposed: boolean;
  technically_executable: boolean;
  scientifically_approved: boolean;
  executed: boolean;
  technical_blockers: string[];
  schema_summary: Record<string, unknown>;
}

export interface DatasetsPayload {
  summary: {
    groups_total: number;
    clusters_total: number;
    participations_total: number;
    participations_dry_run_passed: number;
    participations_dry_run_failed: number;
    groups_technically_executable: number;
    groups_scientifically_approved: number;
    groups_executed: number;
  };
  allocation_strategy: {
    policy?: Record<string, unknown>;
    cohorts: Record<
      string,
      { clusters: number; groups: number; temporal_batch_overlap_groups: number }
    >;
  };
  groups: DatasetGroup[];
}

export interface ArchitecturePayload {
  planes: Array<{
    id: string;
    name: string;
    boundary: string;
    nodes: Array<{ id: string; label: string; path: string }>;
  }>;
  edges: Array<{ from: string; to: string; label: string }>;
  adrs: Array<{
    id: string;
    slug: string;
    title: string;
    status: string;
    decision: string;
    source_path: string;
  }>;
}

export interface TechnologiesPayload {
  stack: Array<{ name: string; layer: string; adr: string; status: string; role: string }>;
  backend_benchmark: Array<{
    backend: string;
    rows: number;
    telemetry: string;
    median_wall_s: number;
    median_peak_rss_bytes: number;
    runs: number;
    failed: number;
  }>;
  telemetry_overhead: Record<
    string,
    {
      off: { median_wall_s: number; median_cpu_s: number; median_peak_memory_bytes: number };
      on: { median_wall_s: number; median_cpu_s: number; median_peak_memory_bytes: number };
      overhead_wall_s_percent: number;
      overhead_cpu_s_percent: number;
      overhead_peak_memory_bytes_percent: number;
    }
  >;
}

export interface BenchmarkResultsPayload {
  tables: Record<string, Array<Record<string, string>>>;
  recall_matrix: {
    order: string[];
    data: Record<string, Record<string, number>>;
  };
  pr_curves: {
    seed: number;
    datasets: Record<
      string,
      {
        base_rate: number;
        methods: Record<string, { ap: number; points: Array<[number, number]> }>;
      }
    >;
  };
  detector_applicability: {
    matrix: Array<{
      detector: string;
      family: string;
      kind: string;
      protocol: string;
      unit: string;
      representation: string;
      technical: string;
      scientific: string;
      status: string;
      note: string;
    }>;
  };
  pilot_capacity: {
    options: Array<{
      id: string;
      name: string;
      pilot_clusters: number;
      exposure_rule: string;
      holdout_floor_met: number;
      primary_comparisons_k: number;
      required_de_1_0: number;
      required_de_1_3: number;
      feasible_de_1_3: boolean;
      note: string;
    }>;
  };
}

export interface ObservabilityLabPayload {
  e2e_report: {
    date: string;
    scientific_freeze_active: boolean;
    synthetic_data_only: boolean;
    alerts_received: number;
    steps: Record<string, string>;
  };
  runbooks: Array<{ number: number; title: string; summary: string }>;
  screenshots: Array<{ id: string; title: string; file: string }>;
}

export interface AiopsLabPayload {
  nlp: {
    corpus_version: string;
    uses_llm_or_external_api: boolean;
    split_audit_findings: number;
    classification: {
      models: Record<string, { test: { macro_f1: number; accuracy?: number } }>;
      template_generalization: {
        seen_templates: { count: number; tfidf_word_logreg: { macro_f1: number; accuracy: number } };
        unseen_templates: {
          count: number;
          tfidf_word_logreg: { macro_f1: number; accuracy: number };
        };
      };
    };
    retrieval: Record<string, unknown>;
  };
  fusion: {
    corpus_version: string;
    leakage_findings: number;
    alert_budget_val_fpr: number;
    configurations: Record<string, unknown>;
    v2_reassessment: Record<string, unknown>;
  };
}

export interface ProgramRow {
  group: string;
  disposition: string;
  cluster: string;
  curator: string;
  domain: string;
  units: number;
}

export interface RecurrenceArm {
  arm: string;
  mean_old: number;
  mean_new: number;
  ci_old: [number, number];
  ci_new: [number, number];
  n_old: number;
  n_new: number;
  same_sign: boolean;
}

export interface BatchPilot {
  clusters: number;
  mean: number;
  mean_interval: [number, number];
  unexposed_clusters: number;
  unexposed_mean: number;
  sigma: number;
  sigma_interval: [number, number];
  required_at_estimate: number;
  required_at_upper: number;
  clusters_left: number;
  confirmatory_supported: boolean;
  false_alert_rate: Record<string, number>;
}

export interface StudyContrast {
  label: string;
  arm: string;
  mean: number;
  lo: number;
  hi: number;
  interval: string;
  n: number | null;
  reading: string | null;
}

export interface StudyDetectorRow {
  detector: string;
  median_seconds?: number;
  max_seconds?: number;
  median_rss_mb?: number | null;
  runs?: number;
  completed?: number;
  configurations_tried?: number | null;
  recall_by_arm?: Record<string, number>;
}

export interface StudyExecution {
  series: number;
  planned: number;
  attempts: number;
  completed: number;
  timed_out: number;
  stored_results: number;
  without_result: number;
}

export interface StudyEntry {
  key: string;
  title: string;
  evidence_class: string;
  status: string;
  question: string;
  registration: string;
  results: string | null;
  spec_sha256: string | null;
  design: { tables: number; arms: string[]; detectors: string[]; owner_seed: number | null };
  execution: StudyExecution | null;
  contrasts: StudyContrast[];
  value_label?: string;
  stored_runs?: number;
  per_detector: StudyDetectorRow[];
  limitations: string[];
}

export interface InventoryRow {
  detector: string;
  family: string;
  kind: string;
  applicability: Record<string, string>;
  executor_studies: string[];
  gaps: string[];
}

export interface ExploratoryProgramPayload {
  studies: StudyEntry[];
  inventory: {
    rows: InventoryRow[];
    gap_counts: Record<string, number>;
    other_roles: Record<string, number>;
  } | null;
  reconciliation: Record<string, Record<string, unknown>> | null;
  matrix: {
    groups: number;
    clusters: number;
    counts: Record<string, number>;
    clusters_by_disposition: Record<string, number>;
    rows: ProgramRow[];
  };
  e3_recurrence: RecurrenceArm[];
  other_sources_recurrence: RecurrenceArm[];
  batch_pilot: BatchPilot;
}

export interface SiteBundle {
  facts: FactsPayload;
  datasets: DatasetsPayload;
  architecture: ArchitecturePayload;
  technologies: TechnologiesPayload;
  benchmark: BenchmarkResultsPayload;
  observability: ObservabilityLabPayload;
  aiops: AiopsLabPayload;
  program: ExploratoryProgramPayload;
}
