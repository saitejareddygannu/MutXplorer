-- 1. Users
CREATE SEQUENCE IF NOT EXISTS seq_users_id START 1;
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_users_id'),
    email VARCHAR NOT NULL UNIQUE,
    password_hash VARCHAR NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 2. Genes
CREATE TABLE IF NOT EXISTS genes (
    id INTEGER PRIMARY KEY,
    gene_name VARCHAR NOT NULL UNIQUE,
    chromosome VARCHAR NOT NULL,
    start_position INTEGER NOT NULL,
    end_position INTEGER NOT NULL,
    strand VARCHAR NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 3. ClinVar Annotations (Training Data)
CREATE SEQUENCE IF NOT EXISTS seq_clinvar_id START 1;
CREATE TABLE IF NOT EXISTS clinvar_annotations (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_clinvar_id'),
    gene_name VARCHAR,
    chromosome VARCHAR NOT NULL,
    position INTEGER NOT NULL,
    reference_allele VARCHAR NOT NULL,
    alternate_allele VARCHAR NOT NULL,
    clinical_significance VARCHAR,
    review_status VARCHAR,
    variant_id VARCHAR
);

-- 4. gnomAD Frequencies
CREATE SEQUENCE IF NOT EXISTS seq_gnomad_id START 1;
CREATE TABLE IF NOT EXISTS gnomad_frequencies (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_gnomad_id'),
    chromosome VARCHAR NOT NULL,
    position INTEGER NOT NULL,
    reference_allele VARCHAR NOT NULL,
    alternate_allele VARCHAR NOT NULL,
    allele_frequency DOUBLE,
    allele_count INTEGER,
    allele_number INTEGER,
    homozygote_count INTEGER,
    population VARCHAR
);

-- 5. COSMIC Mutations
CREATE SEQUENCE IF NOT EXISTS seq_cosmic_id START 1;
CREATE TABLE IF NOT EXISTS cosmic_mutations (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_cosmic_id'),
    chromosome VARCHAR NOT NULL,
    position INTEGER NOT NULL,
    reference_allele VARCHAR NOT NULL,
    alternate_allele VARCHAR NOT NULL,
    recurrence_count INTEGER
);

-- 6. Conservation Scores
CREATE SEQUENCE IF NOT EXISTS seq_conservation_id START 1;
CREATE TABLE IF NOT EXISTS conservation_scores (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_conservation_id'),
    chromosome VARCHAR NOT NULL,
    position INTEGER NOT NULL,
    score DOUBLE -- PhastCons
);

-- 7. Analysis History
CREATE SEQUENCE IF NOT EXISTS seq_analysis_id START 1;
CREATE TABLE IF NOT EXISTS analysis_history (
    id INTEGER PRIMARY KEY DEFAULT nextval('seq_analysis_id'),
    user_id INTEGER NOT NULL,
    gene_name VARCHAR,
    analysis_type VARCHAR NOT NULL,
    total_mutations INTEGER,
    hotspot_count INTEGER,
    results_json JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

-- Indexes for Fast Joins (DuckDB creates min-max indexes automatically, but strict indexes help)
CREATE INDEX IF NOT EXISTS idx_clinvar_lookup ON clinvar_annotations (chromosome, position, reference_allele, alternate_allele);
CREATE INDEX IF NOT EXISTS idx_gnomad_lookup ON gnomad_frequencies (chromosome, position, reference_allele, alternate_allele);
CREATE INDEX IF NOT EXISTS idx_cosmic_lookup ON cosmic_mutations (chromosome, position);
CREATE INDEX IF NOT EXISTS idx_conservation_lookup ON conservation_scores (chromosome, position);

-- 8. Genetic Data Train (Pre-joined Training Set)
CREATE TABLE IF NOT EXISTS genetic_data_train (
    CHROM VARCHAR,
    POS INTEGER,
    REF VARCHAR,
    ALT VARCHAR,
    AF_ESP DOUBLE,
    AF_EXAC DOUBLE,
    AF_TGP DOUBLE,
    CLNDISDB VARCHAR,
    CLNDISBN VARCHAR,
    CLNSIG VARCHAR,
    -- Auto-detect will handle other columns, but we define core ones
    PC1 DOUBLE, PC2 DOUBLE, PC3 DOUBLE, PC4 DOUBLE, PC5 DOUBLE,
    Ancestry VARCHAR,
    systolic_blood_pressure DOUBLE,
    lda_1 DOUBLE,
    lda_2 DOUBLE,
    label INTEGER -- Likely target
);

-- 9. ClinVar Conflicting
CREATE TABLE IF NOT EXISTS clinvar_conflicting (
    CHROM VARCHAR,
    POS INTEGER,
    REF VARCHAR,
    ALT VARCHAR,
    AF_ESP DOUBLE,
    AF_EXAC DOUBLE,
    AF_TGP DOUBLE,
    CLNSIG VARCHAR
);

-- 10. Genomic Summary
CREATE TABLE IF NOT EXISTS genomic_summary (
    ID VARCHAR PRIMARY KEY,
    Sequence_len BIGINT,
    Description VARCHAR
);
