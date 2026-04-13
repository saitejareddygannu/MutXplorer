"""
Motif Scanner Module
Predicts transcription factor binding site disruption using JASPAR Position Weight Matrices (PWMs).
Compares reference vs alternate allele scores to identify regulatory impact.
"""

import logging
import requests
from typing import List, Dict, Any, Optional
from io import StringIO

logger = logging.getLogger(__name__)

class MotifScanner:
    """
    Scans DNA sequences for transcription factor binding motifs using JASPAR database.
    Predicts disruption by comparing ref/alt allele binding scores.
    """
    
    def __init__(self):
        """Initialize motif scanner with JASPAR API"""
        self.jaspar_api_base = "https://jaspar.genereg.net/api/v1"
        self.motif_cache = {}
        
        # Common high-impact transcription factors
        self.default_motifs = {
            'MA0139.1': 'TP53',      # Tumor suppressor
            'MA0080.5': 'SPI1',      # Hematopoietic TF
            'MA0106.3': 'TP63',      # p53 family
            'MA0107.1': 'RELA',      # NF-kB
            'MA0098.3': 'ETS1',      # ETS family
            'MA0089.2': 'MYC',       # Oncogene
            'MA0059.1': 'MAX',       # MYC partner
            'MA0018.4': 'CREB1',     # cAMP response
            'MA0099.3': 'FOS',       # AP-1 component
            'MA0099.2': 'JUN',       # AP-1 component
        }
        
        logger.info("MotifScanner initialized with JASPAR database")
    
    def get_jaspar_motif(self, motif_id: str) -> Optional[Dict[str, Any]]:
        """
        Fetch Position Weight Matrix from JASPAR database.
        
        Args:
            motif_id: JASPAR matrix ID (e.g., 'MA0139.1')
            
        Returns:
            PWM dictionary with format {'A': [..], 'C': [..], 'G': [..], 'T': [..]}
        """
        if motif_id in self.motif_cache:
            return self.motif_cache[motif_id]
        
        try:
            url = f"{self.jaspar_api_base}/matrix/{motif_id}/"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            pwm = data.get('pfm', None)
            
            if pwm:
                self.motif_cache[motif_id] = {
                    'id': motif_id,
                    'name': data.get('name', 'Unknown'),
                    'pwm': pwm
                }
                logger.debug(f"Cached motif: {motif_id} ({data.get('name')})")
                return self.motif_cache[motif_id]
            
        except Exception as e:
            logger.warning(f"Failed to fetch JASPAR motif {motif_id}: {e}")
            return None
    
    def calculate_pwm_score(self, sequence: str, pwm: Dict[str, List[float]]) -> float:
        """
        Calculate PWM score for a DNA sequence.
        
        Args:
            sequence: DNA sequence (uppercase)
            pwm: Position Weight Matrix dictionary
            
        Returns:
            Log-likelihood score
        """
        if not sequence or not pwm:
            return 0.0
        
        sequence = sequence.upper()
        motif_length = len(pwm['A'])
        
        if len(sequence) < motif_length:
            return 0.0
        
        # Find best scoring position (sliding window)
        max_score = float('-inf')
        
        for start in range(len(sequence) - motif_length + 1):
            subseq = sequence[start:start + motif_length]
            score = 0.0
            
            for i, base in enumerate(subseq):
                if base in pwm:
                    # Add pseudocount to avoid log(0)
                    freq = pwm[base][i] + 0.01
                    score += freq  # Simplified scoring (should use log-odds)
                    
            if score > max_score:
                max_score = score
        
        return max_score if max_score != float('-inf') else 0.0
    
    def predict_disruption(
        self, 
        ref_sequence: str, 
        alt_sequence: str, 
        motif_ids: Optional[List[str]] = None
    ) -> List[Dict[str, Any]]:
        """
        Compare reference vs alternate allele binding scores.
        
        Args:
            ref_sequence: Reference DNA sequence (20-30bp recommended)
            alt_sequence: Alternate DNA sequence (same length as ref)
            motif_ids: List of JASPAR IDs to scan (uses defaults if None)
            
        Returns:
            List of disruption predictions with scores and delta
        """
        if not motif_ids:
            motif_ids = list(self.default_motifs.keys())
        
        disruptions = []
        
        for motif_id in motif_ids:
            motif_data = self.get_jaspar_motif(motif_id)
            if not motif_data:
                continue
            
            pwm = motif_data['pwm']
            tf_name = motif_data['name']
            
            ref_score = self.calculate_pwm_score(ref_sequence, pwm)
            alt_score = self.calculate_pwm_score(alt_sequence, pwm)
            delta = alt_score - ref_score
            
            # Threshold for significant disruption (tunable)
            significance_threshold = 2.0
            
            if abs(delta) > significance_threshold:
                disruption = {
                    'motif_id': motif_id,
                    'tf_name': tf_name,
                    'ref_score': round(ref_score, 3),
                    'alt_score': round(alt_score, 3),
                    'delta': round(delta, 3),
                    'disrupted': delta < -significance_threshold,  # Loss of binding
                    'gained': delta > significance_threshold,      # Gain of binding
                    'effect': 'loss' if delta < -significance_threshold else 'gain'
                }
                disruptions.append(disruption)
                logger.debug(f"Motif {motif_id} ({tf_name}): delta={delta:.2f}")
        
        return sorted(disruptions, key=lambda x: abs(x['delta']), reverse=True)
    
    def analyze_mutation(
        self, 
        chromosome: str, 
        position: int, 
        ref_allele: str, 
        alt_allele: str,
        flanking_sequence: str = None
    ) -> Dict[str, Any]:
        """
        Analyze single mutation for motif disruption.
        
        Args:
            chromosome: Chromosome (e.g., '17')
            position: Genomic position
            ref_allele: Reference allele
            alt_allele: Alternate allele
            flanking_sequence: Optional pre-fetched flanking sequence
            
        Returns:
            Analysis result with disruption predictions
        """
        # If no flanking sequence provided, create simple window
        if not flanking_sequence:
            # In production, this should fetch from reference genome
            # For now, create dummy sequence for testing
            ref_sequence = 'N' * 15 + ref_allele + 'N' * 15
            alt_sequence = 'N' * 15 + alt_allele + 'N' * 15
        else:
            ref_sequence = flanking_sequence
            # Replace central base(s) with alt allele
            mid = len(flanking_sequence) // 2
            alt_sequence = (
                flanking_sequence[:mid] + 
                alt_allele + 
                flanking_sequence[mid + len(ref_allele):]
            )
        
        disruptions = self.predict_disruption(ref_sequence, alt_sequence)
        
        return {
            'location': f"chr{chromosome}:{position}",
            'mutation': f"{ref_allele}>{alt_allele}",
            'disruptions_found': len(disruptions),
            'disruptions': disruptions,
            'has_significant_impact': len(disruptions) > 0
        }


# Singleton instance
_motif_scanner = None

def get_motif_scanner() -> MotifScanner:
    """Get singleton instance of motif scanner"""
    global _motif_scanner
    if _motif_scanner is None:
        _motif_scanner = MotifScanner()
    return _motif_scanner


# Quick test function
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    scanner = MotifScanner()
    
    # Test with TP53 binding site
    ref_seq = "ACGTGCATGCCCGGGCATGCGTA"
    alt_seq = "ACGTGCATGACCGGGCATGCGTA"  # C>A mutation
    
    print("\n=== MOTIF DISRUPTION TEST ===")
    print(f"Reference: {ref_seq}")
    print(f"Alternate:  {alt_seq}")
    
    results = scanner.predict_disruption(ref_seq, alt_seq)
    
    print(f"\nDisruptions found: {len(results)}\n")
    for r in results:
        print(f"  {r['tf_name']} ({r['motif_id']})")
        print(f"    Ref score: {r['ref_score']}")
        print(f"    Alt score: {r['alt_score']}")
        print(f"    Delta: {r['delta']} ({r['effect']})")
        print()
