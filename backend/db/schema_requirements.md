# MutXplorer Database Schema Requirements

To run the offline training pipeline, your PostgreSQL database must be populated with the following tables and schemas. 
The application will **NOT** create these tables. It assumes they exist and contain data.

## 1. `clinvar_annotations`
**Source**: ClinVar VCF
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PRIMARY KEY | |
| `chromosome` | VARCHAR | e.g. '1', 'X' |
| `position` | INTEGER | 1-based coordinate |
| `reference_allele` | VARCHAR | |
| `alternate_allele` | VARCHAR | |
| `clinical_significance` | VARCHAR | Must contain 'Pathogenic' or 'Benign' for training |
| `gene_name` | VARCHAR | Indexed for fast lookups |

## 2. `gnomad_frequencies`
**Source**: gnomAD VCF/Data
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PRIMARY KEY | |
| `chromosome` | VARCHAR | |
| `position` | INTEGER | |
| `reference_allele` | VARCHAR | |
| `alternate_allele` | VARCHAR | |
| `allele_frequency` | FLOAT | Global Allele Frequency (AF) |

## 3. `cosmic_mutations`
**Source**: COSMIC Database
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PRIMARY KEY | |
| `chromosome` | VARCHAR | |
| `position` | INTEGER | |
| `reference_allele` | VARCHAR | |
| `alternate_allele` | VARCHAR | |
| `recurrence_count` | INTEGER | Number of samples with this mutation |

## 4. `conservation_scores`
**Source**: UCSC PhastCons/PhyloP
| Column | Type | Notes |
|--------|------|-------|
| `id` | SERIAL PRIMARY KEY | |
| `chromosome` | VARCHAR | |
| `position` | INTEGER | |
| `score` | FLOAT | 0.0 to 1.0 (PhastCons conservation score) |

## Indexes
Ensure indices exist on `(chromosome, position)` for all tables to allow efficient joining during training.
