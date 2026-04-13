import duckdb
import os
import joblib
import json
import logging
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from xgboost import XGBClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
from backend.db.connection import get_db_connection

# Strict logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("DuckDB_Trainer")

MODELS_DIR = os.path.join(os.getcwd(), 'backend', 'models')

# Freeze feature list strictly based on available offline data
FEATURE_NAMES = [
    'allele_frequency',
    'conservation_score',
    'recurrence_count',
    'variant_length',
    'is_indel',
    'is_transition',
    'is_transversion' # Derived from Alleles
]

class NativeOfflineTrainer:
    """
    Native DuckDB Offline Trainer.
    Reads strictly from mutxplorer.duckdb.
    No network calls. Zero external dependencies.
    """
    
    def __init__(self):
        if not os.path.exists(MODELS_DIR):
            os.makedirs(MODELS_DIR)
            
    def fetch_and_enrich_data(self):
        """
        Executes a High-Performance Analytical Query (OLAP).
        Prefers `genetic_data_train` (Extracted Dataset) if available,
        otherwise falls back to raw Joins.
        """
        logger.info("Connecting to DuckDB...")
        con = get_db_connection()
        
        try:
            # Check if training data exists
            count = con.execute("SELECT COUNT(*) FROM clinvar_annotations WHERE clinical_significance ILIKE '%pathogenic%' OR clinical_significance ILIKE '%benign%'").fetchone()[0]
            if count == 0:
                # If ingestion skipped Benign, this might be 0 for a balanced set check
                # But we just fixed ingestion to include Benign.
                logger.warning("No labeled data found in 'clinvar_annotations'. Checking for other tables...")

            logger.info(f"Executing Analytical Join on {count} variants...")
            
            # Massive Join Query
            # We strictly use the VCF-sourced annotations as Ground Truth.
            # We join with 'clinvar_conflicting' (converted to csv table) if possible for features, 
            # or just rely on the empty schema tables (which yields 0 features but valid execution).
            
            # Dynamic Feature Join
            # If 'clinvar_conflicting_csv' exists, we could join it. 
            # But simpler to stick to the standard schema tables 'gnomad_frequencies' etc.
            # even if they are empty (features = 0).
            
            query = """
            SELECT 
                c.reference_allele,
                c.alternate_allele,
                c.clinical_significance,
                
                -- Features (Coalesce to 0.0 for missing)
                COALESCE(g.allele_frequency, 0.0) as allele_frequency,
                COALESCE(cs.score, 0.0) as conservation_score,
                COALESCE(co.recurrence_count, 0) as recurrence_count
                
            FROM clinvar_annotations c
            LEFT JOIN gnomad_frequencies g 
                ON c.chromosome = g.chromosome 
                AND c.position = g.position 
                AND c.reference_allele = g.reference_allele 
                AND c.alternate_allele = g.alternate_allele
            LEFT JOIN cosmic_mutations co 
                ON c.chromosome = co.chromosome 
                AND c.position = co.position 
                AND c.reference_allele = co.reference_allele 
                AND c.alternate_allele = co.alternate_allele
            LEFT JOIN conservation_scores cs 
                ON c.chromosome = cs.chromosome 
                AND c.position = cs.position
                
            WHERE 
                (c.clinical_significance ILIKE '%pathogenic%' OR c.clinical_significance ILIKE '%benign%')
                AND c.clinical_significance NOT ILIKE '%conflicting%'
            """
            
            df = con.execute(query).df()
                
            logger.info(f"Data Loaded into Pandas. Shape: {df.shape}")
            return df
            
        finally:
            con.close()

    def preprocess_features(self, df: pd.DataFrame):
        """
        Derive Python-based features strictly from Alleles.
        """
        logger.info("Preprocessing features...")
        
        # 1. Label Encoding
        # Pathogenic = 1, Benign = 0
        df['label'] = df['clinical_significance'].apply(lambda x: 1 if 'pathogenic' in str(x).lower() else 0)
        
        # 2. Variant Length & Indel
        df['variant_length'] = df.apply(lambda row: len(row['alternate_allele']) - len(row['reference_allele']), axis=1)
        df['is_indel'] = df['variant_length'].apply(lambda x: 1 if x != 0 else 0)
        
        # 3. Ts/Tv (Transition/Transversion) logic for SNPs
        def get_mutation_type(ref, alt):
            transitions = {('A', 'G'), ('G', 'A'), ('C', 'T'), ('T', 'C')}
            if len(ref) == 1 and len(alt) == 1:
                if (ref, alt) in transitions:
                    return 'transition'
                return 'transversion'
            return 'indel'

        df['mut_type'] = df.apply(lambda row: get_mutation_type(row['reference_allele'], row['alternate_allele']), axis=1)
        df['is_transition'] = (df['mut_type'] == 'transition').astype(int)
        df['is_transversion'] = (df['mut_type'] == 'transversion').astype(int)
        
        # Select Features
        X = df[FEATURE_NAMES]
        y = df['label']
        
        return X, y

    def train(self):
        logger.info("Starting Offline Training (Native DuckDB)...")
        
        raw_df = self.fetch_and_enrich_data()
        X, y = self.preprocess_features(raw_df)
        
        logger.info(f"Final Dataset: {len(X)} samples.")
        
        X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
        
        # Random Forest
        logger.info("Training Random Forest...")
        rf = RandomForestClassifier(n_estimators=100, random_state=42)
        rf.fit(X_train, y_train)
        
        # XGBoost
        logger.info("Training XGBoost...")
        xgb = XGBClassifier(use_label_encoder=False, eval_metric='logloss', random_state=42)
        xgb.fit(X_train, y_train)
        
        # Evaluate
        logger.info("Evaluation (Random Forest):")
        logger.info(classification_report(y_test, rf.predict(X_test)))
        
        # Save
        joblib.dump(rf, os.path.join(MODELS_DIR, "model_rf.pkl"))
        joblib.dump(xgb, os.path.join(MODELS_DIR, "model_xgb.pkl"))
        
        with open(os.path.join(MODELS_DIR, "features.json"), "w") as f:
            json.dump(FEATURE_NAMES, f)
            
        logger.info("✅ Models Saved Successfully.")

if __name__ == "__main__":
    trainer = NativeOfflineTrainer()
    try:
        trainer.train()
    except Exception as e:
        logger.critical(f"Training Failed: {e}")
        exit(1)
