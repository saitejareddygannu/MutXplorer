import requests
import json

print("=" * 70)
print(" MUTXPLORER WEBSITE TEST REPORT")
print("=" * 70)
print()

# Test 1: Health Check
print("TEST 1: Health Check Endpoint")
print("-" * 70)
try:
    response = requests.get("http://localhost:5000/health")
    if response.status_code == 200:
        data = response.json()
        print(f"✅ PASS - Server is healthy")
        print(f"   Service: {data.get('service')}")
        print(f"   Version: {data.get('version')}")
        print(f"   Status: {data.get('status')}")
    else:
        print(f"❌ FAIL - Status code: {response.status_code}")
except Exception as e:
    print(f"❌ FAIL - Error: {str(e)}")
print()

# Test 2: User Registration
print("TEST 2: User Registration")
print("-" * 70)
try:
    # Try to register a new user
    reg_data = {
        "email": "testuser2@mutxplorer.com",
        "password": "SecurePass456!"
    }
    response = requests.post(
        "http://localhost:5000/api/register",
        json=reg_data
    )
    if response.status_code == 200:
        user = response.json()
        print(f"✅ PASS - User registered successfully")
        print(f"   User ID: {user.get('id')}")
        print(f"   Email: {user.get('email')}")
    elif response.status_code == 400:
        print(f"⚠️  SKIP - User already exists (expected)")
    else:
        print(f"❌ FAIL - Status code: {response.status_code}")
        print(f"   Error: {response.text}")
except Exception as e:
    print(f"❌ FAIL - Error: {str(e)}")
print()

# Test 3: User Login
print("TEST 3: User Login (Authentication)")
print("-" * 70)
token = None
try:
    login_data = {
        "username": "test@mutxplorer.com",
        "password": "TestPass123!"
    }
    response = requests.post(
        "http://localhost:5000/api/token",
        data=login_data,
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    if response.status_code == 200:
        result = response.json()
        token = result.get("access_token")
        print(f"✅ PASS - Login successful")
        print(f"   Token Type: {result.get('token_type')}")
        print(f"   Token (first 30 chars): {token[:30]}...")
    else:
        print(f"❌ FAIL - Status code: {response.status_code}")
        print(f"   Error: {response.text}")
except Exception as e:
    print(f"❌ FAIL - Error: {str(e)}")
print()

# Test 4: Gene Analysis
print("TEST 4: Gene Analysis (TP53)")
print("-" * 70)
if token:
    try:
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        gene_data = {"query": "TP53"}
        response = requests.post(
            "http://localhost:5000/api/analyze/gene",
            headers=headers,
            json=gene_data,
            timeout=30
        )
        if response.status_code == 200:
            result = response.json()
            print(f"✅ PASS - Gene analysis completed")
            print(f"   Gene Name: {result.get('gene_info', {}).get('name', 'Unknown')}")
            print(f"   Total Mutations: {result.get('summary', {}).get('total_mutations', 0)}")
            print(f"   Hotspot Count: {result.get('summary', {}).get('hotspot_count', 0)}")
            print(f"   Predictions: {len(result.get('predictions', []))} variants")
            print(f"   SHAP Values: {len(result.get('shap_values', []))} entries")
            print(f"   Feature Names: {len(result.get('feature_names', []))} features")
            has_summary = len(result.get('biomed_summary', '')) > 0
            print(f"   BioMed Summary: {'✅ Generated' if has_summary else '❌ Missing'}")
        else:
            print(f"❌ FAIL - Status code: {response.status_code}")
            print(f"   Error: {response.text[:200]}")
    except Exception as e:
        print(f"❌ FAIL - Error: {str(e)}")
else:
    print("⏭️  SKIP - No authentication token available")
print()

# Test 5: VCF File Analysis (simulated)
print("TEST 5: VCF File Upload Endpoint")
print("-" * 70)
if token:
    try:
        # Check if example VCF exists
        import os
        vcf_path = "example/sample.vcf"
        if os.path.exists(vcf_path):
            headers = {"Authorization": f"Bearer {token}"}
            with open(vcf_path, 'rb') as f:
                files = {'file': ('sample.vcf', f, 'text/plain')}
                response = requests.post(
                    "http://localhost:5000/api/analyze/vcf",
                    headers=headers,
                    files=files,
                    timeout=30
                )
            if response.status_code == 200:
                result = response.json()
                print(f"✅ PASS - VCF analysis completed")
                print(f"   Total Mutations: {result.get('summary', {}).get('total_mutations', 0)}")
                print(f"   Hotspot Count: {result.get('summary', {}).get('hotspot_count', 0)}")
            else:
                print(f"❌ FAIL - Status code: {response.status_code}")
                print(f"   Error: {response.text[:200]}")
        else:
            print(f"⏭️  SKIP - No sample VCF file found at {vcf_path}")
    except Exception as e:
        print(f"❌ FAIL - Error: {str(e)}")
else:
    print("⏭️  SKIP - No authentication token available")
print()

# Test 6: Cache Stats
print("TEST 6: Cache Statistics")
print("-" * 70)
if token:
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(
            "http://localhost:5000/api/cache/stats",
            headers=headers
        )
        if response.status_code == 200:
            result = response.json()
            stats = result.get('cache_stats', {})
            print(f"✅ PASS - Cache stats retrieved")
            print(f"   Hits: {stats.get('hits', 0)}")
            print(f"   Misses: {stats.get('misses', 0)}")
            print(f"   Size: {stats.get('size', 0)} entries")
        else:
            print(f"❌ FAIL - Status code: {response.status_code}")
    except Exception as e:
        print(f"❌ FAIL - Error: {str(e)}")
else:
    print("⏭️  SKIP - No authentication token available")
print()

print("=" * 70)
print(" END OF TEST REPORT")
print("=" * 70)
