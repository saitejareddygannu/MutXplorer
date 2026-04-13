"""
Machine Learning Models Module (Adapter)
Wraps the backend.ml.inference.InferenceEngine for compatibility with main.py
"""

import logging
import pandas as pd
from typing import Dict, Any, List
from backend.ml.inference import inference_engine

logger = logging.getLogger(__name__)

with open("c:/Users/saite/Desktop/MUTANTI/ml_models_import_debug.txt", "a") as f:
    f.write("DEBUG: Importing ml_models.py\n")

class MLPredictor:
    """
    Adapter class that routes requests to the new InferenceEngine.
    """
    
    def __init__(self):
        self.engine = inference_engine

    def load_model(self, filepath: str):
        """
        Legacy method. functionality moved to InferenceEngine.__init__
        """
        logger.info("MLPredictor.load_model called (No-op, models loaded by Engine)")
        pass

    def predict_hotspots(self, X: pd.DataFrame, weights: Dict[str, float] = None) -> Dict[str, Any]:
        """
        Predicts mutation hotspots using the offline-trained models.
        Adapts the DataFrame input to the InferenceEngine (which might expect row-by-row or batch).
        
        Refactoring Note: 
        The InferenceEngine `predict` method currently takes (chrom, pos, ref, alt) and does extraction.
        BUT main.py calls `feature_engineer.extract_features` FIRST, getting a DataFrame `features_df`,
        and THEN calls `ml_predictor.predict_hotspots(features_df)`.
        
        So we have two choices:
        1. Update `InferenceEngine` to accept a pre-computed DataFrame (Direct feature injection).
        2. Unpack the DataFrame and call `predict` (Inefficient if we re-extract).
        
        Looking at `feature_engineer.py` rewrite (next step), it will produce the DataFrame matching the Schema.
        So `InferenceEngine` should have a method `predict_batch(df)` or `predict_from_features(df)`.
        
        Let's implement `predict_from_features` in `InferenceEngine` first? 
        Or just implement logic here if Engine exposes models.
        Engine exposes `rf_model` and `xgb_model`.
        """
        
        if self.engine.rf_model is None or self.engine.xgb_model is None:
             # Try reloading
             self.engine.load_models()
             if self.engine.rf_model is None:
                 raise RuntimeError("Models not loaded in InferenceEngine")

        # The X DataFrame here should match FEATURE_NAMES
        # We need to ensure columns match.
        with open("c:/Users/saite/Desktop/MUTANTI/debug_shap.txt", "a") as f:
            f.write(f"DEBUG: predict_hotspots called. X.shape={X.shape}\n")
        
        predictions = []
        probabilities = []
        shap_values_list = []
        
        # Batch prediction is faster
        try:
             # Ensure column order matches training
             # We need to know the feature names from the Engine or JSON
             # Engine doesn't expose them publicly yet, but we can access valid columns from the model or X
             
             # RF Prediction
             rf_probs = self.engine.rf_model.predict_proba(X)[:, 1]
             
             # XGB Prediction
             xgb_probs = self.engine.xgb_model.predict_proba(X)[:, 1]
             
             # Ensemble
             avg_probs = (rf_probs + xgb_probs) / 2.0
             preds = (avg_probs >= 0.5).astype(int)
             
             predictions = preds.tolist()
             probabilities = avg_probs.tolist()
             
             # SHAP (from XGB)
             if self.engine.explainer:
                 try:
                     shap_vals = self.engine.explainer.shap_values(X)
                     if isinstance(shap_vals, list): shap_vals = shap_vals[0] # Handle list output
                     shap_values_list = shap_vals.tolist()
                     with open("c:/Users/saite/Desktop/MUTANTI/debug_shap.txt", "a") as f:
                         f.write(f"DEBUG: SHAP success. len={len(shap_values_list)}\n")
                 except Exception as e:
                     with open("c:/Users/saite/Desktop/MUTANTI/debug_shap.txt", "a") as f:
                         f.write(f"DEBUG: SHAP failed: {e}\n")
                     logger.warning(f"SHAP batch failed: {e}")
             else:
                 with open("c:/Users/saite/Desktop/MUTANTI/debug_shap.txt", "a") as f:
                     f.write("DEBUG: Explainer is None\n")
             
        except Exception as e:
            logger.error(f"Prediction error: {e}")
            # Fallback to empty
            return {
                'predictions': [], 'probabilities': [], 'hotspot_count': 0
            }

        return {
            'predictions': predictions,
            'probabilities': probabilities,
            'hotspot_count': int(sum(predictions)),
            'total_mutations': len(predictions),
            'shap_values': shap_values_list,
            'feature_names': X.columns.tolist()
        }

