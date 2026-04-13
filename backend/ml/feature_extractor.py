import duckdb
import pandas as pd
import logging
from backend.db.connection import get_db_connection

logger = logging.getLogger(__name__)

# Must match backend/models/features.json
FEATURE_NAMES = [
    "allele_frequency", 
    "conservation_score", 
    "recurrence_count", 
    "variant_length", 
    "is_indel", 
    "is_transition", 
    "is_transversion"
]

class FeatureExtractor:
    """
    Transforms a raw variant (Chrom, Pos, Ref, Alt) into the feature vector
    expected by the ML models.
    """
    
    def __init__(self):
        pass

    def _get_mutation_type_features(self, ref, alt):
        """
        Derives is_indel, is_transition, is_transversion.
        """
        length = len(alt) - len(ref)
        is_indel = 1 if length != 0 else 0
        
        is_transition = 0
        is_transversion = 0
        
        if not is_indel:
            transitions = {('A', 'G'), ('G', 'A'), ('C', 'T'), ('T', 'C')}
            if len(ref) == 1 and len(alt) == 1:
                if (ref, alt) in transitions:
                    is_transition = 1
                else:
                    is_transversion = 1
                    
        return length, is_indel, is_transition, is_transversion

    def _fetch_db_features(self, chrom, pos, ref, alt):
        """
        Queries DuckDB for gnomAD, COSMIC, and Conservation scores.
        """
        con = get_db_connection()
        try:
            # Prepare query for efficiency (Single lookup)
            # Using simple F-strings as we trust internal sanitized input or use params if supported
            # DuckDB python execute supports standard param binding
            
            # gnomAD
            q_gnomad = """
                SELECT allele_frequency 
                FROM gnomad_frequencies 
                WHERE chromosome=? AND position=? AND reference_allele=? AND alternate_allele=?
            """
            res_gnomad = con.execute(q_gnomad, [chrom, pos, ref, alt]).fetchone()
            af = res_gnomad[0] if res_gnomad else 0.0
            
            # COSMIC
            q_cosmic = """
                SELECT recurrence_count 
                FROM cosmic_mutations 
                WHERE chromosome=? AND position=? AND reference_allele=? AND alternate_allele=?
            """
            res_cosmic = con.execute(q_cosmic, [chrom, pos, ref, alt]).fetchone()
            recurrence = res_cosmic[0] if res_cosmic else 0
            
            # Conservation
            q_cons = """
                SELECT score 
                FROM conservation_scores 
                WHERE chromosome=? AND position=?
            """
            res_cons = con.execute(q_cons, [chrom, pos]).fetchone()
            cons = res_cons[0] if res_cons else 0.0
            
            return af, recurrence, cons
            
        except Exception as e:
            logger.error(f"Error fetching features for {chrom}:{pos} - {e}")
            return 0.0, 0, 0.0
        finally:
            con.close()

    def extract(self, chrom, pos, ref, alt):
        """
        Returns a pandas DataFrame (1 row) with columns matching FEATURE_NAMES.
        """
        # 1. Sequence Features
        v_len, is_indel, is_ts, is_tv = self._get_mutation_type_features(ref, alt)
        
        # 2. DB Features
        af, recur, cons = self._fetch_db_features(chrom, pos, ref, alt)
        
        # 3. Assemble
        data = {
            "allele_frequency": [float(af)],
            "conservation_score": [float(cons)],
            "recurrence_count": [int(recur)],
            "variant_length": [int(v_len)],
            "is_indel": [int(is_indel)],
            "is_transition": [int(is_ts)],
            "is_transversion": [int(is_tv)]
        }
        
        df = pd.DataFrame(data, columns=FEATURE_NAMES)
        return df
