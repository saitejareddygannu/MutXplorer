"""
Quick API test script to verify the server is running and endpoints work.
"""

import requests
import time

# Wait for server to fully start
print("Waiting for server to start...")
time.sleep(5)

BASE_URL = "http://localhost:8000"

def test_health():
    """Test health endpoint"""
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        print(f"✅ Health check: {response.status_code}")
        print(f"   Response: {response.json()}")
        return True
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

def test_gene_analysis():
    """Test gene analysis endpoint (requires auth)"""
    try:
        # This will fail with 401 without auth, but proves endpoint exists
        response = requests.get(
            f"{BASE_URL}/api/analyze/gene",
            params={"gene_name": "TP53"},
            timeout=5
        )
        if response.status_code == 401:
            print(f"✅ Gene analysis endpoint exists (401 - auth required)")
            return True
        elif response.status_code == 200:
            print(f"✅ Gene analysis endpoint works!")
            print(f"   Response keys: {list(response.json().keys())}")
            return True
        else:
            print(f"⚠️  Gene analysis returned: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Gene analysis test failed: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("MutXplorer API Quick Test")
    print("=" * 60)
    
    results = []
    
    # Test 1: Health check
    results.append(test_health())
    
    # Test 2: Gene analysis endpoint
    results.append(test_gene_analysis())
    
    print("\n" + "=" * 60)
    print(f"Results: {sum(results)}/{len(results)} tests passed")
    print("=" * 60)
    
    if all(results):
        print("\n🎉 Server is running and responding correctly!")
        print("\nYou can now:")
        print("  1. Access the API at: http://localhost:8000")
        print("  2. View API docs at: http://localhost:8000/docs")
        print("  3. Test endpoints with authentication")
    else:
        print("\n⚠️  Some tests failed. Check server logs.")
