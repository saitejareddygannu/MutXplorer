"""
Feature Engineering Module (Adapter)
Wraps the backend.ml.feature_extractor.FeatureExtractor for compatibility with main.py
"""

import logging
import pandas as pd
from typing import List, Dict, Any
from backend.ml.feature_extractor import FeatureExtractor

logger = logging.getLogger(__name__)

class FeatureEngineer:
    """
    Adapter class for feature extraction using the new Native DuckDB Extractor.
    """
    
    def __init__(self):
        self.extractor = FeatureExtractor()

    def extract_features(self, mutations: List[Dict], gene_info: Dict[str, Any]) -> pd.DataFrame:
        """
        Extracts features for a list of mutations using the new FeatureExtractor.
        Ignores gene_info as features are variant-intrinsic or DB-looked-up.
        """
        features_list = []
        
        for mut in mutations:
            chrom = mut.get('chromosome')
            pos = mut.get('position')
            ref = mut.get('reference_allele')
            alt = mut.get('alternate_allele')
            
            if chrom and pos and ref and alt:
                # Returns 1-row DataFrame
                df_row = self.extractor.extract(chrom, pos, ref, alt)
                features_list.append(df_row)
                
        if not features_list:
            logger.warning("No features extracted.")
            return pd.DataFrame()
            
        # Concatenate all rows
        final_df = pd.concat(features_list, ignore_index=True)
        return final_df