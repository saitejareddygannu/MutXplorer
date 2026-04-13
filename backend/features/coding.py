from typing import Dict, Any, Optional, List

class CodingFeatureExtractor:
    """
    Feature extraction for Coding regions.
    Extracts amino acid changes, sift/polyphen scores, domain info.
    """
    
    def extract(self, mutation: Dict, vep_data: List[Dict]) -> Dict[str, Any]:
        features = {}
        
        # Defaults
        features['is_synonymous'] = 0
        features['is_missense'] = 0
        features['is_nonsense'] = 0
        features['in_protein_domain'] = 0
        features['sift_score'] = 1.0 # default benign
        features['polyphen_score'] = 0.0 # default benign
        
        if not vep_data:
            return features

        res = vep_data[0]
        transcript_consequences = res.get('transcript_consequences', [])
        
        # Find the most relevant transcript
        for tc in transcript_consequences:
            conseq_terms = tc.get('consequence_terms', [])
            
            if 'synonymous_variant' in conseq_terms:
                features['is_synonymous'] = 1
            if 'missense_variant' in conseq_terms:
                features['is_missense'] = 1
            if 'stop_gained' in conseq_terms or 'stop_lost' in conseq_terms:
                features['is_nonsense'] = 1
            
            if 'domains' in tc:
                features['in_protein_domain'] = 1
            
            if 'sift_score' in tc:
                features['sift_score'] = tc['sift_score']
            if 'polyphen_score' in tc:
                features['polyphen_score'] = tc['polyphen_score']
                
            if features['is_missense'] or features['is_nonsense']:
                break
                
        return features
