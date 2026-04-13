"""
Train hybrid ML model (Random Forest + XGBoost) for hotspot detection
"""
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, roc_auc_score, confusion_matrix, precision_recall_curve
import xgboost as xgb
import pickle
import os
import matplotlib.pyplot as plt

def train_models():
    print("\n" + "🤖" * 30)
    print(" MUTXPLORER ML MODEL TRAINING")
    print("🤖" * 30 + "\n")
    
    # Load data
    print("=" * 60)
    print("LOADING TRAINING DATA")
    print("=" * 60)
    
    df = pd.read_csv("data/training/combined_features.csv")
    print(f"✅ Loaded {len(df)} samples")
    print(f"   Features: {len(df.columns)} columns")
    
    # Prepare features and labels
    # Remove non-feature columns
    non_feature_cols = ['is_hotspot', 'mutation_id', 'gene_name', 'variant_id', 'id', 'target', 'class']
    feature_cols = [col for col in df.columns if col not in non_feature_cols]
    
    X = df[feature_cols]
    
    # Convert all columns to numeric, dropping non-numeric ones
    print(f"\n⚙️  Converting features to numeric...")
    X_numeric = X.apply(pd.to_numeric, errors='coerce')
    
    # Drop columns that are all NaN (completely non-numeric)
    X_numeric = X_numeric.dropna(axis=1, how='all')
    
    # Fill remaining NaN values with 0
    X_numeric = X_numeric.fillna(0)
    
    # Update feature columns list
    feature_cols = list(X_numeric.columns)
    X = X_numeric
    
    print(f"✅ Numeric features: {len(feature_cols)}")
    
    y = df['is_hotspot'].astype(int)
    
    print(f"\n✅ Feature matrix: {X.shape}")
    print(f"   Sample features: {feature_cols[:5]}...")
    print(f"\n✅ Target distribution:")
    print(f"   Hotspots (1): {y.sum()} ({y.mean()*100:.1f}%)")
    print(f"   Non-hotspots (0): {(1-y).sum()} ({(1-y.mean())*100:.1f}%)")
    
    # Handle class imbalance
    class_weight_ratio = (1-y).sum() / y.sum() if y.sum() > 0 else 1
    print(f"   Class weight ratio: {class_weight_ratio:.2f}")
    
    # Split data
    print("\n" + "=" * 60)
    print("SPLITTING DATA (80/20)")
    print("=" * 60)
    
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y if len(np.unique(y)) > 1 else None
    )
    
    print(f"✅ Training set: {len(X_train)} samples")
    print(f"✅ Test set: {len(X_test)} samples")
    
    # Scale features
    print("\n" + "=" * 60)
    print("SCALING FEATURES")
    print("=" * 60)
    
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    print("✅ Features scaled (StandardScaler)")
    
    # Train Random Forest
    print("\n" + "=" * 60)
    print("TRAINING RANDOM FOREST")
    print("=" * 60)
    
    rf_model = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        n_jobs=-1,
        class_weight='balanced',  # Handle class imbalance
        verbose=1
    )
    
    print("Model configuration:")
    print(f"  - Estimators: 100")
    print(f"  - Max depth: 10")
    print(f"  - Class weight: balanced")
    
    rf_model.fit(X_train_scaled, y_train)
    print("✅ Random Forest trained")
    
    # Train XGBoost
    print("\n" + "=" * 60)
    print("TRAINING XGBOOST")
    print("=" * 60)
    
    scale_pos_weight = (len(y_train) - y_train.sum()) / y_train.sum() if y_train.sum() > 0 else 1
    
    xgb_model = xgb.XGBClassifier(
        n_estimators=100,
        learning_rate=0.1,
        max_depth=6,
        random_state=42,
        scale_pos_weight=scale_pos_weight,  # Handle class imbalance
        verbosity=1
    )
    
    print("Model configuration:")
    print(f"  - Estimators: 100")
    print(f"  - Learning rate: 0.1")
    print(f"  - Max depth: 6")
    print(f"  - Scale pos weight: {scale_pos_weight:.2f}")
    
    xgb_model.fit(X_train_scaled, y_train)
    print("✅ XGBoost trained")
    
    # Evaluate models
    print("\n" + "=" * 60)
    print("MODEL PERFORMANCE EVALUATION")
    print("=" * 60)
    
    rf_pred = rf_model.predict(X_test_scaled)
    rf_prob = rf_model.predict_proba(X_test_scaled)[:, 1]
    
    xgb_pred = xgb_model.predict(X_test_scaled)
    xgb_prob = xgb_model.predict_proba(X_test_scaled)[:, 1]
    
    # Ensemble prediction (weighted average)
    ensemble_prob = 0.4 * rf_prob + 0.6 * xgb_prob
    ensemble_pred = (ensemble_prob > 0.5).astype(int)
    
    print("\n📊 RANDOM FOREST:")
    print(classification_report(y_test, rf_pred, zero_division=0))
    try:
        print(f"ROC-AUC: {roc_auc_score(y_test, rf_prob):.3f}")
    except:
        print("ROC-AUC: Not calculable (single class in test set)")
    
    print("\n📊 XGBOOST:")
    print(classification_report(y_test, xgb_pred, zero_division=0))
    try:
        print(f"ROC-AUC: {roc_auc_score(y_test, xgb_prob):.3f}")
    except:
        print("ROC-AUC: Not calculable (single class in test set)")
    
    print("\n📊 ENSEMBLE (RF: 40%, XGB: 60%):")
    print(classification_report(y_test, ensemble_pred, zero_division=0))
    try:
        ensemble_roc_auc = roc_auc_score(y_test, ensemble_prob)
        print(f"ROC-AUC: {ensemble_roc_auc:.3f}")
        
        if ensemble_roc_auc > 0.75:
            print("✅ ROC-AUC > 0.75 - TARGET MET!")
        else:
            print("⚠️  ROC-AUC < 0.75 - May need more tuning")
    except:
        print("ROC-AUC: Not calculable (single class in test set)")
    
    # Confusion matrix
    print("\n📊 Confusion Matrix (Ensemble):")
    cm = confusion_matrix(y_test, ensemble_pred)
    print(cm)
    
    # Feature importance
    print("\n📊 Top 10 Most Important Features:")
    feature_importance = pd.DataFrame({
        'feature': feature_cols,
        'importance': rf_model.feature_importances_
    }).sort_values('importance', ascending=False).head(10)
    print(feature_importance.to_string(index=False))
    
    # Save models
    print("\n" + "=" * 60)
    print("SAVING MODELS")
    print("=" * 60)
    
    os.makedirs("models", exist_ok=True)
    
    models = {
        'rf_model': rf_model,
        'xgb_model': xgb_model,
        'scaler': scaler,
        'feature_names': feature_cols,
        'feature_importance': feature_importance
    }
    
    with open('models/trained_models.pkl', 'wb') as f:
        pickle.dump(models, f)
    
    file_size = os.path.getsize('models/trained_models.pkl') / 1024
    print(f"✅ Models saved to: models/trained_models.pkl")
    print(f"   File size: {file_size:.1f} KB")
    
    # Generate SHAP values (sample for performance)
    print("\n" + "=" * 60)
    print("GENERATING SHAP EXPLAINER")
    print("=" * 60)
    
    try:
        import shap
        
        # Use a sample for SHAP (100 samples for speed)
        sample_size = min(100, len(X_test_scaled))
        shap_sample = X_test_scaled[:sample_size]
        
        print(f"Creating SHAP explainer for {sample_size} samples...")
        explainer = shap.TreeExplainer(rf_model)
        shap_values = explainer.shap_values(shap_sample)
        
        shap_data = {
            'explainer': explainer,
            'shap_values': shap_values,
            'feature_names': feature_cols,
            'sample_size': sample_size
        }
        
        with open('models/shap_explainer.pkl', 'wb') as f:
            pickle.dump(shap_data, f)
        
        print("✅ SHAP explainer saved to: models/shap_explainer.pkl")
    except Exception as e:
        print(f"⚠️  SHAP generation failed: {e}")
        print("   Model will work without SHAP values")
    
    print("\n" + "=" * 60)
    print("✅ MODEL TRAINING COMPLETE!")
    print("=" * 60)
    print("\nModel files created:")
    print("  - models/trained_models.pkl (RF + XGBoost + Scaler)")
    print("  - models/shap_explainer.pkl (Interpretability)")
    print("\nNext steps:")
    print("1. Restart backend: python -m uvicorn main:app --reload")
    print("2. Test API: POST /api/analyze/gene with TP53")
    
    return models

if __name__ == "__main__":
    try:
        models = train_models()
        print("\n" + "🎉" * 30)
        print(" SUCCESS - MODELS READY FOR DEPLOYMENT")
        print("🎉" * 30 + "\n")
    except Exception as e:
        print(f"\n❌ Training failed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
