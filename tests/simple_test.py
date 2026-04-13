"""
Simple verification script - saves output to file
"""
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"
OUTPUT_FILE = "test_results.txt"

def write_log(message):
    """Write to both console and file"""
    print(message)
    with open(OUTPUT_FILE, 'a', encoding='utf-8') as f:
        f.write(message + '\n')

def main():
    # Clear previous results
    with open(OUTPUT_FILE, 'w', encoding='utf-8') as f:
        f.write(f"MutXplorer Test Results - {datetime.now()}\n")
        f.write("="*60 + "\n\n")
    
    tests_passed = 0
    tests_total = 0
    
    # Test 1: Health Check
    tests_total += 1
    write_log("\n[1] Testing Health Endpoint...")
    try:
        r = requests.get(f"{BASE_URL}/health", timeout=5)
        if r.status_code == 200:
            write_log(f"[PASS] Health: {r.json()}")
            tests_passed += 1
        else:
            write_log(f"[FAIL] Status: {r.status_code}")
    except Exception as e:
        write_log(f"[FAIL] Error: {e}")
    
    # Test 2: Registration
    tests_total += 1
    write_log("\n[2] Testing User Registration...")
    try:
        email = f"test_{int(datetime.now().timestamp())}@test.com"
        r = requests.post(f"{BASE_URL}/api/register", json={"email": email, "password": "test123"}, timeout=10)
        if r.status_code == 200:
            write_log(f"[PASS] Registered: {email}")
            tests_passed += 1
        else:
            write_log(f"[FAIL] Status: {r.status_code}")
    except Exception as e:
        write_log(f"[FAIL] Error: {e}")
    
    # Test 3: Login
    tests_total += 1
    write_log("\n[3] Testing Login...")
    try:
        r = requests.post(f"{BASE_URL}/api/token", data={"username": email, "password": "test123"}, timeout=10)
        if r.status_code == 200:
            token = r.json()["access_token"]
            write_log(f"[PASS] Token: {token[:30]}...")
            tests_passed += 1
        else:
            write_log(f"[FAIL] Status: {r.status_code}")
            token = None
    except Exception as e:
        write_log(f"[FAIL] Error: {e}")
        token = None
    
    # Test 4: Gene Analysis
    if token:
        tests_total += 1
        write_log("\n[4] Testing Gene Analysis (TP53)...")
        try:
            headers = {"Authorization": f"Bearer {token}"}
            r = requests.post(f"{BASE_URL}/api/analyze/gene", json={"query": "TP53"}, headers=headers, timeout=30)
            if r.status_code == 200:
                result = r.json()
                write_log(f"[PASS] Gene Analysis")
                write_log(f"   Mutations: {result['summary']['total_mutations']}")
                write_log(f"   Hotspots: {result['summary']['hotspot_count']}")
                write_log(f"   Predictions: {len(result['predictions'])}")
                tests_passed += 1
            else:
                write_log(f"[FAIL] Status: {r.status_code}")
        except Exception as e:
            write_log(f"[FAIL] Error: {e}")
    
    # Summary
    write_log(f"\n{'='*60}")
    write_log(f"SUMMARY: {tests_passed}/{tests_total} tests passed")
    write_log(f"Success Rate: {(tests_passed/tests_total*100):.0f}%")
    
    if tests_passed == tests_total:
        write_log("\n>>> ALL TESTS PASSED! <<<")
    else:
        write_log(f"\n>>> {tests_total - tests_passed} test(s) failed <<<")
    
    write_log(f"\nFull results saved to: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()
