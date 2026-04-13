export type ClinicalSignificance =
  | 'pathogenic'
  | 'likely_pathogenic'
  | 'benign'
  | 'likely_benign'
  | 'uncertain_significance'
  | 'conflicting';

export interface Mutation {
  id: string;
  chromosome: string;
  position: number;
  refAllele: string;
  altAllele: string;
  gene: string;
  proteinChange?: string;
  clinicalSignificance: ClinicalSignificance;
  predictionScore: number;
  frequency?: number;
}

export interface ShapValue {
  feature: string;
  value: number;
  contribution: number;
  description: string;
}

export interface AnalysisResult {
  id?: string;
  gene: string;
  mutations: Mutation[];
  shapValues: ShapValue[];
  aiSummary: string;
  predictionConfidence: number;
  timestamp: string | Date;
  hotspots: HotspotRegion[];
  noData?: boolean;
  noDataMessage?: string;
}

export interface HotspotRegion {
  start: number;
  end: number;
  mutationCount: number;
  significance: 'high' | 'medium' | 'low';
}

export interface GeneInfo {
  symbol: string;
  name: string;
  chromosome: string;
  start: number;
  end: number;
  strand: '+' | '-';
  description: string;
  ensemblId: string;
}

export interface VcfVariant {
  chromosome: string;
  position: number;
  id: string;
  ref: string;
  alt: string;
  quality: number;
  filter: string;
  info: Record<string, string>;
}
