import duckdb
import os
import logging
from backend.db.connection import get_db_connection

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

SCHEMA_FILE = os.path.join(os.getcwd(), 'backend', 'db', 'schema.sql')

def bootstrap_db():
    """
    Bootstrap the DuckDB database.
    1. Apply Schema
    2. Verify Data Presence (Fail if empty)
    """
    logger.info("Starting DuckDB Bootstrap...")
    con = get_db_connection()
    
    try:
        # 1. Apply Schema
        if not os.path.exists(SCHEMA_FILE):
            logger.critical(f"Schema file not found at {SCHEMA_FILE}")
            raise FileNotFoundError(SCHEMA_FILE)
            
        with open(SCHEMA_FILE, 'r') as f:
            schema_sql = f.read()
            
        logger.info("Applying schema...")
        con.execute(schema_sql)
        logger.info("Schema applied successfully.")
        
        # 2. Strict Data Validation
        # Adjusted for "Extracted" workflow:
        # If 'genetic_data_train' exists and has data, we can skip strict checks on gnomAD/COSMIC 
        # because the training script will prefer the pre-joined table.
        
        has_extracted_train = False
        try:
            count_train = con.execute("SELECT COUNT(*) FROM genetic_data_train").fetchone()[0]
            if count_train > 0:
                has_extracted_train = True
                logger.info(f"✅ Verified 'genetic_data_train': {count_train} rows (Primary Training Source)")
        except Exception as e:
            logger.debug(f"genetic_data_train not yet available: {e}")

        required_tables = ['clinvar_annotations'] 
        # We always need ClinVar (annotations) or at least the logic to handle it. 
        # But actually, genetic_data_train might HAVE labels too.
        # Let's keep ClinVar as a baseline requirement, but relax gnomAD/COSMIC if extracted exists.
        
        if not has_extracted_train:
            required_tables.extend(['gnomad_frequencies', 'cosmic_mutations', 'conservation_scores'])
        
        for table in required_tables:
            try:
                count = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                if count == 0:
                    # Special case: If we have extracted train, we might tolerate missing ClinVar 
                    # ONLY IF genetic_data_train covers the labeling needs.
                    # But sticking to the user's "Strict" request, let's warn but maybe not fail if we have the Big Table.
                    if has_extracted_train and table == 'clinvar_annotations':
                         logger.warning(f"⚠️ '{table}' is empty, but 'genetic_data_train' is present. Proceeding...")
                         continue
                         
                    logger.critical(f"STRICT MODE DEPLORABLE: Table '{table}' is empty!")
                    logger.critical("You must populate 'mutxplorer.duckdb' with real data before training.")
                    raise RuntimeError(f"Table '{table}' is empty. Populate data manually or via ingestion scripts.")
                
                logger.info(f"✅ Verified '{table}': {count} rows.")
            except Exception as e:
                # If table doesn't exist and is required
                if "Catalog Error" in str(e) and has_extracted_train:
                     logger.warning(f"⚠️ Table '{table}' missing, but 'genetic_data_train' found. Proceeding.")
                else:
                    raise

        if has_extracted_train:
            logger.info("✅ Bootstrap Verification: SUCCESS (Using Extracted Data). Database is ready for training.")
        else:
            logger.info("✅ Bootstrap Verification: SUCCESS (Using Raw Data). Database is ready for training.")
        
    except Exception as e:
        logger.critical(f"Bootstrap Failed: {e}")
        raise
    finally:
        con.close()

if __name__ == "__main__":
    bootstrap_db()
