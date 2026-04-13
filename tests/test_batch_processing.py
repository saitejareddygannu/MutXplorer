# Testing Batch Processing Endpoint

import requests
import os

print("=" * 60)
print("TESTING BATCH VCF PROCESSING")
print("=" * 60)

# Login first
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
    print("\n✅ Login successful")
else:
    print(f"\n❌ Login failed: {login_response.status_code}")
    exit(1)

# Prepare files for batch upload
vcf_files = []
sample_dir = "example/vcf_samples"

for filename in os.listdir(sample_dir):
    if filename.endswith('.vcf'):
        filepath = os.path.join(sample_dir, filename)
        vcf_files.append(('files', (filename, open(filepath, 'rb'), 'text/plain')))

if len(vcf_files) == 0:
    print("\n❌ No VCF files found in example/vcf_samples/")
    exit(1)

print(f"\n📁 Found {len(vcf_files)} VCF files")
for _, (fname, _, _) in vcf_files:
    print(f"   - {fname}")

# Test batch processing
print("\n🔬 Testing batch processing endpoint...")

try:
    response = requests.post(
        "http://localhost:5000/api/analyze/batch",
        headers={"Authorization": f"Bearer {token}"},
        files=vcf_files,
        timeout=60
    )
    
    print(f"\nResponse Status: {response.status_code}")
    
    if response.status_code == 200:
        result = response.json()
        
        print("\n✅ BATCH PROCESSING SUCCESSFUL!")
        print("=" * 60)
        print("\n📊 Batch Summary:")
        summary = result['batch_summary']
        print(f"  Total Files: {summary['total_files']}")
        print(f"  Successful: {summary['successful']}")
        print(f"  Failed: {summary['failed']}")
        print(f"  Total Mutations: {summary['total_mutations']}")
        print(f"  Total Hotspots: {summary['total_hotspots']}")
        print(f"  Average Hotspot %: {summary.get('average_hotspot_percentage', 0)}%")
        
        print("\n📄 Individual Results:")
        for r in result['results']:
            status_icon = "✅" if r['status'] == 'success' else "❌"
            print(f"\n  {status_icon} {r['filename']}")
            if r['status'] == 'success':
                print(f"     Gene: {r['gene']}")
                print(f"     Mutations: {r['mutations_count']}")
                print(f"     Hotspots: {r['hotspots_count']} ({r.get('hotspot_percentage', 0)}%)")
            else:
                print(f"     Error: {r.get('error', 'Unknown')}")
        
        print("\n" + "=" * 60)
        print("✅ PHASE 5 VERIFICATION COMPLETE!")
        print("=" * 60)
    else:
        print(f"\n❌ Batch processing failed: {response.text[:200]}")
        
except Exception as e:
    print(f"\n❌ Error: {e}")

finally:
    # Close file handles
    for _, (_, fh, _) in vcf_files:
        fh.close()
