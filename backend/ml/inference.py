import os
import joblib
import pandas as pd
import numpy as np
import logging
from backend.ml.feature_extractor import FeatureExtractor

# Optional SHAP dependency
try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    SHAP_AVAILABLE = False

logger = logging.getLogger(__name__)

MODELS_DIR = os.path.join(os.getcwd(), 'backend', 'models')

class InferenceEngine:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(InferenceEngine, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        logger.info("Initializing Inference Engine...")
        self.extractor = FeatureExtractor()
        self.rf_model = None
        self.xgb_model = None
        self.explainer = None # TreeExplainer for XGB
        
        self.load_models()
        self._initialized = True
        
    def load_models(self):
        try:
            rf_path = os.path.join(MODELS_DIR, "model_rf.pkl")
            xgb_path = os.path.join(MODELS_DIR, "model_xgb.pkl")
            
            if os.path.exists(rf_path):
                self.rf_model = joblib.load(rf_path)
                logger.info("Random Forest Model Loaded.")
            else:
                logger.critical("Model RF not found!")

            if os.path.exists(xgb_path):
                self.xgb_model = joblib.load(xgb_path)
                logger.info("XGBoost Model Loaded.")
            else:
                logger.critical("Model XGB not found!")
                
            # Initialize Explainer (expensive, do once)
            print(f"DEBUG: Checking SHAP availability. SHAP_AVAILABLE={SHAP_AVAILABLE}")
            if SHAP_AVAILABLE and self.xgb_model:
                try:
                    # TreeExplainer is fast for XGB
                    print("DEBUG: Initializing SHAP TreeExplainer...")
                    self.explainer = shap.TreeExplainer(self.xgb_model)
                    logger.info("SHAP Explainer Initialized.")
                    print("DEBUG: SHAP Explainer Initialized successfully.")
                except Exception as e:
                    logger.warning(f"Failed to init SHAP explainer: {e}")
                    print(f"DEBUG: Failed to init SHAP explainer: {e}")
            else:
                print(f"DEBUG: SHAP not init. SHAP_AVAILABLE={SHAP_AVAILABLE}, XGB={self.xgb_model is not None}")
                    
        except Exception as e:
            logger.critical(f"Error loading models: {e}")
            print(f"DEBUG: Error loading models: {e}")

    def predict(self, chrom, pos, ref, alt):
        """
        Returns:
        {
            "prediction": "Pathogenic" | "Benign",
            "confidence": float (0.0 - 1.0),
            "scores": {"rf": float, "xgb": float},
            "shap_values": dict | None
        }
        """
        if not self.rf_model or not self.xgb_model:
            return {"error": "Models not loaded"}
            
        try:
            # 1. Extract Features
            X_df = self.extractor.extract(chrom, pos, ref, alt)
            
            # 2. Predict Probabilities (Class 1 = Pathogenic)
            rf_prob = float(self.rf_model.predict_proba(X_df)[0][1])
            xgb_prob = float(self.xgb_model.predict_proba(X_df)[0][1])
            
            # 3. Ensemble (Average)
            final_prob = (rf_prob + xgb_prob) / 2.0
            prediction = "Pathogenic" if final_prob >= 0.5 else "Benign"
            
            # 4. Explainability (SHAP)
            shap_output = None
            if self.explainer:
                try:
                    shap_vals = self.explainer.shap_values(X_df)
                    # shap_vals might be list (if multitask) or array
                    # For binary XGB, it's usually array of shape (1, n_features)
                    # or list of len 1?
                    val_array = shap_vals[0] if isinstance(shap_vals, list) else shap_vals
                    if len(val_array.shape) > 1: val_array = val_array[0] # Handle (1, N)
                    
                    shap_output = dict(zip(X_df.columns, val_array.tolist()))
                except Exception as e:
                    logger.warning(f"SHAP calc failed: {e}")
            
            return {
                "prediction": prediction,
                "confidence": round(final_prob, 4),
                "scores": {
                    "rf": round(rf_prob, 4),
                    "xgb": round(xgb_prob, 4)
                },
                "shap_values": shap_output,
                "features": X_df.to_dict(orient='records')[0]
            }
            
        except Exception as e:
            logger.error(f"Inference failed: {e}")
            return {"error": str(e)}

# Global Singleton Accessor
inference_engine = InferenceEngine()
