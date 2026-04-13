"""
Populate PostgreSQL database with ClinVar annotations
Processes the ClinVar VCF file and inserts variant annotations
"""
import gzip
import psycopg2
from dotenv import load_dotenv
import os
import sys

load_dotenv()

def parse_vcf_line(line):
    """Parse a single VCF line and extract relevant information"""
    if line.startswith('#'):
        return None
    
    fields = line.strip().split('\t')
    if len(fields) < 8:
        return None
    
    chrom = fields[0]
    pos = int(fields[1]) if fields[1].isdigit() else 0
    ref = fields[3]
    alt = fields[4]
    info = fields[7]
    
    # Extract gene name and clinical significance from INFO field
    gene_name = 'Unknown'
    clinical_sig = 'Unknown'
    
    # Parse INFO field
    for item in info.split(';'):
        if '=' in item:
            key, value = item.split('=', 1)
            if key == 'GENEINFO':
                gene_name = value.split(':')[0] if ':' in value else value
            elif key == 'CLNSIG':
                clinical_sig = value
    
    return {
        'chromosome': chrom,
        'position': pos,
        'reference_allele': ref,
        'alternate_allele': alt,
        'clinical_significance': clinical_sig,
        'gene_name': gene_name
    }

def populate_clinvar(max_variants=None):
    """Populate ClinVar annotations from VCF file"""
    print("=" * 60)
    print("POPULATING CLINVAR ANNOTATIONS")
    print("=" * 60)
    
    # Check for VCF file
    vcf_file = "data/downloads/clinvar.vcf"
    vcf_gz_file = "data/downloads/clinvar.vcf.gz"
    
    if os.path.exists(vcf_file):
        print(f"\n✅ Found ClinVar VCF: {vcf_file}")
        file_to_use = vcf_file
        use_gzip = False
    elif os.path.exists(vcf_gz_file):
        print(f"\n✅ Found ClinVar VCF (compressed): {vcf_gz_file}")
        file_to_use = vcf_gz_file
        use_gzip = True
    else:
        print(f"\n❌ ClinVar VCF file not found!")
        print(f"   Expected: {vcf_file} or {vcf_gz_file}")
        return False
    
    file_size = os.path.getsize(file_to_use) / (1024 * 1024)  # MB
    print(f"   File size: {file_size:.1f} MB")
    
    if max_variants:
        print(f"   Limiting to first {max_variants:,} variants for testing")
    
    try:
        # Connect to PostgreSQL
        print("\n1. Connecting to PostgreSQL...")
        db_url = os.getenv('DATABASE_URL')
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        print("✅ Connected")
        
        # Check if table exists
        cur.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'clinvar_annotations'
            )
        """)
        table_exists = cur.fetchone()[0]
        
        if not table_exists:
            print("\n⚠️  clinvar_annotations table does not exist")
            print("   Creating table...")
            cur.execute("""
                CREATE TABLE clinvar_annotations (
                    id SERIAL PRIMARY KEY,
                    chromosome VARCHAR(10),
                    position INTEGER,
                    reference_allele TEXT,
                    alternate_allele TEXT,
                    clinical_significance TEXT,
                    gene_name VARCHAR(255)
                )
            """)
            conn.commit()
            print("✅ Table created")
        
        # Parse and insert VCF data
        print("\n2. Processing ClinVar VCF...")
        
        batch_size = 1000
        batch = []
        total_processed = 0
        total_inserted = 0
        
        open_func = gzip.open if use_gzip else open
        mode = 'rt' if use_gzip else 'r'
        
        with open_func(file_to_use, mode) as f:
            for line in f:
                variant = parse_vcf_line(line)
                
                if variant is None:
                    continue
                
                batch.append((
                    variant['chromosome'],
                    variant['position'],
                    variant['reference_allele'],
                    variant['alternate_allele'],
                    variant['clinical_significance'],
                    variant['gene_name']
                ))
                
                total_processed += 1
                
                if len(batch) >= batch_size:
                    # Insert batch
                    cur.executemany("""
                        INSERT INTO clinvar_annotations 
                        (chromosome, position, reference_allele, alternate_allele, 
                         clinical_significance, gene_name)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, batch)
                    
                    total_inserted += len(batch)
                    conn.commit()
                    
                    print(f"   Processed: {total_processed:,} | Inserted: {total_inserted:,} variants", end='\r')
                    batch = []
                    
                    # Check if we've reached the limit
                    if max_variants and total_processed >= max_variants:
                        break
                
                # Check limit
                if max_variants and total_processed >= max_variants:
                    break
        
        # Insert remaining batch
        if batch:
            cur.executemany("""
                INSERT INTO clinvar_annotations 
                (chromosome, position, reference_allele, alternate_allele, 
                 clinical_significance, gene_name)
                VALUES (%s, %s, %s, %s, %s, %s)
            """, batch)
            total_inserted += len(batch)
            conn.commit()
        
        print(f"\n   Processed: {total_processed:,} | Inserted: {total_inserted:,} variants")
        
        # Create indexes
        print("\n3. Creating indexes for faster queries...")
        
        try:
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_clinvar_chromosome 
                ON clinvar_annotations(chromosome)
            """)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_clinvar_position 
                ON clinvar_annotations(position)
            """)
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_clinvar_gene 
                ON clinvar_annotations(gene_name)
            """)
            conn.commit()
            print("✅ Indexes created")
        except Exception as e:
            print(f"⚠️  Index creation warning: {e}")
        
        # Verify data
        print("\n4. Verifying data...")
        cur.execute("SELECT COUNT(*) FROM clinvar_annotations")
        count = cur.fetchone()[0]
        print(f"✅ Total ClinVar annotations: {count:,}")
        
        # Show sample
        cur.execute("""
            SELECT chromosome, position, gene_name, clinical_significance 
            FROM clinvar_annotations 
            LIMIT 5
        """)
        samples = cur.fetchall()
        print("\n   Sample annotations:")
        for s in samples:
            print(f"     {s[0]}:{s[1]} - {s[2]} ({s[3]})")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"\n❌ Population failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("\n" + "🧬" * 30)
    print(" CLINVAR POPULATION SCRIPT")
    print("🧬" * 30 + "\n")
    
    # Ask if user wants to limit for testing
    print("IMPORTANT: ClinVar file is large (105 MB)")
    print("Options:")
    print("  1. Load first 10,000 variants (testing)")
    print("  2. Load first 100,000 variants (recommended)")
    print("  3. Load ALL variants (may take 10+ minutes)")
    print()
    
    # For automation, use option 2 (100,000 variants)
    print("Using option 2: Loading first 100,000 variants\n")
    max_variants = 100000
    
    if populate_clinvar(max_variants=max_variants):
        print("\n" + "=" * 60)
        print("✅ CLINVAR POPULATION COMPLETE!")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Test gene analysis to verify ClinVar annotations")
        print("2. Check query performance: SELECT * FROM clinvar_annotations WHERE gene_name = 'TP53'")
    else:
        print("\n❌ Population incomplete - please check errors above")
        sys.exit(1)
