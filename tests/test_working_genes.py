# Test with Genes that Exist in Database
import requests

BASE_URL = "http://localhost:8000"

# Register/Login
login_data = {
    "username": "test@mutxplorer.com",
    "password": "TestPass123"
}
response = requests.post(
    f"{BASE_URL}/api/token",
    data=login_data,
    headers={"Content-Type": "application/x-www-form-urlencoded"}
)

if response.status_code != 200:
    # Register first
    requests.post(f"{BASE_URL}/api/register", json={"email": "test@mutxplorer.com", "password": "TestPass123"})
    response = requests.post(f"{BASE_URL}/api/token", data=login_data, headers={"Content-Type": "application/x-www-form-urlencoded"})

token = response.json()["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# Test genes that exist in database
genes = ["KRAS", "EGFR", "BRAF", "PIK3CA"]

print("=" * 70)
print("Testing Genes with Real Database Data")
print("=" * 70)

for gene in genes:
    print(f"\n📊 Testing {gene}...")
    response = requests.get(f"{BASE_URL}/api/analyze/gene?gene_name={gene}", headers=headers)
    
    if response.status_code == 200:
        result = response.json()
        print(f"  ✅ Status: 200 OK")
        print(f"  • Mutations from DB: {result.get('total_mutations', 0)}")
        print(f"  • Pathogenic: {result.get('pathogenic_count', 0)}")
        print(f"  • ML Predictions: {len(result.get('predictions', []))}")
    else:
        print(f"  ❌ Failed: {response.status_code}")
        print(f"  Error: {response.text[:200]}")

# Test benchmark endpoint
print(f"\n📊 Testing Benchmark Endpoint...")
response = requests.get(f"{BASE_URL}/api/model/benchmark", headers=headers)
print(f"  Status: {response.status_code}")
if response.status_code == 200:
    metrics = response.json()
    print(f"  ✅ Benchmark working!")
    print(f"  • Gene: {metrics.get('gene', 'N/A')}")
    print(f"  • Accuracy: {metrics.get('accuracy', 0):.3f}")
else:
    print(f"  ❌ Error: {response.text[:200]}")

print("\n" + "=" * 70)
