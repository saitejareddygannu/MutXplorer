"""
Rename model keys to match ml_models.py expectations
"""
import pickle

# Load the model
with open('models/trained_models.pkl', 'rb') as f:
    data = pickle.load(f)

print("Current structure:")
print(f"  Models keys: {list(data['models'].keys())}")

# Rename keys to match ml_models.py expectations
# 'rf_model' -> 'random_forest'
# 'xgb_model' -> 'xgboost'
data['models'] = {
    'random_forest': data['models']['rf_model'],
    'xgboost': data['models']['xgb_model']
}

# Save
with open('models/trained_models.pkl', 'wb') as f:
    pickle.dump(data, f)

print("\n✅ Model keys renamed!")
print(f"  New keys: {list(data['models'].keys())}")
