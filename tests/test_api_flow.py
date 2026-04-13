import requests
import json

# First, login to get a token
login_data = {
    "username": "test@mutxplorer.com",
    "password": "TestPass123!"
}

print("🔐 Logging in...")
response = requests.post(
    "http://localhost:5000/api/token",
    data=login_data,
    headers={"Content-Type": "application/x-www-form-urlencoded"}
)

if response.status_code == 200:
    token = response.json()["access_token"]
    print(f"✅ Login successful! Token: {token[:20]}...")
    
    # Now test gene analysis
    print("\n🧬 Testing Gene Analysis for TP53...")
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    
    gene_data = {"query": "TP53"}
    
    response = requests.post(
        "http://localhost:5000/api/analyze/gene",
        headers=headers,
        json=gene_data
    )
    
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        print("\n✅ Analysis successful!")
        print(f"\n📊 Results Summary:")
        print(f"  - Gene: {result.get('gene_info', {}).get('name', 'Unknown')}")
        print(f"  - Total Mutations: {result.get('summary', {}).get('total_mutations', 0)}")
        print(f"  - Hotspot Count: {result.get('summary', {}).get('hotspot_count', 0)}")
        print(f"  - BioMed Summary Length: {len(result.get('biomed_summary', ''))}")
        print(f"  - Number of Predictions: {len(result.get('predictions', []))}")
        print(f"\n📝 BioMed Summary:")
        print(result.get('biomed_summary', 'No summary available')[:200] + "...")
    else:
        print(f"\n❌ Analysis failed!")
        print(f"Error: {response.text}")
else:
    print(f"❌ Login failed! Status: {response.status_code}")
    print(f"Error: {response.text}")
