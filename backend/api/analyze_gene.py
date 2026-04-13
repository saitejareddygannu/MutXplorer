import logging
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.db.postgres import get_db
from backend.db.models import Mutation
from backend.ml.inference import InferenceEngine
# Note: we need to link features here, but for now we import the new classes
from backend.features.coding import CodingFeatureExtractor

router = APIRouter()
logger = logging.getLogger(__name__)

# Initialize inference engine (Global singleton pattern recommended for prod)
inference_engine = InferenceEngine()

@router.get("/analyze/gene")
async def analyze_gene(gene_name: str, db: Session = Depends(get_db)):
    """
    Strict gene analysis. 
    1. Fetches mutations from PostgreSQL.
    2. Runs inference.
    3. Fails if no data found.
    """
    
    # 1. Fetch from DB (Real Data Only)
    mutations_query = db.query(Mutation).filter(Mutation.gene_name == gene_name).all()
    
    if not mutations_query:
        # STRICT: No fallback to synthetic
        raise HTTPException(status_code=404, detail=f"No data found for gene {gene_name} in PostgreSQL.")
        
    # Convert to list of dicts for processing
    mutations_data = [m.__dict__ for m in mutations_query]
    
    # 2. Feature Extraction (To be fully implemented in Phase 3 wiring)
    # Placeholder for now until we wire up the new FeatureExtractor
    # features_df = ... 
    
    # 3. Inference
    # results = inference_engine.predict(features_df)
    
    return {
        "gene_name": gene_name,
        "mutation_count": len(mutations_data),
        "status": "Verification Pending Phase 3 Wiring"
    }
