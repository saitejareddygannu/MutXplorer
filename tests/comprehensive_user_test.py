# Comprehensive User Testing Script
# Tests all user workflows end-to-end

import requests
import json
import time

BASE_URL = "http://localhost:8000"

def print_section(title):
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)

def test_1_health_check():
    print_section("TEST 1: Health Check")
    response = requests.get(f"{BASE_URL}/health")
    print(f"✓ Status: {response.status_code}")
    print(f"✓ Response: {response.json()}")
    return response.status_code == 200

def test_2_user_registration():
    print_section("TEST 2: User Registration")
    
    # Try to register new user
    user_data = {
        "email": "comprehensive_test@mutxplorer.com",
        "password": "SecurePassword123!"
    }
    
    response = requests.post(f"{BASE_URL}/api/register", json=user_data)
    
    if response.status_code == 200:
        print(f"✓ New user registered successfully")
        print(f"✓ User: {user_data['email']}")
        return True
    elif response.status_code == 400 and "already registered" in response.json().get("detail", "").lower():
        print(f"✓ User already exists (using existing account)")
        return True
    else:
        print(f"✗ Registration failed: {response.status_code}")
        print(f"  Error: {response.json()}")
        return False

def test_3_user_login():
    print_section("TEST 3: User Login & Authentication")
    
    login_data = {
        "username": "comprehensive_test@mutxplorer.com",
        "password": "SecurePassword123!"
    }
    
    response = requests.post(
        f"{BASE_URL}/api/token",
        data=login_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    
    if response.status_code == 200:
        token = response.json()["access_token"]
        print(f"✓ Login successful")
        print(f"✓ Token type: {response.json()['token_type']}")
        print(f"✓ Token (first 30 chars): {token[:30]}...")
        return token
    else:
        print(f"✗ Login failed: {response.status_code}")
        print(f"  Error: {response.json()}")
        return None

def test_4_gene_analysis(token):
    print_section("TEST 4: Gene Analysis (TP53)")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Test with TP53 (most common cancer gene)
    print("\n📊 Analyzing TP53 gene...")
    response = requests.get(
        f"{BASE_URL}/api/analyze/gene?gene_name=TP53",
        headers=headers
    )
    
    if response.status_code == 200:
        result = response.json()
        print(f"✓ Analysis successful!")
        print(f"  • Total mutations: {result.get('total_mutations', 0)}")
        print(f"  • Pathogenic mutations: {result.get('pathogenic_count', 0)}")
        print(f"  • Hotspots found: {result.get('hotspot_count', 0)}")
        print(f"  • Model predictions: {len(result.get('predictions', []))}")
        
        # Check for specific data fields
        if 'gene_info' in result:
            print(f"  • Gene info available: ✓")
        if 'visualizations' in result:
            print(f"  • Visualizations generated: ✓")
        
        return True
    else:
        print(f"✗ Analysis failed: {response.status_code}")
        print(f"  Error: {response.text[:300]}")
        return False

def test_5_multiple_genes(token):
    print_section("TEST 5: Multiple Gene Analysis")
    
    headers = {"Authorization": f"Bearer {token}"}
    genes = ["BRCA1", "KRAS", "EGFR"]
    
    results = {}
    for gene in genes:
        print(f"\n📊 Analyzing {gene}...")
        response = requests.get(
            f"{BASE_URL}/api/analyze/gene?gene_name={gene}",
            headers=headers
        )
        
        if response.status_code == 200:
            result = response.json()
            mutations = result.get('total_mutations', 0)
            results[gene] = mutations
            print(f"  ✓ {gene}: {mutations} mutations found")
        else:
            print(f"  ✗ {gene}: Failed")
            results[gene] = 0
    
    print(f"\n📈 Summary:")
    for gene, count in results.items():
        print(f"  • {gene}: {count} mutations")
    
    return all(count > 0 for count in results.values())

def test_6_benchmark_metrics(token):
    print_section("TEST 6: Model Benchmark Metrics")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    print("\n📊 Fetching benchmark metrics...")
    response = requests.get(
        f"{BASE_URL}/api/model/benchmark",
        headers=headers
    )
    
    if response.status_code == 200:
        metrics = response.json()
        print(f"✓ Benchmark metrics retrieved!")
        print(f"  • Tested on gene: {metrics.get('gene', 'N/A')}")
        print(f"  • Accuracy: {metrics.get('accuracy', 0):.3f}")
        print(f"  • Precision: {metrics.get('precision', 0):.3f}")
        print(f"  • Recall: {metrics.get('recall', 0):.3f}")
        print(f"  • F1 Score: {metrics.get('f1_score', 0):.3f}")
        print(f"  • ROC-AUC: {metrics.get('roc_auc', 0):.3f}")
        return True
    else:
        print(f"✗ Benchmark failed: {response.status_code}")
        print(f"  Error: {response.text[:300]}")
        return False

def test_7_database_connectivity(token):
    print_section("TEST 7: Database Connectivity")
    
    headers = {"Authorization": f"Bearer {token}"}
    
    # Test database by analyzing a gene (requires DB access)
    print("\n📊 Testing database with PIK3CA gene...")
    response = requests.get(
        f"{BASE_URL}/api/analyze/gene?gene_name=PIK3CA",
        headers=headers
    )
    
    if response.status_code == 200:
        result = response.json()
        mutations = result.get('total_mutations', 0)
        print(f"✓ Database access successful")
        print(f"  • ClinVar variants retrieved: {mutations}")
        print(f"  • Database: PostgreSQL")
        return mutations > 0
    else:
        print(f"✗ Database test failed")
        return False

def main():
    print("\n" + "🧬" * 35)
    print(" " * 15 + "MutXplorer - Comprehensive User Testing")
    print("🧬" * 35)
    
    results = {}
    
    # Run all tests
    results['health'] = test_1_health_check()
    results['registration'] = test_2_user_registration()
    
    token = test_3_user_login()
    results['login'] = token is not None
    
    if token:
        results['gene_analysis'] = test_4_gene_analysis(token)
        results['multiple_genes'] = test_5_multiple_genes(token)
        results['benchmark'] = test_6_benchmark_metrics(token)
        results['database'] = test_7_database_connectivity(token)
    else:
        results['gene_analysis'] = False
        results['multiple_genes'] = False
        results['benchmark'] = False
        results['database'] = False
    
    # Final Summary
    print_section("FINAL TEST SUMMARY")
    
    print("\n📊 Test Results:")
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {test_name:20s}: {status}")
    
    total = len(results)
    passed = sum(results.values())
    percentage = (passed / total * 100) if total > 0 else 0
    
    print(f"\n📈 Overall Score: {passed}/{total} tests passed ({percentage:.0f}%)")
    
    if percentage >= 80:
        print("\n🎉 EXCELLENT - Application is production-ready!")
    elif percentage >= 60:
        print("\n✅ GOOD - Core functionality working, minor issues remain")
    elif percentage >= 40:
        print("\n⚠️  FAIR - Major functionality working, several issues to fix")
    else:
        print("\n❌ NEEDS WORK - Critical issues found")
    
    print("\n" + "=" * 70 + "\n")

if __name__ == "__main__":
    main()
