from typing import Dict, Any, Optional, List

class NonCodingFeatureExtractor:
    """
    Feature extraction for Non-Coding regions.
    Extracts GC content, k-mers, motifs, distance to feature.
    """
    
    def extract(self, mutation: Dict, vep_data: List[Dict], seq_context: str) -> Dict[str, Any]:
        features = {}
        
        # 1. Sequence Context Features
        features['gc_content'] = self._calculate_gc_content(seq_context)
        kmer_freq = self._calculate_kmer_frequency(seq_context, k=3)
        features.update({f'kmer_{k}': v for k, v in kmer_freq.items()})
        
        # 2. Regulatory Features from VEP
        features['in_enhancer'] = 0
        features['tfbs_disrupted'] = 0
        
        if vep_data:
            res = vep_data[0]
            regulatory_consequences = res.get('regulatory_feature_consequences', [])
            if regulatory_consequences:
                for rc in regulatory_consequences:
                    if 'enhancer' in rc.get('regulatory_feature_id', '').lower():
                        features['in_enhancer'] = 1
            
            motif_consequences = res.get('motif_feature_consequences', [])
            if motif_consequences:
                features['tfbs_disrupted'] = 1
                
        # 3. Motif Disruption (JASPAR/Scanner logic would be called here or injected)
        # For clean architecture, we'll keep the core extraction simple for now
        
        return features

    def _calculate_gc_content(self, sequence: str) -> float:
        if not sequence: return 0.0
        seq = sequence.upper()
        return (seq.count('G') + seq.count('C')) / len(seq)

    def _calculate_kmer_frequency(self, sequence: str, k: int) -> Dict[str, float]:
        if not sequence: return {}
        seq = sequence.upper()
        counts = {}
        total_kmers = len(seq) - k + 1
        if total_kmers <= 0: return {}
        for i in range(total_kmers):
            kmer = seq[i:i+k]
            counts[kmer] = counts.get(kmer, 0) + 1
        return {k: v / total_kmers for k, v in counts.items()}
