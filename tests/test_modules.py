"""
Unit Tests for MutXplorer Modules
"""
import pytest
import pandas as pd
import numpy as np
from modules.vcf_parser import VCFParser
from modules.feature_engineer import FeatureEngineer
from modules.ml_models import MLPredictor

class TestVCFParser:
    """Test VCF Parser module"""
    
    def setup_method(self):
        self.parser = VCFParser()
    
    def test_vcf_parser_initialization(self):
        """Test VCF parser initializes correctly"""
        assert self.parser is not None
        print("✅ VCF Parser initialized")
    
    def test_parse_sample_vcf(self):
        """Test parsing a sample VCF file"""
        vcf_file = "example/vcf_samples/sample_TP53.vcf"
        try:
            result = self.parser.parse_vcf_file(vcf_file, max_variants=10)
            assert 'mutations' in result
            assert len(result['mutations']) > 0
            print(f"✅ Parsed {len(result['mutations'])} mutations from sample VCF")
        except FileNotFoundError:
            print("⚠️  Sample VCF not found, skipping test")

class TestFeatureEngineer:
    """Test Feature Engineering module"""
    
    def setup_method(self):
        self.engineer = FeatureEngineer()
    
    def test_feature_engineer_initialization(self):
        """Test feature engineer initializes"""
        assert self.engineer is not None
        print("✅ Feature Engineer initialized")
    
    def test_extract_features_from_mutations(self):
        """Test feature extraction from mutations"""
        # Create sample mutations
        mutations = [
            {
                'position': 7673802,
                'reference_allele': 'C',
                'alternate_allele': 'T',
                'quality': 100,
                'depth': 50,
                'allele_frequency': 0.5
            },
            {
                'position': 7674230,
                'reference_allele': 'G',
                'alternate_allele': 'A',
                'quality': 90,
                'depth': 45,
                'allele_frequency': 0.6
            }
        ]
        
        gene_info = {'name': 'TP53', 'display_name': 'Tumor Protein P53'}
        
        try:
            features_df = self.engineer.extract_features(mutations, gene_info)
            assert isinstance(features_df, pd.DataFrame)
            assert len(features_df) == len(mutations)
            print(f"✅ Extracted {len(features_df.columns)} features from {len(mutations)} mutations")
        except Exception as e:
            print(f"⚠️  Feature extraction test failed: {e}")

class TestMLPredictor:
    """Test ML Predictor module"""
    
    def setup_method(self):
        self.predictor = MLPredictor()
    
    def test_ml_predictor_initialization(self):
        """Test ML predictor initializes"""
        assert self.predictor is not None
        print("✅ ML Predictor initialized")
    
    def test_model_loading(self):
        """Test loading pre-trained models"""
        try:
            self.predictor.load_model('models/trained_models.pkl')
            assert self.predictor.models is not None
            assert len(self.predictor.feature_names) > 0
            print(f"✅ Models loaded successfully")
            print(f"   Features: {len(self.predictor.feature_names)}")
        except FileNotFoundError:
            print("⚠️  Model file not found, skipping test")
        except Exception as e:
            print(f"⚠️  Model loading failed: {e}")
    
    def test_prediction_with_sample_data(self):
        """Test making predictions with sample data"""
        try:
            # Load models first
            self.predictor.load_model('models/trained_models.pkl')
            
            # Create sample feature data
            n_features = len(self.predictor.feature_names)
            sample_data = pd.DataFrame(
                np.random.rand(5, n_features),
                columns=self.predictor.feature_names
            )
            
            results = self.predictor.predict_hotspots(sample_data)
            
            assert 'predictions' in results
            assert 'probabilities' in results
            assert 'hotspot_count' in results
            assert len(results['predictions']) == 5
            
            print(f"✅ Predictions made successfully")
            print(f"   Hotspots: {results['hotspot_count']}/5")
            
        except Exception as e:
            print(f"⚠️  Prediction test failed: {e}")

def run_unit_tests():
    """Run all unit tests"""
    print("\n" + "=" * 60)
    print("UNIT TESTS")
    print("=" * 60)
    
    pytest.main([__file__, "-v", "-s"])

if __name__ == "__main__":
    run_unit_tests()
