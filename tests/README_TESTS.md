# Gene-Agnostic Backend Tests

## Quick Start

### Install Dependencies
```bash
pip install pytest pytest-cov
```

### Run All Tests
```bash
# Run all tests with verbose output
pytest tests/test_gene_agnostic_analysis.py -v

# Run with coverage report
pytest tests/test_gene_agnostic_analysis.py -v --cov=modules --cov=main

# Run specific test class
pytest tests/test_gene_agnostic_analysis.py::TestGeneAgnosticAnalysis -v

# Run specific test
pytest tests/test_gene_agnostic_analysis.py::TestGeneAgnosticAnalysis::test_known_gene_tp53 -v
```

## Test Categories

### 1. Gene-Agnostic Analysis Tests
Tests that the system works for ANY gene name without hardcoded logic.

```bash
pytest tests/test_gene_agnostic_analysis.py::TestGeneAgnosticAnalysis -v
```

**Tests:**
- ✅ Known genes (TP53, BRCA1, KRAS, ATM)
- ✅ Unknown gene returns no_data
- ✅ Different genes return different results

### 2. Hotspot Detection Tests
Tests that hotspots are calculated dynamically and correctly.

```bash
pytest tests/test_gene_agnostic_analysis.py::TestHotspotDetection -v
```

**Tests:**
- ✅ Dynamic calculation from position recurrence
- ✅ Adaptive threshold (5 for large, 2 for small datasets)
- ✅ Hotspot count > 0 when clustering exists

### 3. Database Integration Tests
Tests that database queries execute and return real data.

```bash
pytest tests/test_gene_agnostic_analysis.py::TestDatabaseIntegration -v
```

**Tests:**
- ✅ Database queries execute successfully
- ✅ Gene normalization (case-insensitive)
- ✅ No hardcoded gene filters

### 4. Metrics Aggregation Tests
Tests that metrics have required fields and correct structure.

```bash
pytest tests/test_gene_agnostic_analysis.py::TestMetricsAggregation -v
```

**Tests:**
- ✅ Required fields present
- ✅ Excluded fields absent (VUS, avg recurrence)
- ✅ Chromosome distribution calculated

### 5. BioGPT Summary Tests
Tests that summaries are gene-agnostic and professional.

```bash
pytest tests/test_gene_agnostic_analysis.py::TestBioGPTSummary -v
```

**Tests:**
- ✅ Summary is gene-agnostic (no hardcoded examples)
- ✅ Handles no hotspots gracefully
- ✅ Acknowledges limited data

## Manual Testing

### Test Database Queries Directly

```python
from modules.database import DatabaseManager

db = DatabaseManager()

# Test gene query
mutations = db.get_mutations_by_gene("TP53", limit=50)
print(f"TP53 mutations: {len(mutations)}")

# Test hotspot calculation
mutations, hotspot_data = db.get_mutations_with_hotspots("TP53", limit=200)
print(f"Hotspot count: {hotspot_data['hotspot_count']}")
print(f"Hotspot percentage: {hotspot_data['hotspot_percentage']}%")
print(f"Threshold: {hotspot_data['threshold_used']}")
```

### Test API Endpoints

```bash
# Start the server
uvicorn main:app --reload

# Test gene analysis (requires authentication)
curl -X GET "http://localhost:8000/api/analyze/gene?gene_name=TP53" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Test with different genes
curl -X GET "http://localhost:8000/api/analyze/gene?gene_name=BRCA1" \
  -H "Authorization: Bearer YOUR_TOKEN"

# Test unknown gene
curl -X GET "http://localhost:8000/api/analyze/gene?gene_name=FAKEGENE" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Test BioGPT Summary

```python
from modules.biogpt_wrapper import get_biogpt_generator

biogpt = get_biogpt_generator()

results = {
    'gene_info': {'name': 'TP53', 'display_name': 'TP53'},
    'summary': {
        'total_mutations': 150,
        'pathogenic_count': 60,
        'benign_count': 70,
        'hotspot_count': 8,
        'hotspot_percentage': 5.33,
        'chromosome_distribution': {'17': 150},
        'shap_top_features': [
            {'name': 'conservation_score', 'importance': 0.34, 'direction': 'increases'},
            {'name': 'allele_frequency', 'importance': 0.28, 'direction': 'decreases'}
        ]
    }
}

summary = biogpt.generate_summary(results)
print(summary)
```

## Expected Test Results

### All Tests Passing
```
tests/test_gene_agnostic_analysis.py::TestGeneAgnosticAnalysis::test_known_gene_tp53 PASSED
tests/test_gene_agnostic_analysis.py::TestGeneAgnosticAnalysis::test_known_gene_brca1 PASSED
tests/test_gene_agnostic_analysis.py::TestGeneAgnosticAnalysis::test_known_gene_kras PASSED
tests/test_gene_agnostic_analysis.py::TestGeneAgnosticAnalysis::test_known_gene_atm PASSED
tests/test_gene_agnostic_analysis.py::TestGeneAgnosticAnalysis::test_unknown_gene_returns_no_data PASSED
tests/test_gene_agnostic_analysis.py::TestGeneAgnosticAnalysis::test_different_genes_return_different_results PASSED
tests/test_gene_agnostic_analysis.py::TestHotspotDetection::test_hotspot_calculation_dynamic PASSED
tests/test_gene_agnostic_analysis.py::TestHotspotDetection::test_hotspot_threshold_adaptive PASSED
tests/test_gene_agnostic_analysis.py::TestDatabaseIntegration::test_database_query_executes PASSED
tests/test_gene_agnostic_analysis.py::TestDatabaseIntegration::test_gene_normalization PASSED
tests/test_gene_agnostic_analysis.py::TestDatabaseIntegration::test_no_hardcoded_gene_filters PASSED
tests/test_gene_agnostic_analysis.py::TestMetricsAggregation::test_metrics_structure PASSED
tests/test_gene_agnostic_analysis.py::TestMetricsAggregation::test_chromosome_distribution PASSED
tests/test_gene_agnostic_analysis.py::TestBioGPTSummary::test_summary_is_gene_agnostic PASSED
tests/test_gene_agnostic_analysis.py::TestBioGPTSummary::test_summary_handles_no_hotspots PASSED
tests/test_gene_agnostic_analysis.py::TestBioGPTSummary::test_summary_handles_limited_data PASSED

======================== 16 passed in 5.23s ========================
```

## Troubleshooting

### Authentication Errors (401)
If tests fail with 401 errors, you need to mock authentication:

```python
# In conftest.py
import pytest
from fastapi.testclient import TestClient
from main import app, get_current_user

@pytest.fixture
def client():
    def override_get_current_user():
        return {"id": 1, "email": "test@example.com"}
    
    app.dependency_overrides[get_current_user] = override_get_current_user
    return TestClient(app)
```

### Database Connection Errors
Ensure database is initialized:

```python
from modules.database import DatabaseManager

db = DatabaseManager()
db.initialize_database()
```

### Missing Test Data
If tests fail due to missing data, populate ClinVar:

```bash
python backend/data_ingestion/clinvar_loader.py
```

## Continuous Integration

### GitHub Actions Example

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.9'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
          pip install pytest pytest-cov
      - name: Run tests
        run: pytest tests/test_gene_agnostic_analysis.py -v --cov
```

## Coverage Goals

- **Target:** 80% code coverage
- **Critical paths:** 100% coverage
  - Database queries
  - Hotspot calculation
  - Metrics aggregation
  - API endpoints

## Next Steps

1. Run all tests: `pytest tests/test_gene_agnostic_analysis.py -v`
2. Check coverage: `pytest tests/test_gene_agnostic_analysis.py --cov=modules --cov=main`
3. Fix any failing tests
4. Add integration tests for VCF upload
5. Add performance tests for large datasets

---

**Last Updated:** February 17, 2026  
**Test Suite Version:** 1.0.0
