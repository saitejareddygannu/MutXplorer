"""
TCGA/PCAWG Benchmark Module
Validates MutXplorer model performance against gold-standard cancer genomics datasets
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, Any, List, Optional, Tuple
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, classification_report
)
import json
import os

logger = logging.getLogger(__name__)

class BenchmarkValidator:
    """
    Validates ML model performance against TCGA/PCAWG benchmark datasets.
    Uses known cancer hotspots as ground truth.
    """
    
    def __init__(self):
        """Initialize benchmark validator with known cancer hotspots"""
        self.benchmark_data_dir = "data/benchmarks"
        os.makedirs(self.benchmark_data_dir, exist_ok=True)
        
        # Known cancer hotspots from literature (TCGA/COSMIC/ICGC)
        self.known_hotspots = self._load_known_hotspots()
        
        logger.info("BenchmarkValidator initialized")
    
    def _load_known_hotspots(self) -> Dict[str, List[Dict]]:
        """
        Load known cancer hotspot mutations from curated databases.
        
        Returns:
            Dictionary mapping genes to their hotspot mutations
        """
        # Curated hotspots from TCGA Pan-Cancer analysis
        # Source: https://www.cancer.gov/tcga
        # Cancer Genome Atlas Research Network, Nature 2013
        
        hotspots = {
            'TP53': [
                {'position': 7577548, 'codon': 175, 'type': 'missense', 'cancer_types': ['breast', 'lung', 'colorectal']},
                {'position': 7577538, 'codon': 248, 'type': 'missense', 'cancer_types': ['lung', 'colorectal']},
                {'position': 7577120, 'codon': 273, 'type': 'missense', 'cancer_types': ['breast', 'lung', 'colorectal']},
                {'position': 7578263, 'codon': 245, 'type': 'missense', 'cancer_types': ['breast', 'lung']},
                {'position': 7578406, 'codon': 282, 'type': 'missense', 'cancer_types': ['colorectal', 'lung']},
            ],
            'KRAS': [
                {'position': 25398284, 'codon': 12, 'type': 'missense', 'cancer_types': ['pancreatic', 'colorectal', 'lung']},
                {'position': 25398281, 'codon': 13, 'type': 'missense', 'cancer_types': ['colorectal', 'lung']},
                {'position': 25380275, 'codon': 61, 'type': 'missense', 'cancer_types': ['bladder', 'hematologic']},
                {'position': 25378547, 'codon': 146, 'type': 'missense', 'cancer_types': ['colorectal']},
            ],
            'BRAF': [
                {'position': 140753336, 'codon': 600, 'type': 'missense', 'cancer_types': ['melanoma', 'thyroid', 'colorectal']},
                {'position': 140753335, 'codon': 601, 'type': 'missense', 'cancer_types': ['melanoma']},
            ],
            'PIK3CA': [
                {'position': 178952085, 'codon': 542, 'type': 'missense', 'cancer_types': ['breast', 'colorectal']},
                {'position': 178952086, 'codon': 545, 'type': 'missense', 'cancer_types': ['breast', 'endometrial']},
                {'position': 178936082, 'codon': 1047, 'type': 'missense', 'cancer_types': ['breast', 'colorectal']},
            ],
            'EGFR': [
                {'position': 55249071, 'codon': 858, 'type': 'missense', 'cancer_types': ['lung']},
                {'position': 55242464, 'codon': 790, 'type': 'missense', 'cancer_types': ['lung']},
            ],
            'BRCA1': [
                {'position': 43104121, 'codon': 1751, 'type': 'nonsense', 'cancer_types': ['breast', 'ovarian']},
                {'position': 43106533, 'codon': 1755, 'type': 'frameshift', 'cancer_types': ['breast', 'ovarian']},
            ],
            'BRCA2': [
                {'position': 32936646, 'codon': 2808, 'type': 'frameshift', 'cancer_types': ['breast', 'ovarian']},
            ]
        }
        
        logger.info(f"Loaded {sum(len(v) for v in hotspots.values())} known hotspots across {len(hotspots)} genes")
        return hotspots
    
    def create_benchmark_dataset(
        self, 
        gene: str, 
        num_random_mutations: int = 100
    ) -> Tuple[pd.DataFrame, np.ndarray]:
        """
        Create benchmark dataset with known hotspots + random mutations.
        
        Args:
            gene: Gene symbol (e.g., 'TP53')
            num_random_mutations: Number of random mutations to include
            
        Returns:
            Tuple of (features_df, labels)
        """
        if gene not in self.known_hotspots:
            logger.warning(f"No known hotspots for gene {gene}")
            return pd.DataFrame(), np.array([])
        
        # Get known hotspots for this gene
        hotspots = self.known_hotspots[gene]
        
        # Create mutations list
        mutations = []
        labels = []
        
        # Add known hotspots (label = 1)
        for hotspot in hotspots:
            mutations.append({
                'chromosome': self._get_gene_chromosome(gene),
                'position': hotspot['position'],
                'reference_allele': 'C',  # Simplified
                'alternate_allele': 'T',
                'quality': 60,
                'allele_frequency': 0.01,
                'gene_name': gene
            })
            labels.append(1)  # Hotspot
        
        # Add random mutations from gene region (label = 0)
        for _ in range(num_random_mutations):
            mutations.append({
                'chromosome': self._get_gene_chromosome(gene),
                'position': hotspots[0]['position'] + np.random.randint(-10000, 10000),
                'reference_allele': np.random.choice(['A', 'C', 'G', 'T']),
                'alternate_allele': np.random.choice(['A', 'C', 'G', 'T']),
                'quality': 50,
                'allele_frequency': 0.001,
                'gene_name': gene
            })
            labels.append(0)  # Not a hotspot
        
        logger.info(f"Created benchmark dataset: {len(hotspots)} hotspots + {num_random_mutations} random mutations")
        
        return mutations, np.array(labels)
    
    def validate_model(
        self,
        feature_engineer,
        ml_predictor,
        gene: str = 'TP53'
    ) -> Dict[str, Any]:
        """
        Validate model on benchmark dataset.
        
        Args:
            feature_engineer: FeatureEngineer instance
            ml_predictor: MLPredictor instance
            gene: Gene to benchmark (default: TP53)
            
        Returns:
            Validation metrics dictionary
        """
        logger.info(f"Starting benchmark validation for {gene}...")
        
        # Create benchmark dataset
        mutations, true_labels = self.create_benchmark_dataset(gene)
        
        if not mutations:
            return {'error': f'No benchmark data for {gene}'}
        
        # Extract features
        features_df = feature_engineer.extract_features(mutations, {'gene_name': gene})
        
        if features_df.empty:
            return {'error': 'Feature extraction failed'}
        
        # Make predictions
        predictions_result = ml_predictor.predict_hotspots(features_df)
        predicted_labels = predictions_result['predictions']
        predicted_probs = predictions_result['probabilities']
        
        # Calculate metrics
        metrics = self._calculate_metrics(true_labels, predicted_labels, predicted_probs)
        metrics['gene'] = gene
        metrics['total_mutations'] = len(mutations)
        metrics['true_hotspots'] = int(sum(true_labels))
        metrics['predicted_hotspots'] = int(sum(predicted_labels))
        
        logger.info(f"Benchmark complete - Accuracy: {metrics['accuracy']:.3f}, F1: {metrics['f1_score']:.3f}")
        
        return metrics
    
    def _calculate_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        y_prob: np.ndarray
    ) -> Dict[str, float]:
        """Calculate comprehensive performance metrics"""
        
        metrics = {
            'accuracy': float(accuracy_score(y_true, y_pred)),
            'precision': float(precision_score(y_true, y_pred, zero_division=0)),
            'recall': float(recall_score(y_true, y_pred, zero_division=0)),
            'f1_score': float(f1_score(y_true, y_pred, zero_division=0)),
            'specificity': 0.0,
            'sensitivity': float(recall_score(y_true, y_pred, zero_division=0))  # Same as recall
        }
        
        # Calculate ROC AUC if we have positive class
        if len(np.unique(y_true)) > 1:
            metrics['roc_auc'] = float(roc_auc_score(y_true, y_prob))
        else:
            metrics['roc_auc'] = 0.0
        
        # Confusion matrix
        tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
        metrics['true_positives'] = int(tp)
        metrics['false_positives'] = int(fp)
        metrics['true_negatives'] = int(tn)
        metrics['false_negatives'] = int(fn)
        
        # Specificity (TN / (TN + FP))
        if (tn + fp) > 0:
            metrics['specificity'] = float(tn / (tn + fp))
        
        return metrics
    
    def _get_gene_chromosome(self, gene: str) -> str:
        """Get chromosome for gene"""
        gene_chromosomes = {
            'TP53': '17',
            'KRAS': '12',
            'BRAF': '7',
            'PIK3CA': '3',
            'EGFR': '7',
            'BRCA1': '17',
            'BRCA2': '13'
        }
        return gene_chromosomes.get(gene, '1')
    
    def run_full_benchmark(
        self,
        feature_engineer,
        ml_predictor,
        genes: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Run benchmark on multiple genes.
        
        Args:
            feature_engineer: FeatureEngineer instance
            ml_predictor: MLPredictor instance
            genes: List of genes to benchmark (default: all available)
            
        Returns:
            Aggregate benchmark results
        """
        if genes is None:
            genes = list(self.known_hotspots.keys())
        
        results = {}
        for gene in genes:
            logger.info(f"Benchmarking {gene}...")
            metrics = self.validate_model(feature_engineer, ml_predictor, gene)
            results[gene] = metrics
        
        # Calculate aggregate metrics
        aggregate = self._aggregate_results(results)
        
        return {
            'individual_genes': results,
            'aggregate_metrics': aggregate,
            'benchmark_date': pd.Timestamp.now().isoformat(),
            'total_genes_tested': len(genes)
        }
    
    def _aggregate_results(self, results: Dict[str, Dict]) -> Dict[str, float]:
        """Calculate aggregate metrics across all genes"""
        
        valid_results = [r for r in results.values() if 'error' not in r]
        
        if not valid_results:
            return {}
        
        aggregate = {
            'mean_accuracy': np.mean([r['accuracy'] for r in valid_results]),
            'mean_precision': np.mean([r['precision'] for r in valid_results]),
            'mean_recall': np.mean([r['recall'] for r in valid_results]),
            'mean_f1_score': np.mean([r['f1_score'] for r in valid_results]),
            'mean_roc_auc': np.mean([r['roc_auc'] for r in valid_results]),
            'std_accuracy': np.std([r['accuracy'] for r in valid_results]),
            'std_f1_score': np.std([r['f1_score'] for r in valid_results])
        }
        
        return aggregate


# Quick test
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    validator = BenchmarkValidator()
    
    print("\n=== BENCHMARK VALIDATOR TEST ===")
    print(f"Loaded hotspots for {len(validator.known_hotspots)} genes:")
    for gene, hotspots in validator.known_hotspots.items():
        print(f"  {gene}: {len(hotspots)} known hotspots")
    
    # Create test dataset
    mutations, labels = validator.create_benchmark_dataset('TP53', num_random_mutations=20)
    print(f"\nTest dataset created:")
    print(f"  Total mutations: {len(mutations)}")
    print(f"  Hotspots: {sum(labels)}")
    print(f"  Random: {len(labels) - sum(labels)}")
