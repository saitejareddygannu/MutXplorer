# Quick API Test Script
# Tests all endpoints to identify errors

import requests
import json

BASE_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint"""
    print("\n1. Testing /health endpoint...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
    return response.status_code == 200

def test_registration():
    """Test user registration"""
    print("\n2. Testing /api/register...")
    data = {
        "email": "apitest@mutxplorer.com",
        "password": "TestPassword123!"
    }
    response = requests.post(f"{BASE_URL}/api/register", json=data)
    print(f"   Status: {response.status_code}")
    print(f"   Response: {response.json()}")
    return response.status_code in [200, 400]  # 400 = already exists

def test_login():
    """Test login and get token"""
    print("\n3. Testing /api/token (login)...")
    data = {
        "username": "apitest@mutxplorer.com",
        "password": "TestPassword123!"
    }
    response = requests.post(
        f"{BASE_URL}/api/token",
        data=data,
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        token = response.json()["access_token"]
        print(f"   Token obtained: {token[:20]}...")
        return token
    else:
        print(f"   Error: {response.json()}")
        return None

def test_gene_analysis(token):
    """Test gene analysis endpoint"""
    print("\n4. Testing /api/analyze/gene...")
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.post(
        f"{BASE_URL}/api/analyze/gene?gene_name=TP53",
        headers=headers
    )
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"   Mutations found: {result.get('total_mutations', 0)}")
        print(f"   Hotspots: {result.get('hotspot_count', 0)}")
    else:
        print(f"   Error: {response.text[:200]}")
    return response.status_code == 200

def test_benchmark(token):
    """Test benchmark endpoint"""
    print("\n5. Testing /api/model/benchmark...")
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"{BASE_URL}/api/model/benchmark",
        headers=headers
    )
    print(f"   Status: {response.status_code}")
    if response.status_code == 200:
        result = response.json()
        print(f"   Gene: {result.get('gene', 'N/A')}")
        print(f"   Accuracy: {result.get('accuracy', 0):.3f}")
    else:
        print(f"   Error: {response.text[:200]}")
    return response.status_code == 200

def main():
    print("=" * 60)
    print("MutXplorer API Testing")
    print("=" * 60)
    
    results = {}
    
    # Test 1: Health check
    results['health'] = test_health()
    
    # Test 2: Registration
    results['registration'] = test_registration()
    
    # Test 3: Login
    token = test_login()
    results['login'] = token is not None
    
    if token:
        # Test 4: Gene analysis
        results['gene_analysis'] = test_gene_analysis(token)
        
        # Test 5: Benchmark
        results['benchmark'] = test_benchmark(token)
    
    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    for test, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test:20s}: {status}")
    
    total = len(results)
    passed = sum(results.values())
    print(f"\nTotal: {passed}/{total} tests passed ({passed/total*100:.0f}%)")

if __name__ == "__main__":
    main()
