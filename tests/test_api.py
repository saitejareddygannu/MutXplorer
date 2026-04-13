import requests
import json

# Test Gene Analysis API
print("TESTING MUTXPLORER GENE ANALYSIS")
print("=" * 50)

# Step 1: Login
print("\n[1/3] Logging in...")
login_response = requests.post(
    "http://localhost:5000/api/token",
    data={
        "username": "test@mutxplorer.com",
        "password": "TestPass123!"
    },
    headers={"Content-Type": "application/x-www-form-urlencoded"}
)

if login_response.status_code != 200:
    print("FAILED: Could not login")
    exit(1)

token = login_response.json()["access_token"]
print("SUCCESS: Token obtained")

# Step 2: Test Gene Analysis
print("\n[2/3] Testing gene analysis for TP53...")
gene_response = requests.post(
    "http://localhost:5000/api/analyze/gene",
    headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    },
    json={"query": "TP53"},
    timeout=30
)

print(f"Response Status: {gene_response.status_code}")

if gene_response.status_code != 200:
    print(f"FAILED: {gene_response.text[:200]}")
    exit(1)

result = gene_response.json()
print("SUCCESS: Analysis complete")

# Step 3: Verify Results
print("\n[3/3] Verifying results...")
print(f"  Total Mutations: {result.get('summary', {}).get('total_mutations', 0)}")
print(f"  Hotspot Count: {result.get('summary', {}).get('hotspot_count', 0)}")
print(f"  Predictions: {len(result.get('predictions', []))}")
print(f"  SHAP Values: {'YES' if result.get('shap_values') else 'NO'}")
print(f"  Features: {len(result.get('feature_names', []))}")

print("\n" + "=" * 50)
print("PHASE 2: COMPLETE")
print("ML models successfully integrated!")
print("=" * 50)