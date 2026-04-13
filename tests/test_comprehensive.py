"""
Comprehensive API Testing Script for MutXplorer
Tests all major endpoints and verifies functionality
"""

import requests
import json
import time

BASE_URL = "http://localhost:5000"
TOKEN = None

def print_test(name, status, details=""):
    symbol = "✅" if status else "❌"
    print(f"{symbol} {name}")
    if details:
        print(f"   {details}")

def test_health():
    """Test health endpoint"""
    try:
        response = requests.get(f"{BASE_URL}/health")
        success = response.status_code == 200 and response.json().get('status') == 'healthy'
        print_test("Health Check", success, f"Status: {response.status_code}, Response: {response.json()}")
        return success
    except Exception as e:
        print_test("Health Check", False, str(e))
        return False

def test_register():
    """Test user registration"""
    try:
        email = f"test_{int(time.time())}@example.com"
        response = requests.post(
            f"{BASE_URL}/api/register",
            json={"email": email, "password": "testpass123"}
        )
        success = response.status_code == 200
        print_test("User Registration", success, f"Email: {email}, Status: {response.status_code}")
        return success, email
    except Exception as e:
        print_test("User Registration", False, str(e))
        return False, None

def test_login(email):
    """Test user login"""
    global TOKEN
    try:
        response = requests.post(
            f"{BASE_URL}/api/token",
            data={"username": email, "password": "testpass123"}
        )
        success = response.status_code == 200
        if success:
            TOKEN = response.json().get('access_token')
        print_test("User Login", success, f"Got JWT token: {bool(TOKEN)}")
        return success
    except Exception as e:
        print_test("User Login", False, str(e))
        return False

def test_gene_analysis():
    """Test gene analysis endpoint"""
    try:
        headers = {"Authorization": f"Bearer {TOKEN}"}
        response = requests.post(
            f"{BASE_URL}/api/analyze/gene",
            json={"query": "TP53"},
            headers=headers,
            timeout=30
        )
        success = response.status_code == 200
        if success:
            data = response.json()
            details = f"Mutations: {data['summary']['total_mutations']}, Hotspots: {data['summary']['hotspot_count']}"
            has_biomed = bool(data.get('biomed_summary'))
            has_gene_info = bool(data.get('gene_info'))
            details += f", BioMedLM: {has_biomed}, Gene Info: {has_gene_info}"
        else:
            details = f"Status: {response.status_code}, Error: {response.text[:100]}"
        print_test("Gene Analysis (TP53)", success, details)
        return success
    except Exception as e:
        print_test("Gene Analysis (TP53)", False, str(e))
        return False

def test_cache_stats():
    """Test cache stats endpoint"""
    try:
        headers = {"Authorization": f"Bearer {TOKEN}"}
        response = requests.get(
            f"{BASE_URL}/api/cache/stats",
            headers=headers
        )
        success = response.status_code == 200
        if success:
            stats = response.json().get('cache_stats', {})
            details = f"Hits: {stats.get('hits', 0)}, Misses: {stats.get('misses', 0)}, Size: {stats.get('current_size', 0)}"
        else:
            details = f"Status: {response.status_code}"
        print_test("Cache Stats", success, details)
        return success
    except Exception as e:
        print_test("Cache Stats", False, str(e))
        return False

def test_database_query():
    """Test database functionality indirectly through gene analysis"""
    try:
        headers = {"Authorization": f"Bearer {TOKEN}"}
        # Test with BRCA1 to see if we get different results
        response = requests.post(
            f"{BASE_URL}/api/analyze/gene",
            json={"query": "BRCA1"},
            headers=headers,
            timeout=30
        )
        success = response.status_code == 200
        if success:
            data = response.json()
            details = f"Gene: {data['gene_info'].get('display_name', 'Unknown')}, Mutations: {data['summary']['total_mutations']}"
        else:
            details = f"Status: {response.status_code}"
        print_test("Database Query (BRCA1)", success, details)
        return success
    except Exception as e:
        print_test("Database Query (BRCA1)", False, str(e))
        return False

def main():
    print("\n" + "="*60)
    print("MutXplorer Comprehensive API Test Suite")
    print("="*60 + "\n")
    
    results = []
    
    # Test sequence
    print("1. System Health")
    print("-" * 60)
    results.append(test_health())
    
    print("\n2. Authentication")
    print("-" * 60)
    reg_success, email = test_register()
    results.append(reg_success)
    
    if reg_success:
        results.append(test_login(email))
    
    print("\n3. Analysis Endpoints")
    print("-" * 60)
    if TOKEN:
        results.append(test_gene_analysis())
        results.append(test_database_query())
    else:
        print("⚠️  Skipping analysis tests (no auth token)")
    
    print("\n4. Utility Endpoints")
    print("-" * 60)
    if TOKEN:
        results.append(test_cache_stats())
    
    # Summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    total = len(results)
    passed = sum(results)
    print(f"Total Tests: {total}")
    print(f"Passed: {passed}")
    print(f"Failed: {total - passed}")
    print(f"Success Rate: {(passed/total*100):.1f}%")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
