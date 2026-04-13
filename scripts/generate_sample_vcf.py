"""
Generate sample VCF files for testing and demonstration
"""
import os
import random

def generate_sample_vcf(filename, num_variants=20, gene_name="BRCA1"):
    """Generate a sample VCF file with realistic data"""
    
    # VCF Header
    header = """##fileformat=VCFv4.2
##fileDate=20260121
##source=MutXplorer_SampleGenerator
##reference=GRCh38
##contig=<ID=chr17,length=83257441>
##INFO=<ID=DP,Number=1,Type=Integer,Description="Total Depth">
##INFO=<ID=AF,Number=A,Type=Float,Description="Allele Frequency">
##INFO=<ID=GENE,Number=1,Type=String,Description="Gene Name">
##FORMAT=<ID=GT,Number=1,Type=String,Description="Genotype">
##FORMAT=<ID=GQ,Number=1,Type=Integer,Description="Genotype Quality">
#CHROM	POS	ID	REF	ALT	QUAL	FILTER	INFO	FORMAT	SAMPLE1
"""
    
    # Gene position ranges (GRCh38)
    gene_positions = {
        "BRCA1": ("chr17", 43044295, 43125483),
        "TP53": ("chr17", 7661779, 7687550),
        "EGFR": ("chr7", 55019017, 55211628),
        "KRAS": ("chr12", 25205246, 25250929),
        "BRAF": ("chr7", 140713328, 140924929),
    }
    
    chrom, start, end = gene_positions.get(gene_name, ("chr17", 7661779, 7687550))
    
    variants = []
    used_positions = set()
    
    # Common nucleotides
    nucleotides = ['A', 'T', 'G', 'C']
    
    for i in range(num_variants):
        # Generate random position within gene range
        while True:
            pos = random.randint(start, end)
            if pos not in used_positions:
                used_positions.add(pos)
                break
        
        ref = random.choice(nucleotides)
        alt = random.choice([n for n in nucleotides if n != ref])
        qual = random.randint(20, 99)
        depth = random.randint(10, 200)
        af = round(random.uniform(0.1, 0.9), 2)
        gq = random.randint(20, 99)
        
        # Genotype
        gt = random.choice(["0/1", "1/1"])
        
        variant_line = f"{chrom}\t{pos}\t.\t{ref}\t{alt}\t{qual}\tPASS\t"
        variant_line += f"DP={depth};AF={af};GENE={gene_name}\tGT:GQ\t{gt}:{gq}\n"
        
        variants.append((pos, variant_line))
    
    # Sort by position
    variants.sort(key=lambda x: x[0])
    
    # Write to file
    with open(filename, 'w') as f:
        f.write(header)
        for _, line in variants:
            f.write(line)
    
    return num_variants

def main():
    """Generate multiple sample VCF files"""
    print("=" * 60)
    print("GENERATING SAMPLE VCF FILES")
    print("=" * 60)
    
    # Create directory
    os.makedirs("example/vcf_samples", exist_ok=True)
    
    # Generate sample files
    samples = [
        ("example/vcf_samples/sample_BRCA1.vcf", 25, "BRCA1"),
        ("example/vcf_samples/sample_TP53.vcf", 30, "TP53"),
        ("example/vcf_samples/sample_EGFR.vcf", 20, "EGFR"),
        ("example/vcf_samples/sample_KRAS.vcf", 15, "KRAS"),
        ("example/vcf_samples/sample_BRAF.vcf", 18, "BRAF"),
        ("example/vcf_samples/sample_mixed.vcf", 40, "TP53"),  # Larger sample
    ]
    
    total_variants = 0
    
    for filename, num_vars, gene in samples:
        count = generate_sample_vcf(filename, num_vars, gene)
        file_size = os.path.getsize(filename) / 1024  # KB
        print(f"✅ {os.path.basename(filename)}")
        print(f"   Gene: {gene}, Variants: {count}, Size: {file_size:.1f} KB")
        total_variants += count
    
    print(f"\n{'=' * 60}")
    print(f"✅ SAMPLE GENERATION COMPLETE!")
    print(f"{'=' * 60}")
    print(f"Total files: {len(samples)}")
    print(f"Total variants: {total_variants}")
    print(f"Location: example/vcf_samples/")
    
    return True

if __name__ == "__main__":
    main()
