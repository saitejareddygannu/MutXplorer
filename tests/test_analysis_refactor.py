"""
Test suite for the MutXplorer Analysis Pipeline Refactor.
Verifies dynamic gene analysis, hotspot detection, aggregation metrics,
AI summary generation, and SHAP integration for multiple genes.

Usage:
    python tests/test_analysis_refactor.py
    
Requires: Server running at http://localhost:5000
"""

import requests
import json
import sys

BASE_URL = "http://localhost:5000"
TEST_EMAIL = "test_refactor@mutxplorer.com"
TEST_PASSWORD = "TestRefactor123!"


def get_auth_token():
    """Register (if needed) and login to get auth token."""
    # Try register first
    requests.post(f"{BASE_URL}/api/register", json={
        "email": TEST_EMAIL,
        "password": TEST_PASSWORD
    })
    
    # Login
    response = requests.post(f"{BASE_URL}/api/token", data={
        "username": TEST_EMAIL,
        "password": TEST_PASSWORD
    }, headers={"Content-Type": "application/x-www-form-urlencoded"})
    
    if response.status_code != 200:
        print(f"❌ Login failed: {response.status_code} - {response.text}")
        sys.exit(1)
    
    return response.json()["access_token"]


def analyze_gene(token: str, gene_name: str) -> dict:
    """Call the gene analysis API."""
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"{BASE_URL}/api/analyze/gene",
        params={"gene_name": gene_name},
        headers=headers,
        timeout=60
    )
    return {"status_code": response.status_code, "data": response.json() if response.status_code == 200 else response.text}


def validate_response_schema(data: dict, gene_name: str) -> list:
    """Validate the response has all required fields. Returns list of errors."""
    errors = []
    
    # Summary must exist
    summary = data.get("summary")
    if not summary:
        errors.append("Missing 'summary' field")
        return errors
    
    # Required fields in summary
    required_fields = [
        "total_mutations", "pathogenic_count", "benign_count",
        "hotspot_count", "ml_hotspot_count", "hotspot_percentage",
        "top_recurrent_positions", "model_confidence", "shap_top_features"
    ]
    
    for field in required_fields:
        if field not in summary:
            errors.append(f"Missing summary field: '{field}'")
    
    # Numeric validations
    if summary.get("total_mutations", -1) < 0:
        errors.append("total_mutations should be >= 0")
    if summary.get("pathogenic_count", -1) < 0:
        errors.append("pathogenic_count should be >= 0")
    if summary.get("benign_count", -1) < 0:
        errors.append("benign_count should be >= 0")
    if summary.get("hotspot_count", -1) < 0:
        errors.append("hotspot_count should be >= 0")
    
    # Hotspot percentage should be 0-100
    hp = summary.get("hotspot_percentage", -1)
    if hp < 0 or hp > 100:
        errors.append(f"hotspot_percentage out of range: {hp}")
    
    # SHAP top features should be a list
    shap_features = summary.get("shap_top_features", None)
    if shap_features is not None and not isinstance(shap_features, list):
        errors.append(f"shap_top_features should be a list, got {type(shap_features)}")
    
    # Biomed summary must exist and be non-empty
    biomed = data.get("biomed_summary", "")
    if not biomed or len(biomed) < 20:
        errors.append(f"biomed_summary is too short or missing ({len(biomed)} chars)")
    
    # Biomed summary should NOT contain wrong gene names (hardcoded check)
    if gene_name.upper() not in biomed.upper() and "Unknown" not in biomed:
        errors.append(f"biomed_summary does not mention the analyzed gene '{gene_name}'")
    
    return errors


def test_gene(token: str, gene_name: str, expect_data: bool = True):
    """Test a single gene analysis."""
    print(f"\n{'='*60}")
    print(f"  Testing: {gene_name}")
    print(f"{'='*60}")
    
    result = analyze_gene(token, gene_name)
    
    if expect_data:
        if result["status_code"] != 200:
            print(f"  ❌ FAILED - Expected 200, got {result['status_code']}")
            print(f"     Error: {str(result['data'])[:200]}")
            return False
        
        data = result["data"]
        
        # Validate schema
        errors = validate_response_schema(data, gene_name)
        if errors:
            print(f"  ❌ SCHEMA ERRORS:")
            for err in errors:
                print(f"     - {err}")
            return False
        
        # Print summary
        summary = data["summary"]
        print(f"  ✅ Status: 200 OK")
        print(f"  📊 Total Variants:    {summary['total_mutations']}")
        print(f"  🔴 Pathogenic:        {summary['pathogenic_count']}")
        print(f"  🟢 Benign:            {summary['benign_count']}")
        print(f"  🔥 Hotspot Count:     {summary['hotspot_count']}")
        print(f"  🤖 ML Hotspots:       {summary['ml_hotspot_count']}")
        print(f"  📈 Hotspot %:         {summary['hotspot_percentage']}%")
        print(f"  🎯 Model Confidence:  {summary['model_confidence']}")
        print(f"  🔬 Data Source:       {summary.get('data_source', 'N/A')}")
        
        # SHAP features
        shap = summary.get("shap_top_features", [])
        if shap:
            print(f"  📋 Top SHAP Features:")
            for f in shap:
                print(f"     - {f['name']}: importance={f['importance']}, {f['direction']}")
        else:
            print(f"  ⚠️  No SHAP features available")
        
        # AI Summary preview
        biomed = data.get("biomed_summary", "")
        print(f"\n  📝 AI Summary Preview ({len(biomed)} chars):")
        # Show first 300 chars
        preview = biomed[:300].replace('\n', '\n     ')
        print(f"     {preview}...")
        
        return True
    else:
        # Expect 404 for unknown gene
        if result["status_code"] == 404:
            print(f"  ✅ Correctly returned 404 for unknown gene")
            return True
        elif result["status_code"] == 200:
            # Some genes might still get synthetic data - that's OK if summary works
            print(f"  ⚠️  Got 200 (synthetic data fallback), validating schema...")
            data = result["data"]
            errors = validate_response_schema(data, gene_name)
            if errors:
                print(f"  ❌ SCHEMA ERRORS:")
                for err in errors:
                    print(f"     - {err}")
                return False
            print(f"  ✅ Schema valid even with synthetic data")
            return True
        else:
            print(f"  ❌ Unexpected status: {result['status_code']}")
            return False


def main():
    print("=" * 60)
    print("  MutXplorer Analysis Pipeline Refactor - Test Suite")
    print("=" * 60)
    
    # Get auth token
    print("\n🔐 Authenticating...")
    token = get_auth_token()
    print(f"   ✅ Token acquired")
    
    results = {}
    
    # Test 1: ATM (known gene)
    results["ATM"] = test_gene(token, "ATM", expect_data=True)
    
    # Test 2: KRAS (known gene)
    results["KRAS"] = test_gene(token, "KRAS", expect_data=True)
    
    # Test 3: TP53 (common gene)
    results["TP53"] = test_gene(token, "TP53", expect_data=True)
    
    # Test 4: Unknown gene (should return 404 or structured empty response)
    results["NONEXIST_XYZ_FAKEGENE"] = test_gene(token, "NONEXIST_XYZ_FAKEGENE", expect_data=False)
    
    # Summary
    print("\n\n" + "=" * 60)
    print("  TEST RESULTS SUMMARY")
    print("=" * 60)
    
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    
    for gene, success in results.items():
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"  {status}  {gene}")
    
    print(f"\n  {passed}/{total} tests passed")
    
    if passed == total:
        print("\n  🎉 ALL TESTS PASSED!")
    else:
        print("\n  ⚠️  Some tests failed. Review output above.")
    
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
