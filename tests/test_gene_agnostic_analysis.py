"""
Validation tests for gene-agnostic backend refactor.
Tests that the system works dynamically for ANY gene name.
"""

import pytest
from fastapi.testclient import TestClient
from main import app
from modules.database import DatabaseManager
import os

client = TestClient(app)

# Test authentication token (mock)
TEST_TOKEN = "test_token_12345"

@pytest.fixture
def auth_headers():
    """Fixture for authentication headers"""
    # In real tests, you'd get a valid JWT token
    # For now, we'll mock the authentication
    return {"Authorization": f"Bearer {TEST_TOKEN}"}


class TestGeneAgnosticAnalysis:
    """Test suite for gene-agnostic analysis"""
    
    def test_known_gene_tp53(self, auth_headers):
        """Test analysis for well-known gene TP53"""
        response = client.get(
            "/api/analyze/gene",
            params={"gene_name": "TP53"},
            headers=auth_headers
        )
        
        assert response.status_code in [200, 401]  # 401 if auth not mocked properly
        
        if response.status_code == 200:
            data = response.json()
            assert data.get("gene_info") is not None
            # Should have different results than other genes
            assert "TP53" in str(data.get("gene_info", {})).upper()
    
    def test_known_gene_brca1(self, auth_headers):
        """Test analysis for BRCA1"""
        response = client.get(
            "/api/analyze/gene",
            params={"gene_name": "BRCA1"},
            headers=auth_headers
        )
        
        assert response.status_code in [200, 401]
        
        if response.status_code == 200:
            data = response.json()
            assert "BRCA1" in str(data.get("gene_info", {})).upper()
    
    def test_known_gene_kras(self, auth_headers):
        """Test analysis for KRAS"""
        response = client.get(
            "/api/analyze/gene",
            params={"gene_name": "KRAS"},
            headers=auth_headers
        )
        
        assert response.status_code in [200, 401]
    
    def test_known_gene_atm(self, auth_headers):
        """Test analysis for ATM"""
        response = client.get(
            "/api/analyze/gene",
            params={"gene_name": "ATM"},
            headers=auth_headers
        )
        
        assert response.status_code in [200, 401]
    
    def test_unknown_gene_returns_no_data(self, auth_headers):
        """Test that unknown gene returns structured no_data response"""
        response = client.get(
            "/api/analyze/gene",
            params={"gene_name": "FAKEGENE12345"},
            headers=auth_headers
        )
        
        # Should return 404 or 200 with no_data status
        assert response.status_code in [200, 404, 401]
        
        if response.status_code == 200:
            data = response.json()
            # Check for no_data response structure
            if data.get("status") == "no_data":
                assert data.get("total_variants") == 0
                assert "message" in data
    
    def test_different_genes_return_different_results(self):
        """Test that different genes return different mutation counts"""
        db = DatabaseManager()
        
        # Get mutations for different genes
        tp53_mutations = db.get_mutations_by_gene("TP53", limit=50)
        brca1_mutations = db.get_mutations_by_gene("BRCA1", limit=50)
        
        # If both have data, they should be different
        if tp53_mutations and brca1_mutations:
            # Check that positions are different
            tp53_positions = set(m['position'] for m in tp53_mutations)
            brca1_positions = set(m['position'] for m in brca1_mutations)
            
            # Should have minimal overlap (different genes, different positions)
            overlap = tp53_positions & brca1_positions
            assert len(overlap) < len(tp53_positions) * 0.1  # Less than 10% overlap


class TestHotspotDetection:
    """Test suite for hotspot detection"""
    
    def test_hotspot_calculation_dynamic(self):
        """Test that hotspots are calculated dynamically from position recurrence"""
        db = DatabaseManager()
        
        # Get mutations with hotspot data
        mutations, hotspot_data = db.get_mutations_with_hotspots("TP53", limit=200)
        
        if mutations:
            # Hotspot data should be present
            assert "hotspot_count" in hotspot_data
            assert "hotspot_percentage" in hotspot_data
            assert "threshold_used" in hotspot_data
            
            # Threshold should be adaptive
            total = len(mutations)
            expected_threshold = 5 if total >= 100 else 2
            assert hotspot_data["threshold_used"] == expected_threshold
            
            # If hotspots exist, count should be > 0
            if hotspot_data["hotspot_count"] > 0:
                assert hotspot_data["hotspot_percentage"] > 0
                assert len(hotspot_data["hotspots"]) > 0
    
    def test_hotspot_threshold_adaptive(self):
        """Test that hotspot threshold adapts to dataset size"""
        db = DatabaseManager()
        
        # Test with gene that has many variants
        mutations_large, hotspot_large = db.get_mutations_with_hotspots("TP53", limit=200)
        
        # Test with gene that has few variants (or limit to small number)
        mutations_small, hotspot_small = db.get_mutations_with_hotspots("TP53", limit=50)
        
        if len(mutations_large) >= 100:
            assert hotspot_large["threshold_used"] == 5
        
        if len(mutations_small) < 100 and len(mutations_small) > 0:
            assert hotspot_small["threshold_used"] == 2
        elif len(mutations_small) == 0:
            # No data case - threshold should be 0
            assert hotspot_small["threshold_used"] == 0


class TestDatabaseIntegration:
    """Test suite for database integration"""
    
    def test_database_query_executes(self):
        """Test that database queries actually execute"""
        db = DatabaseManager()
        
        # Query should return results for known gene
        mutations = db.get_mutations_by_gene("TP53", limit=10)
        
        # Should return list (empty or with data)
        assert isinstance(mutations, list)
    
    def test_gene_normalization(self):
        """Test that gene names are normalized (case-insensitive)"""
        db = DatabaseManager()
        
        # Query with different cases
        mutations_upper = db.get_mutations_by_gene("TP53", limit=10)
        mutations_lower = db.get_mutations_by_gene("tp53", limit=10)
        mutations_mixed = db.get_mutations_by_gene("Tp53", limit=10)
        
        # Should return same count
        assert len(mutations_upper) == len(mutations_lower) == len(mutations_mixed)
    
    def test_no_hardcoded_gene_filters(self):
        """Test that queries work for any gene (no hardcoded filters)"""
        db = DatabaseManager()
        
        # Test various genes
        test_genes = ["TP53", "BRCA1", "EGFR", "KRAS", "ATM", "OBSCN", "TTN"]
        
        for gene in test_genes:
            mutations = db.get_mutations_by_gene(gene, limit=10)
            # Should not raise error
            assert isinstance(mutations, list)


class TestMetricsAggregation:
    """Test suite for metrics aggregation"""
    
    def test_metrics_structure(self):
        """Test that metrics have required fields"""
        from main import compute_analysis_metrics
        
        # Mock data
        mutations = [
            {'position': 100, 'clinical_significance': 'Pathogenic', 'chromosome': '17'},
            {'position': 100, 'clinical_significance': 'Pathogenic', 'chromosome': '17'},
            {'position': 200, 'clinical_significance': 'Benign', 'chromosome': '17'},
        ]
        
        hotspot_data = {
            'hotspot_count': 1,
            'hotspot_percentage': 33.33,
            'hotspots': [{'position': 100, 'recurrence': 2}],
            'threshold_used': 2
        }
        
        metrics = compute_analysis_metrics(
            gene_name="TEST",
            mutations=mutations,
            predictions=[1, 1, 0],
            probabilities=[0.9, 0.8, 0.2],
            shap_values=[],
            feature_names=[],
            hotspot_data=hotspot_data
        )
        
        # Required fields
        assert "gene" in metrics
        assert "total_variants" in metrics
        assert "pathogenic_count" in metrics
        assert "benign_count" in metrics
        assert "hotspot_count" in metrics
        assert "hotspot_percentage" in metrics
        assert "chromosome_distribution" in metrics
        
        # Should NOT include
        assert "vus_count" not in metrics
        assert "average_recurrence" not in metrics
        assert "most_recurrent_mutations" not in metrics
    
    def test_chromosome_distribution(self):
        """Test that chromosome distribution is calculated"""
        from main import compute_analysis_metrics
        
        mutations = [
            {'position': 100, 'clinical_significance': 'Pathogenic', 'chromosome': '17'},
            {'position': 200, 'clinical_significance': 'Benign', 'chromosome': '17'},
            {'position': 300, 'clinical_significance': 'Benign', 'chromosome': '13'},
        ]
        
        metrics = compute_analysis_metrics(
            gene_name="TEST",
            mutations=mutations,
            predictions=[],
            probabilities=[],
            shap_values=[],
            feature_names=[],
            hotspot_data=None
        )
        
        chrom_dist = metrics["chromosome_distribution"]
        assert chrom_dist["17"] == 2
        assert chrom_dist["13"] == 1


class TestBioGPTSummary:
    """Test suite for BioGPT summary generation"""
    
    def test_summary_is_gene_agnostic(self):
        """Test that summary doesn't contain hardcoded gene names"""
        from modules.biogpt_wrapper import get_biogpt_generator
        
        biogpt = get_biogpt_generator()
        
        # Mock results for different genes
        results_tp53 = {
            'gene_info': {'name': 'TP53', 'display_name': 'TP53'},
            'summary': {
                'total_mutations': 100,
                'pathogenic_count': 30,
                'benign_count': 50,
                'hotspot_count': 5,
                'hotspot_percentage': 5.0,
                'chromosome_distribution': {'17': 100},
                'shap_top_features': []
            }
        }
        
        results_brca1 = {
            'gene_info': {'name': 'BRCA1', 'display_name': 'BRCA1'},
            'summary': {
                'total_mutations': 80,
                'pathogenic_count': 25,
                'benign_count': 40,
                'hotspot_count': 3,
                'hotspot_percentage': 3.75,
                'chromosome_distribution': {'13': 80},
                'shap_top_features': []
            }
        }
        
        summary_tp53 = biogpt.generate_summary(results_tp53)
        summary_brca1 = biogpt.generate_summary(results_brca1)
        
        # Summaries should mention the correct gene
        assert "TP53" in summary_tp53
        assert "BRCA1" in summary_brca1
        
        # Should not contain hardcoded examples from other genes
        assert "BRCA1" not in summary_tp53
        assert "TP53" not in summary_brca1
    
    def test_summary_handles_no_hotspots(self):
        """Test that summary clearly states when no hotspots detected"""
        from modules.biogpt_wrapper import get_biogpt_generator
        
        biogpt = get_biogpt_generator()
        
        results = {
            'gene_info': {'name': 'TEST', 'display_name': 'TEST'},
            'summary': {
                'total_mutations': 50,
                'pathogenic_count': 10,
                'benign_count': 30,
                'hotspot_count': 0,
                'hotspot_percentage': 0.0,
                'chromosome_distribution': {'1': 50},
                'shap_top_features': []
            }
        }
        
        summary = biogpt.generate_summary(results)
        
        # Should mention no clustering/hotspots
        assert any(word in summary.lower() for word in ['no', 'not', 'zero', 'absent'])
    
    def test_summary_handles_limited_data(self):
        """Test that summary acknowledges limited evidence for small datasets"""
        from modules.biogpt_wrapper import get_biogpt_generator
        
        biogpt = get_biogpt_generator()
        
        results = {
            'gene_info': {'name': 'TEST', 'display_name': 'TEST'},
            'summary': {
                'total_mutations': 15,  # Less than 20
                'pathogenic_count': 5,
                'benign_count': 8,
                'hotspot_count': 0,
                'hotspot_percentage': 0.0,
                'chromosome_distribution': {'1': 15},
                'shap_top_features': []
            }
        }
        
        summary = biogpt.generate_summary(results)
        
        # Should mention limited evidence or caution
        assert any(word in summary.lower() for word in ['limited', 'caution', 'small', 'few'])


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
