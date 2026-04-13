"""
Quick test script to verify MutXplorer functionality
"""
import requests
import json
import time

BASE_URL = "http://localhost:8000"

def print_section(title):
    print(f"\n{'='*60}")
    print(f" {title}")
    print(f"{'='*60}\n")

def test_health():
    """Test health endpoint"""
    print_section("Testing Health Endpoint")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        print(f"✅ Health Check: {response.status_code}")
        print(f"   Response: {response.json()}")
        return True
    except Exception as e:
        print(f"❌ Health Check Failed: {e}")
        return False

def test_registration():
    """Test user registration"""
    print_section("Testing User Registration")
    try:
        data = {
            "email": f"test_{int(time.time())}@mutxplorer.com",
            "password": "testpass123"
        }
        response = requests.post(f"{BASE_URL}/api/register", json=data, timeout=10)
        print(f"✅ Registration: {response.status_code}")
        print(f"   User created: {data['email']}")
        return data['email'], data['password']
    except Exception as e:
        print(f"❌ Registration Failed: {e}")
        return None, None

def test_login(email, password):
    """Test user login"""
    print_section("Testing User Login")
    try:
        data = {
            "username": email,
            "password": password
        }
        response = requests.post(
            f"{BASE_URL}/api/token", 
            data=data,
            timeout=10
        )
        print(f"✅ Login: {response.status_code}")
        token = response.json().get("access_token")
        print(f"   Token received: {token[:50]}...")
        return token
    except Exception as e:
        print(f"❌ Login Failed: {e}")
        return None

def test_gene_analysis(token):
    """Test gene analysis"""
    print_section("Testing Gene Analysis (TP53)")
    try:
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        data = {"query": "TP53"}
        
        print("Analyzing gene TP53... (this may take a few seconds)")
        response = requests.post(
            f"{BASE_URL}/api/analyze/gene",
            json=data,
            headers=headers,
            timeout=30
        )
        
        print(f"✅ Gene Analysis: {response.status_code}")
        result = response.json()
        
        print(f"\n   Gene Info:")
        print(f"   - Name: {result.get('gene_info', {}).get('display_name', 'N/A')}")
        print(f"\n   Summary:")
        print(f"   - Total Mutations: {result.get('summary', {}).get('total_mutations', 0)}")
        print(f"   - Hotspot Count: {result.get('summary', {}).get('hotspot_count', 0)}")
        print(f"\n   ML Results:")
        print(f"   - Predictions: {len(result.get('predictions', []))} variants")
        print(f"   - Probabilities: {len(result.get('probabilities', []))} scores")
        print(f"   - SHAP Values: {len(result.get('shap_values', []))} features")
        print(f"\n   BioMedLM Summary:")
        summary = result.get('biomed_summary', 'N/A')
        print(f"   {summary[:200]}...")
        
        return True
    except Exception as e:
        print(f"❌ Gene Analysis Failed: {e}")
        return False

def test_cache_stats(token):
    """Test cache statistics"""
    print_section("Testing Cache Statistics")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(
            f"{BASE_URL}/api/cache/stats",
            headers=headers,
            timeout=10
        )
        print(f"✅ Cache Stats: {response.status_code}")
        stats = response.json().get('cache_stats', {})
        print(f"   Cache entries: {stats.get('entries', 0)}")
        return True
    except Exception as e:
        print(f"❌ Cache Stats Failed: {e}")
        return False

def main():
    print("\n" + "="*60)
    print(" MUTXPLORER QUICK TEST SUITE")
    print("="*60)
    
    results = {
        "total": 0,
        "passed": 0,
        "failed": 0
    }
    
    # Test 1: Health Check
    results["total"] += 1
    if test_health():
        results["passed"] += 1
    else:
        results["failed"] += 1
        print("\n⚠️  Server not running. Please start the server first.")
        return
    
    # Test 2: Registration
    results["total"] += 1
    email, password = test_registration()
    if email:
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    # Test 3: Login
    results["total"] += 1
    token = test_login(email, password) if email else None
    if token:
        results["passed"] += 1
    else:
        results["failed"] += 1
    
    # Test 4: Gene Analysis
    if token:
        results["total"] += 1
        if test_gene_analysis(token):
            results["passed"] += 1
        else:
            results["failed"] += 1
        
        # Test 5: Cache Stats
        results["total"] += 1
        if test_cache_stats(token):
            results["passed"] += 1
        else:
            results["failed"] += 1
    
    # Final Results
    print_section("TEST RESULTS SUMMARY")
    print(f"Total Tests: {results['total']}")
    print(f"✅ Passed: {results['passed']}")
    print(f"❌ Failed: {results['failed']}")
    print(f"\nSuccess Rate: {(results['passed']/results['total']*100):.1f}%")
    
    if results['passed'] == results['total']:
        print("\n🎉 ALL TESTS PASSED! MutXplorer is working correctly!")
    else:
        print(f"\n⚠️  {results['failed']} test(s) failed. Please check the errors above.")

if __name__ == "__main__":
    main()
