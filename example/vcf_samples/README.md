# VCF Sample Files

This directory contains sample VCF (Variant Call Format) files for testing and demonstration purposes.

## Available Samples

| File | Gene | Variants | Description |
|------|------|----------|-------------|
| `sample_BRCA1.vcf` | BRCA1 | 25 | Breast cancer susceptibility gene mutations |
| `sample_TP53.vcf` | TP53 | 30 | Tumor protein p53 mutations |
| `sample_EGFR.vcf` | EGFR | 20 | Epidermal growth factor receptor mutations |
| `sample_KRAS.vcf` | KRAS | 15 | KRAS proto-oncogene mutations |
| `sample_BRAF.vcf` | BRAF | 18 | BRAF proto-oncogene mutations |
| `sample_mixed.vcf` | Mixed | 40 | Larger sample with mixed variants |

## Usage

### Single File Analysis

1. Log in to MutXplorer
2. Navigate to the dashboard
3. Click "Upload VCF" or use the file upload section
4. Select one of the sample files
5. Wait for analysis results

### Batch Processing

1. Select multiple VCF files from this directory
2. Use the batch upload feature in MutXplorer
3. Process all files simultaneously
4. View individual and aggregate results

## File Format

All sample files follow VCF 4.2 specification:
- Reference genome: GRCh38
- Contains realistic variant positions
- Includes depth (DP), allele frequency (AF), and genotype quality (GQ)
- Gene annotations included in INFO field

## Generating New Samples

To generate additional sample files:

```bash
python scripts/generate_sample_vcf.py
```

## Notes

- These files are synthetic and created for testing purposes
- Variant positions are within actual gene boundaries (GRCh38)
- Quality scores and allele frequencies are randomized
- Suitable for demonstration and testing workflows
