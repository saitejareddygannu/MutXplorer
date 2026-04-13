"""
Testing Suite for MutXplorer
Unit and integration tests for core functionality
"""

import unittest
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from modules.database import DatabaseManager
from modules.feature_engineer import FeatureEngineer
from modules.ml_models import MLPredictor
from modules.cache_manager import CacheManager
import pandas as pd
import numpy as np


class TestDatabaseManager(unittest.TestCase):
    """Test database operations"""
    
    def setUp(self):
        """Set up test database"""
        os.environ['DATABASE_URL'] = 'sqlite:///test_mutxplorer.db'
        self.db = DatabaseManager()
    
    def tearDown(self):
        """Clean up test database"""
        if os.path.exists('test_mutxplorer.db'):
            os.remove('test_mutxplorer.db')
    
    def test_database_initialization(self):
        """Test database table creation"""
        self.db.initialize_database()
        self.db.connect()
        
        # Check if tables exist
        cursor = self.db.connection.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in cursor.fetchall()]
        
        self.assertIn('users', tables)
        self.assertIn('mutations', tables)
        self.assertIn('clinvar_annotations', tables)
        self.assertIn('analysis_history', tables)
        
        self.db.disconnect()
    
    def test_save_and_retrieve_analysis(self):
        """Test saving and retrieving user analysis"""
        self.db.initialize_database()
        self.db.connect()
        
        # Save analysis
        self.db.save_analysis(
            user_id=1,
            gene_name="TP53",
            analysis_type="gene",
            total_mutations=10,
            hotspot_count=3,
            results_json='{"test": "data"}'
        )
        
        # Retrieve analysis
        analyses = self.db.get_user_analyses(user_id=1, limit=10)
        self.assertEqual(len(analyses), 1)
        
        self.db.disconnect()


class TestFeatureEngineer(unittest.TestCase):
    """Test feature engineering"""
    
    def setUp(self):
        self.engineer = FeatureEngineer()
    
    def test_gc_content_calculation(self):
        """Test GC content calculation"""
        sequence = "ATGCATGC"
        gc_content = self.engineer._calculate_gc_content(sequence)
        self.assertEqual(gc_content, 0.5)
    
    def test_kmer_frequency(self):
        """Test k-mer frequency calculation"""
        sequence = "ATGATG"
        kmer_freq = self.engineer._calculate_kmer_frequency(sequence, k=3)
        self.assertIn('ATG', kmer_freq)
        self.assertEqual(kmer_freq['ATG'], 0.5)  # ATG appears 2 times in 4 possible 3-mers
    
    def test_extract_features(self):
        """Test feature extraction from mutations"""
        mutations = [
            {
                'chromosome': '17',
                'position': 7673802,
                'reference_allele': 'C',
                'alternate_allele': 'T',
                'quality': 50,
                'allele_frequency': 0.001
            }
        ]
        gene_info = {'name': 'TP53', 'chromosome': '17'}
        
        # This will make API calls, so we skip in unit tests
        # features_df = self.engineer.extract_features(mutations, gene_info)
        # self.assertIsInstance(features_df, pd.DataFrame)


class TestMLPredictor(unittest.TestCase):
    """Test machine learning models"""
    
    def setUp(self):
        self.predictor = MLPredictor()
    
    def test_model_training(self):
        """Test model training"""
        # Create dummy data
        X = pd.DataFrame(np.random.randn(100, 10), columns=[f'feature_{i}' for i in range(10)])
        y = pd.Series(np.random.choice([0, 1], size=100))
        
        # Train models
        results = self.predictor.train_models(X, y)
        
        self.assertIn('random_forest', results)
        self.assertIn('xgboost', results)
        self.assertIn('accuracy', results['random_forest'])
    
    def test_prediction(self):
        """Test making predictions"""
        # Create and train on dummy data
        X_train = pd.DataFrame(np.random.randn(100, 10), columns=[f'feature_{i}' for i in range(10)])
        y_train = pd.Series(np.random.choice([0, 1], size=100))
        self.predictor.train_models(X_train, y_train)
        
        # Make predictions
        X_test = pd.DataFrame(np.random.randn(10, 10), columns=[f'feature_{i}' for i in range(10)])
        results = self.predictor.predict_hotspots(X_test)
        
        self.assertIn('predictions', results)
        self.assertIn('probabilities', results)
        self.assertEqual(len(results['predictions']), 10)


class TestCacheManager(unittest.TestCase):
    """Test caching functionality"""
    
    def setUp(self):
        self.cache = CacheManager(cache_dir="data/test_cache", ttl_hours=1)
    
    def tearDown(self):
        """Clean up test cache"""
        self.cache.clear_all()
        if os.path.exists("data/test_cache"):
            os.rmdir("data/test_cache")
    
    def test_cache_set_and_get(self):
        """Test setting and getting cache"""
        test_data = {'gene': 'TP53', 'mutations': 10}
        
        # Set cache
        success = self.cache.set('test_key', test_data)
        self.assertTrue(success)
        
        # Get cache
        cached_data = self.cache.get('test_key')
        self.assertEqual(cached_data, test_data)
    
    def test_cache_miss(self):
        """Test cache miss"""
        result = self.cache.get('nonexistent_key')
        self.assertIsNone(result)
    
    def test_cache_delete(self):
        """Test cache deletion"""
        self.cache.set('test_key', {'data': 'test'})
        success = self.cache.delete('test_key')
        self.assertTrue(success)
        
        result = self.cache.get('test_key')
        self.assertIsNone(result)
    
    def test_cache_stats(self):
        """Test cache statistics"""
        self.cache.set('key1', {'data': 'test1'})
        self.cache.set('key2', {'data': 'test2'})
        
        stats = self.cache.get_stats()
        self.assertEqual(stats['total_entries'], 2)
        self.assertGreater(stats['total_size_bytes'], 0)


class TestIntegration(unittest.TestCase):
    """Integration tests for end-to-end workflows"""
    
    def test_full_analysis_pipeline(self):
        """Test complete analysis pipeline"""
        # This would test the full workflow from mutation input to prediction
        # Skipped for now as it requires API access
        pass


def run_tests():
    """Run all tests"""
    # Create test suite
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestDatabaseManager))
    suite.addTests(loader.loadTestsFromTestCase(TestFeatureEngineer))
    suite.addTests(loader.loadTestsFromTestCase(TestMLPredictor))
    suite.addTests(loader.loadTestsFromTestCase(TestCacheManager))
    suite.addTests(loader.loadTestsFromTestCase(TestIntegration))
    
    # Run tests
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
