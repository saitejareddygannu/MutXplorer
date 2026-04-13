"""
Test script to verify gene-specific mutations are working
"""
import requests
import json
import sys

BASE_URL = "http://localhost:8000"

def test_gene_specific_data():
    """Test that different genes return different mutation data"""
    
    print("\n" + "="*60)
    print(" PHASE 7A VERIFICATION - Gene-Specific Data")
    print("="*60)
    
    # Register and login
    email = f"testphase7a@mutxplorer.com"
    password = "testpass"
    
    try:
        # Register
        requests.post(f"{BASE_URL}/api/register", json={"email": email, "password": password}, timeout=5)
    except:
        pass  # User might already exist
    
    # Login
    response = requests.post(f"{BASE_URL}/api/token", data={"username": email, "password": password}, timeout=5)
    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # Test genes
    test_genes = ["TP53", "BRCA1", "EGFR", "KRAS"]
    results = {}
    
    for gene in test_genes:
        print(f"\n{'='*60}")
        print(f" Testing Gene: {gene}")
        print(f"{'='*60}")
        
        response = requests.post(
            f"{BASE_URL}/api/analyze/gene",
            json={"query": gene},
            headers=headers,
            timeout=30
        )
        
        if response.status_code != 200:
            print(f"❌ FAILED - Status: {response.status_code}")
            continue
        
        data = response.json()
        mutations = data.get('mutations', [])
        
        if not mutations:
            print(f"❌ FAILED - No mutations returned")
            continue
        
        # Extract key info
        chromosomes = set(m.get('chromosome') for m in mutations)
        positions = [m.get('position') for m in mutations if m.get('position')]
        min_pos = min(positions) if positions else 0
        max_pos = max(positions) if positions else 0
        
        results[gene] = {
            'count': len(mutations),
            'chromosomes': list(chromosomes),
            'min_pos': min_pos,
            'max_pos': max_pos,
            'synthetic': mutations[0].get('synthetic', False)
        }
        
        print(f"✅ Total Mutations: {len(mutations)}")
        print(f"✅ Chromosome(s): {', '.join(sorted(chromosomes))}")
        print(f"✅ Position Range: {min_pos:,} - {max_pos:,}")
        print(f"✅ Data Source: {'Synthetic' if mutations[0].get('synthetic') else 'ClinVar'}")
        
        # Show first 3 positions
        print(f"\n   First 3 variants:")
        for i, m in enumerate(mutations[:3], 1):
            print(f"   {i}. chr{m['chromosome']}:{m['position']} {m['reference_allele']}>{m['alternate_allele']}")
    
    # Verify uniqueness
    print(f"\n{'='*60}")
    print(" UNIQUENESS CHECK")
    print(f"{'='*60}")
    
    all_passed = True
    
    # Check if results are different
    genes_list = list(results.keys())
    for i in range(len(genes_list)):
        for j in range(i+1, len(genes_list)):
            gene1 = genes_list[i]
            gene2 = genes_list[j]
            
            # Compare chromosomes
            chr1 = results[gene1]['chromosomes']
            chr2 = results[gene2]['chromosomes']
            
            # Compare position ranges
            pos1 = (results[gene1]['min_pos'], results[gene1]['max_pos'])
            pos2 = (results[gene2]['min_pos'], results[gene2]['max_pos'])
            
            if chr1 == chr2 and pos1 == pos2:
                print(f"❌ FAILED: {gene1} and {gene2} have IDENTICAL data!")
                print(f"   {gene1}: chr{chr1} {pos1}")
                print(f"   {gene2}: chr{chr2} {pos2}")
                all_passed = False
            else:
                print(f"✅ PASS: {gene1} and {gene2} have DIFFERENT data")
                if chr1 != chr2:
                    print(f"   Different chromosomes: {chr1} vs {chr2}")
                if pos1 != pos2:
                    print(f"   Different positions: {pos1[0]:,}-{pos1[1]:,} vs {pos2[0]:,}-{pos2[1]:,}")
    
    # Final verdict
    print(f"\n{'='*60}")
    if all_passed:
        print(" ✅ PHASE 7A SUCCESS - All genes return unique data!")
    else:
        print(" ❌ PHASE 7A FAILED - Genes returning identical data")
    print(f"{'='*60}\n")
    
    return all_passed

if __name__ == "__main__":
    try:
        success = test_gene_specific_data()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
