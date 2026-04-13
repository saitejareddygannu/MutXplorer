import duckdb
import os
import logging
from backend.db.connection import get_db_connection

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("DuckDB_Ingest")

DATA_ROOT = os.path.join(os.getcwd(), 'data')

# Map filenames to Target Tables
FILE_MAPPING = {
    'combined_tidy_vcf.csv': 'clinvar_annotations', # Fallback/Alternative
    'genetic_data_train.csv': 'genetic_data_train',
    'genetic_data_test.csv': 'genetic_data_test', # Optional
    'clinvar_conflicting.csv': 'clinvar_conflicting',
    'GRCh38_latest_genomic_summary.csv': 'genomic_summary',
    'clinvar.vcf': 'clinvar_annotations',
    'clinvar.tsv': 'clinvar_annotations',
    'gnomad.csv': 'gnomad_frequencies',
    'cosmic.csv': 'cosmic_mutations',
    'conservation.bed': 'conservation_scores'
}

def find_files_recursive(root, target_filenames):
    """
    Recursively find files in root matching target_filenames.
    Returns dict: {filename: full_path}
    """
    found = {}
    for root_dir, dirs, files in os.walk(root):
        for file in files:
            if file in target_filenames:
                 # Prefer shallower paths? Or just take first found?
                 # Let's take the first found for now.
                 if file not in found:
                     found[file] = os.path.join(root_dir, file)
    return found

def ingest_data():
    logger.info("Starting Recursive Data Ingestion...")
    
    # 1. Find Files
    targets = list(FILE_MAPPING.keys())
    found_files = find_files_recursive(DATA_ROOT, targets)
    
    if not found_files:
        logger.critical(f"❌ No relevant data files found in {DATA_ROOT}")
        raise FileNotFoundError("No data found to migrate.")
    
    logger.info(f"Found {len(found_files)} datasets to migrate.")
    for f, p in found_files.items():
        logger.info(f" • {f} -> {p}")

    con = get_db_connection()
    
    try:
        # 2. Apply Schema (Reset)
        # DROP TABLES TO ENSURE CLEAN SCHEMA & correct defaults
        logger.info("Resetting Schema...")
        # Order matters! Drop dependents (Child) before parents (Main Key)
        strict_tables = [
            'analysis_history', # Depends on users
            'users',
            'clinvar_annotations', 
            'gnomad_frequencies', 
            'cosmic_mutations', 
            'conservation_scores', 
            'genes',
            'genetic_data_train', 
            'clinvar_conflicting', 
            'genomic_summary',
            'clinvar_conflicting_csv', # Auto-generated names
            'genetic_data_test_csv',
            'combined_tidy_vcf_csv',
            'grch38_latest_genomic_summary_csv'
        ]
        for t in strict_tables:
            # CASCADE ensures any lingering dependencies are also removed
            con.execute(f"DROP TABLE IF EXISTS {t} CASCADE")
            
        schema_path = os.path.join(os.getcwd(), 'backend', 'db', 'schema.sql')
        with open(schema_path, 'r') as f:
            con.execute(f.read())
        logger.info("Schema applied.")

        # 3. Ingest Loop
        for filename, filepath in found_files.items():
            table = FILE_MAPPING[filename]
            logger.info(f"Migrating {filename} into '{table}'...")
            
            try:
                # Specialized logic per file type
                if filename == 'clinvar.vcf':
                    # Raw VCF text parse (Native Text Mode)
                    # Extracts: chromosome, position, ref, alt, clinical_significance, gene_name
                    # gene_name is parsed from GENEINFO=GENE:ID in the INFO field (column7)
                     con.execute(f"""
                        INSERT INTO {table} (chromosome, position, reference_allele, alternate_allele, clinical_significance, gene_name)
                        SELECT 
                            column0, 
                            CAST(column1 AS INTEGER), 
                            column3, 
                            column4, 
                            CASE 
                                WHEN column7 ILIKE '%CLNSIG=Pathogenic%' OR column7 ILIKE '%CLNSIG=Likely_pathogenic%' THEN 'Pathogenic'
                                WHEN column7 ILIKE '%CLNSIG=Benign%' OR column7 ILIKE '%CLNSIG=Likely_benign%' THEN 'Benign'
                                ELSE 'Unknown'
                            END,
                            -- Extract gene name from GENEINFO=GENE:ID pattern in INFO field
                            CASE 
                                WHEN column7 LIKE '%GENEINFO=%' THEN
                                    SPLIT_PART(SPLIT_PART(SPLIT_PART(column7, 'GENEINFO=', 2), ';', 1), ':', 1)
                                ELSE NULL
                            END
                        FROM read_csv('{filepath}', delim='\t', comment='#', auto_detect=false, columns={{'column0': 'VARCHAR', 'column1': 'VARCHAR', 'column2': 'VARCHAR', 'column3': 'VARCHAR', 'column4': 'VARCHAR', 'column5': 'VARCHAR', 'column6': 'VARCHAR', 'column7': 'VARCHAR'}})
                        WHERE 
                            column7 ILIKE '%CLNSIG=Pathogenic%' OR column7 ILIKE '%CLNSIG=Likely_pathogenic%'
                            OR column7 ILIKE '%CLNSIG=Benign%' OR column7 ILIKE '%CLNSIG=Likely_benign%'
                    """)
                
                elif filename == 'combined_tidy_vcf.csv':
                     # Schema mismatch: combined_tidy_vcf uses CHROM/POS vs clinvar_annotations chromosome/position
                     # This will be auto-loaded as its own table by the generic loader below
                     logger.info(f"Skipping direct {table} mapping for {filename} (loaded as raw table below)")

                # Universal CSV/TSV Loader (Auto-Create Table if not exists, or Copy if matches)
                # To support "All data", we'll use DuckDB's native read_csv_auto directly into a table named after the file (sanitized).
                
                sanitized_name = filename.replace('.', '_').lower()
                # Special overrides
                if filename == 'genetic_data_train.csv': target_table = 'genetic_data_train'
                elif filename == 'clinvar.vcf': target_table = 'clinvar_annotations' # Handled above
                else: target_table = sanitized_name
                
                if filename != 'clinvar.vcf':
                    # Create/Replace table from CSV content
                    con.execute(f"CREATE OR REPLACE TABLE {target_table} AS SELECT * FROM read_csv_auto('{filepath}')")
                    logger.info(f"✅ Created/Loaded table '{target_table}' from {filename}")

            except Exception as e:
                logger.error(f"Failed to ingest {filename}: {e}")

        # Verification step
        tables = con.execute("SHOW TABLES").fetchall()
        logger.info(f"Total Tables in DB: {len(tables)}")

    except Exception as e:
        logger.critical(f"Ingestion Error: {e}")
        raise
    finally:
        con.close()

if __name__ == "__main__":
    ingest_data()
