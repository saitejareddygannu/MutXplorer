import requests
import json

print("=" * 60)
print("TESTING GENE ANALYSIS API")
print("=" * 60)

# Step 1: Login
print("\n1. Logging in...")
login_response = requests.post(
    "http://localhost:5000/api/token",
    data={
        "username": "test@mutxplorer.com",
        "password": "TestPass123!"
    },
    headers={"Content-Type": "application/x-www-form-urlencoded"}
)

if login_response.status_code == 200:
    token = login_response.json()["access_token"]
    print(f"✅ Login successful!")
    print(f"   Token: {token[:30]}...")
else:
    print(f"❌ Login failed: {login_response.status_code}")
    print(f"   Error: {login_response.text}")
    exit(1)

# Step 2: Test Gene Analysis
print("\n2. Testing gene analysis for TP53...")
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

print(f"   Status Code: {response.status_code}")

if response.status_code == 200:
    result = response.json()
    print("\n✅ GENE ANALYSIS SUCCESSFUL!")
    print("=" * 60)
    print(f"\n📊 Results Summary:")
    print(f"  - Gene: {result.get('gene_info', {}).get('name', 'Unknown')}")
    print(f"  - Total Mutations: {result.get('summary', {}).get('total_mutations', 0)}")
    print(f"  - Hotspot Count: {result.get('summary', {}).get('hotspot_count', 0)}")
    print(f"  - Predictions: {len(result.get('predictions', []))} variants")
    print(f"  - SHAP Values: {'✅ Included' if result.get('shap_values') else '❌ Missing'}")
    print(f"  - Feature Names: {len(result.get('feature_names', []))} features")
    
    has_summary = len(result.get('biomed_summary', '')) > 0
    print(f"  - BioMed Summary: {'✅ Generated' if has_summary else '❌ Missing'}")
    
    if has_summary:
        print(f"\n📝 BioMed Summary Preview:")
        print(f"   {result.get('biomed_summary', '')[:200]}...")
    
    print("\n" + "=" * 60)
    print("✅ PHASE 2 COMPLETE - ML MODELS WORKING!")
    print("=" * 60)
else:
    print(f"\n❌ Gene analysis failed!")
    print(f"   Error: {response.text[:500]}")
    exit(1)
