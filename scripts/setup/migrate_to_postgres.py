"""
Migrate ClinVar data from SQLite to PostgreSQL
"""

import sqlite3
import psycopg2
from psycopg2.extras import execute_batch
import os
from dotenv import load_dotenv

load_dotenv()

# Connection strings
SQLITE_DB = "mutxplorer.db"
POSTGRES_URL = os.getenv("DATABASE_URL", "postgresql://mutxplorer:mutxplorer_secure_password@localhost:5432/mutxplorer")

def migrate_clinvar_data():
    """Migrate ClinVar annotations from SQLite to PostgreSQL"""
    
    print("Connecting to SQLite...")
    sqlite_conn = sqlite3.connect(SQLITE_DB)
    sqlite_cursor = sqlite_conn.cursor()
    
    print("Connecting to PostgreSQL...")
    # Parse PostgreSQL URL
    postgres_conn = psycopg2.connect(POSTGRES_URL)
    postgres_cursor = postgres_conn.cursor()
    
    # Create table in PostgreSQL
    print("Creating PostgreSQL table...")
    postgres_cursor.execute("""
        CREATE TABLE IF NOT EXISTS clinvar_annotations (
            id SERIAL PRIMARY KEY,
            chromosome VARCHAR(10),
            position BIGINT,
            reference_allele TEXT,
            alternate_allele TEXT,
            variant_id VARCHAR(50),
            clinical_significance TEXT,
            gene_name VARCHAR(100),
            review_status TEXT,
            condition TEXT
        )
    """)
    
    # Create index
    postgres_cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_clinvar_gene 
        ON clinvar_annotations(gene_name)
    """)
    
    postgres_cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_clinvar_position 
        ON clinvar_annotations(chromosome, position)
    """)
    
    postgres_conn.commit()
    
    # Check SQLite row count
    sqlite_cursor.execute("SELECT COUNT(*) FROM clinvar_annotations")
    total_rows = sqlite_cursor.fetchone()[0]
    print(f"Total rows to migrate: {total_rows:,}")
    
    # Migrate data in batches
    batch_size = 10000
    migrated = 0
    
    print("Migrating data...")
    sqlite_cursor.execute("""
        SELECT chromosome, position, reference_allele, alternate_allele, 
               variant_id, clinical_significance, gene_name, review_status, condition
        FROM clinvar_annotations
    """)
    
    batch = []
    for row in sqlite_cursor:
        batch.append(row)
        
        if len(batch) >= batch_size:
            execute_batch(postgres_cursor, """
                INSERT INTO clinvar_annotations 
                (chromosome, position, reference_allele, alternate_allele, 
                 variant_id, clinical_significance, gene_name, review_status, condition)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, batch)
            
            postgres_conn.commit()
            migrated += len(batch)
            print(f"Migrated {migrated:,} / {total_rows:,} rows ({migrated/total_rows*100:.1f}%)")
            batch = []
    
    # Insert remaining rows
    if batch:
        execute_batch(postgres_cursor, """
            INSERT INTO clinvar_annotations 
            (chromosome, position, reference_allele, alternate_allele, 
             variant_id, clinical_significance, gene_name, review_status, condition)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, batch)
        postgres_conn.commit()
        migrated += len(batch)
    
    print(f"✅ Migration complete! Migrated {migrated:,} rows")
    
    # Verify
    postgres_cursor.execute("SELECT COUNT(*) FROM clinvar_annotations")
    pg_count = postgres_cursor.fetchone()[0]
    print(f"PostgreSQL row count: {pg_count:,}")
    
    sqlite_conn.close()
    postgres_conn.close()


def create_other_tables():
    """Create other necessary tables in PostgreSQL"""
    
    print("\nCreating other tables...")
    postgres_conn = psycopg2.connect(POSTGRES_URL)
    postgres_cursor = postgres_conn.cursor()
    
    # Users table
    postgres_cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            email VARCHAR(255) UNIQUE NOT NULL,
            hashed_password VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Mutations table
    postgres_cursor.execute("""
        CREATE TABLE IF NOT EXISTS mutations (
            id SERIAL PRIMARY KEY,
            chromosome VARCHAR(10),
            position BIGINT,
            reference_allele TEXT,
            alternate_allele TEXT,
            gene_name VARCHAR(100),
            consequence TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # gnomAD table (empty for now)
    postgres_cursor.execute("""
        CREATE TABLE IF NOT EXISTS gnomad_frequencies (
            id SERIAL PRIMARY KEY,
            chromosome VARCHAR(10),
            position BIGINT,
            reference_allele TEXT,
            alternate_allele TEXT,
            allele_frequency FLOAT,
            allele_count INTEGER,
            allele_number INTEGER
        )
    """)
    
    postgres_conn.commit()
    postgres_conn.close()
    print("✅ All tables created!")


if __name__ == "__main__":
    print("=" * 60)
    print("SQLite → PostgreSQL Migration")
    print("=" * 60)
    
    try:
        create_other_tables()
        migrate_clinvar_data()
        print("\n🎉 Migration successful!")
    except Exception as e:
        print(f"\n❌ Migration failed: {str(e)}")
        import traceback
        traceback.print_exc()
