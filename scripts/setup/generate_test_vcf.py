import duckdb

con = duckdb.connect('mutxplorerduckdb/mutxplorer.duckdb', read_only=True)
res = con.execute("""
    SELECT chromosome, position, reference_allele, alternate_allele
    FROM clinvar_annotations
    WHERE gene_name = 'ATM' AND clinical_significance = 'Pathogenic'
    LIMIT 3
""").fetchall()

print("##fileformat=VCFv4.2")
print("#CHROM\tPOS\tID\tREF\tALT\tQUAL\tFILTER\tINFO")
for row in res:
    chrom, pos, ref, alt = row
    print(f"{chrom}\t{pos}\t.\t{ref}\t{alt}\t.\t.\tGENEINFO=ATM:472;CLNSIG=Pathogenic")
con.close()
