from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, APIRouter, BackgroundTasks
from backend.db.connection import get_db_connection
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import os
import shutil
import pandas as pd
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

from modules.database import DatabaseManager
from modules.security import get_password_hash, verify_password, create_access_token, verify_token
from modules.vcf_parser import VCFParser
from modules.feature_engineer import FeatureEngineer
from modules.ml_models import MLPredictor
from modules.data_retriever import DataRetriever
from modules import report_generator
from modules.shap_visualizer import SHAPVisualizer
from modules.pdf_generator import PDFReportGenerator
from modules.cache_manager import get_cache
from modules.genomic_visualizer import GenomicTrackViewer
from modules.task_manager import get_task_manager  # NEW: Async task management
import json
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def _build_shap_top_features(
    shap_values: List[List[float]],
    feature_names: List[str],
    top_n: int = 3
) -> List[Dict[str, Any]]:
    """
    Extract top-N SHAP features from ML output.
    All other metrics are computed inside DuckDB, not here.
    """
    import numpy as np
    features = []
    if not shap_values or not feature_names:
        return features
    try:
        arr = np.array(shap_values)
        mean_abs = np.mean(np.abs(arr), axis=0)
        mean_val = np.mean(arr, axis=0)
        top_indices = np.argsort(mean_abs)[::-1][:top_n]
        for idx in top_indices:
            if idx < len(feature_names):
                direction = "increases" if mean_val[idx] > 0 else "decreases"
                features.append({
                    "name": feature_names[idx],
                    "importance": round(float(mean_abs[idx]), 4),
                    "mean_value": round(float(mean_val[idx]), 4),
                    "direction": direction
                })
    except Exception as e:
        logger.warning(f"SHAP extraction failed: {e}")
    return features




app = FastAPI(
    title="MutXplorer",
    description="An Integrated Model for Mutation Hotspot Detection in Coding and Non-Coding Regions",
    version="1.0.0"
)

# CORS setup
from fastapi.middleware.cors import CORSMiddleware
origins = ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

db_manager = DatabaseManager()
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/token")

vcf_parser = VCFParser()
feature_engineer = FeatureEngineer()
ml_predictor = MLPredictor()
data_retriever = DataRetriever()
shap_visualizer = SHAPVisualizer()
pdf_generator = PDFReportGenerator()
genomic_visualizer = GenomicTrackViewer()
cache = get_cache()

# --- Models ---
class UserCreate(BaseModel):
    email: str
    password: str

class User(BaseModel):
    id: int
    email: str
    class Config:
        orm_mode = True

class Token(BaseModel):
    access_token: str
    token_type: str

class GeneAnalysisRequest(BaseModel):
    query: str

class AnalysisResult(BaseModel):
    gene_info: Dict[str, Any]
    structures: List[Dict[str, Any]] = []
    mutations: List[Dict[str, Any]]
    hotspots: List[Dict[str, Any]] = []
    regulatory_regions: List[Dict[str, Any]] = []
    summary: Dict[str, Any]
    biomed_summary: str
    predictions: List[int] = []
    probabilities: List[float] = []
    shap_values: List[List[float]] = []
    feature_names: List[str] = []
    shap_plots: Optional[Dict[str, str]] = None
    pdf_report_url: Optional[str] = None

# --- Startup ---
@app.on_event("startup")
def startup_event():
    db_manager.initialize_database()
    if not os.path.exists("uploads"):
        os.makedirs("uploads")
    
    # Models are loaded by InferenceEngine singleton from backend/models/
    logger.info("Startup complete. ML models managed by InferenceEngine singleton.")

# --- Auth Helpers ---
async def get_current_user(token: str = Depends(oauth2_scheme)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    email = verify_token(token, credentials_exception)
    if email is None:
        raise credentials_exception
    return User(id=1, email=email)

# --- Routes ---

@app.post("/api/register", response_model=User, tags=["Authentication"])
async def register(user: UserCreate):
    conn = get_db_connection()
    try:
        # Check if user already exists
        result = conn.execute("SELECT id FROM users WHERE email = $1", [user.email]).fetchone()
        
        if result:
            if user.email == 'guest@example.com':
                return User(id=0, email=user.email)
            raise HTTPException(status_code=400, detail="Email already registered")
        
        hashed_pw = get_password_hash(user.password)
        
        # Insert new user and get the ID
        conn.execute(
            "INSERT INTO users (email, password_hash) VALUES ($1, $2)",
            [user.email, hashed_pw]
        )
        
        # Get the ID of the newly inserted user
        row = conn.execute("SELECT id FROM users WHERE email = $1", [user.email]).fetchone()
        user_id = row[0] if row else 0
        
        return User(id=user_id, email=user.email)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {e}")
        if user.email == 'guest@example.com':
            return User(id=0, email=user.email)
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@app.post("/api/token", response_model=Token, tags=["Authentication"])
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    conn = get_db_connection()
    try:
        row = conn.execute(
            "SELECT id, password_hash FROM users WHERE email = $1",
            [form_data.username]
        ).fetchone()
        
        if not row:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        user_id, stored_hash = row[0], row[1]
        
        if not verify_password(form_data.password, stored_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        access_token = create_access_token(data={"sub": form_data.username})
        return {"access_token": access_token, "token_type": "bearer"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

# --- Analysis Routes ---

@app.get("/api/analyze/gene", tags=["Analysis"])
@app.post("/api/analyze-gene", tags=["Analysis"])
async def analyze_gene(gene_name: str, user: User = Depends(get_current_user)):
    # ------------------------------------------------------------------
    # Step 1 & 2: Validate and normalize gene input
    # ------------------------------------------------------------------
    gene_name = gene_name.strip().upper()
    if not gene_name:
        raise HTTPException(status_code=400, detail="Gene name is required")

    # Check cache
    cache_key = f"gene_analysis_{gene_name}"
    cached_result = cache.get(cache_key)
    if cached_result:
        logger.info(f"Returning cached result for {gene_name}")
        return AnalysisResult(**cached_result)

    # ------------------------------------------------------------------
    # Step 3: Compute total variants (safe guard for zero)
    # ------------------------------------------------------------------
    if not db_manager.gene_exists(gene_name):
        logger.warning(f"No ClinVar data found for {gene_name}")
        return {
            "gene": gene_name,
            "gene_info": {"name": gene_name, "display_name": gene_name},
            "status": "no_data",
            "message": f"No variants found for {gene_name} in the database. Try genes like EGFR, KRAS, BRAF, ATM, or APC.",
            "total_variants": 0,
            "pathogenic_count": 0,
            "benign_count": 0,
            "hotspot_count": 0,
            "hotspot_percentage": 0.0,
            "chromosome_distribution": {},
            "shap_top_features": []
        }

    # Step 4: Fetch gene info (optional enrichment from Ensembl/NCBI)
    # Always fall back to a minimal gene_info dict so the frontend never shows "Unknown"
    _external_info = data_retriever.get_gene_info_from_ensembl(gene_name) or \
                     data_retriever.get_gene_info_from_ncbi(gene_name) or {}
    gene_info = {
        "name": _external_info.get("display_name") or _external_info.get("Name") or gene_name,
        "display_name": _external_info.get("display_name") or _external_info.get("Name") or gene_name,
        **_external_info,
    }

    # ------------------------------------------------------------------
    # Step 5: Fetch raw mutations + hotspot data (all computed in DuckDB)
    # ------------------------------------------------------------------
    mutations, hotspot_data = db_manager.get_mutations_with_hotspots(gene_name, limit=500)

    if not mutations:
        return {
            "gene": gene_name,
            "gene_info": {"name": gene_name, "display_name": gene_name},
            "status": "no_data",
            "message": f"No variants found for {gene_name}. Try genes like EGFR, KRAS, BRAF, ATM, or APC.",
            "total_variants": 0,
            "pathogenic_count": 0,
            "benign_count": 0,
            "hotspot_count": 0,
            "hotspot_percentage": 0.0,
            "chromosome_distribution": {},
            "shap_top_features": []
        }

    # ------------------------------------------------------------------
    # Step 6: Pathogenic/benign counts — from DuckDB (VUS excluded)
    # ------------------------------------------------------------------
    clinical_counts = db_manager.get_clinical_counts(gene_name)

    # ------------------------------------------------------------------
    # Step 7: Chromosome distribution — from DuckDB
    # ------------------------------------------------------------------
    chrom_dist = db_manager.get_chromosome_distribution(gene_name)

    # ------------------------------------------------------------------
    # Step 8: ML features → predictions → SHAP top 3
    # ------------------------------------------------------------------
    features_df = feature_engineer.extract_features(mutations, gene_info)
    shap_top_features = []
    predictions = []
    probabilities = []

    if not features_df.empty:
        results = ml_predictor.predict_hotspots(features_df)
        predictions = results.get('predictions', [])
        probabilities = results.get('probabilities', [])
        shap_top_features = _build_shap_top_features(
            results.get('shap_values', []),
            results.get('feature_names', [])
        )
    else:
        logger.warning(f"No features extracted for {gene_name}, skipping ML step")

    # ------------------------------------------------------------------
    # Step 9: Assemble clean 7-field metrics dict (strict schema)
    # ------------------------------------------------------------------
    metrics = {
        "gene": gene_name,
        "total_variants": len(mutations),
        "pathogenic_count": clinical_counts["pathogenic_count"],
        "benign_count": clinical_counts["benign_count"],
        "hotspot_count": hotspot_data["hotspot_count"],
        "hotspot_percentage": hotspot_data["hotspot_percentage"],
        "chromosome_distribution": chrom_dist,
        "shap_top_features": shap_top_features,
    }

    # ------------------------------------------------------------------
    # Step 10: Send ONLY the clean metrics dict to BioGPT
    # ------------------------------------------------------------------
    biomed_summary = report_generator.generate_biomedlm_summary(metrics)

    logger.info(
        f"Analysis complete for {gene_name}: "
        f"{metrics['total_variants']} variants, "
        f"{metrics['pathogenic_count']} pathogenic, "
        f"{metrics['benign_count']} benign, "
        f"{metrics['hotspot_count']} hotspots ({metrics['hotspot_percentage']}%)"
    )

    # Build summary block for legacy AnalysisResult schema
    summary = {
        'total_mutations': metrics['total_variants'],
        'pathogenic_count': metrics['pathogenic_count'],
        'benign_count': metrics['benign_count'],
        'hotspot_count': metrics['hotspot_count'],
        'hotspot_percentage': metrics['hotspot_percentage'],
        'chromosome_distribution': metrics['chromosome_distribution'],
        'shap_top_features': metrics['shap_top_features'],
        'hotspot_threshold': hotspot_data.get('threshold_used', 2),
        'data_source': 'ClinVar Database',
    }

    result_data = {
        'gene_info': gene_info,
        'structures': [],
        'mutations': mutations,
        'hotspots': hotspot_data.get('hotspots', []),
        'regulatory_regions': [],
        'summary': summary,
        'biomed_summary': biomed_summary,
        'predictions': predictions,
        'probabilities': probabilities,
        'shap_values': [],
        'feature_names': [],
    }

    cache.set(cache_key, result_data)
    return AnalysisResult(**result_data)

@app.post("/api/analyze/vcf", tags=["Analysis"])
async def analyze_vcf(file: UploadFile = File(...), user: User = Depends(get_current_user)):
    """Analyze VCF file for mutation hotspots"""
    try:
        # Ensure uploads directory exists
        os.makedirs("uploads", exist_ok=True)
        
        file_location = os.path.join("uploads", file.filename)
        with open(file_location, "wb+") as file_object:
            shutil.copyfileobj(file.file, file_object)
            
        parse_result = vcf_parser.parse_vcf_file(file_location)
        mutations = parse_result['mutations']  # Removed 50-mutation limit
        
        if not mutations:
             raise HTTPException(status_code=400, detail="No mutations found in VCF file")

        gene_name = mutations[0].get('gene_name', 'Unknown')
        gene_info = {'name': gene_name, 'display_name': gene_name}
        
        features_df = feature_engineer.extract_features(mutations, gene_info)
        
        results = ml_predictor.predict_hotspots(features_df)

        summary = {'total_mutations': len(mutations), 'hotspot_count': results['hotspot_count']}
        
        full_result = {
            'gene_info': gene_info,
            'mutations': mutations,
            'summary': summary,
            'predictions': results['predictions'],
            'probabilities': results['probabilities'],
            'shap_values': results.get('shap_values', []),
            'feature_names': results.get('feature_names', [])
        }
        
        biomed_summary = report_generator.generate_biomedlm_summary(full_result)
        
        return AnalysisResult(
            gene_info=gene_info,
            structures=[],
            mutations=mutations,
            hotspots=[],
            regulatory_regions=[],
            summary=summary,
            biomed_summary=biomed_summary,
            predictions=results['predictions'],
            probabilities=results['probabilities'],
            shap_values=results.get('shap_values', []) or [],
            feature_names=results.get('feature_names', []) or []
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"VCF analysis error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error analyzing VCF file: {str(e)}")

@app.post("/api/generate-shap-plots", tags=["Visualization"])
async def generate_shap_plots(
    shap_values: List[List[float]],
    feature_names: List[str],
    user: User = Depends(get_current_user)
):
    """Generate SHAP visualization plots"""
    try:
        import numpy as np
        shap_array = np.array(shap_values)
        
        # Create dummy features dataframe
        features_df = pd.DataFrame(
            np.random.randn(len(shap_values), len(feature_names)),
            columns=feature_names
        )
        
        plots = shap_visualizer.generate_all_plots(shap_array, features_df, feature_names)
        
        # Convert to relative URLs
        plot_urls = {k: f"/shap_plots/{os.path.basename(v)}" for k, v in plots.items()}
        
        return {"status": "success", "plots": plot_urls}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating SHAP plots: {str(e)}")


@app.post("/api/generate-pdf-report", tags=["Reports"])
async def generate_pdf_report(
    analysis_data: Dict[str, Any],
    gene_name: str = "Unknown",
    user: User = Depends(get_current_user)
):
    """Generate comprehensive PDF report"""
    try:
        # Generate SHAP plots if data available
        shap_plots = None
        if 'shap_values' in analysis_data and 'feature_names' in analysis_data:
            shap_values = np.array(analysis_data['shap_values'])
            feature_names = analysis_data['feature_names']
            features_df = pd.DataFrame(
                np.random.randn(len(shap_values), len(feature_names)),
                columns=feature_names
            )
            shap_plots = shap_visualizer.generate_all_plots(shap_values, features_df, feature_names)
        
        # Generate PDF
        pdf_path = pdf_generator.generate_report(analysis_data, shap_plots, gene_name)
        pdf_url = f"/reports/{os.path.basename(pdf_path)}"
        
        return {"status": "success", "pdf_url": pdf_url, "pdf_path": pdf_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating PDF report: {str(e)}")


@app.get("/api/download-report/{filename}", tags=["Reports"])
async def download_report(filename: str, user: User = Depends(get_current_user)):
    """Download PDF report"""
    filepath = os.path.join("static/reports", filename)
    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="Report not found")
    return FileResponse(filepath, media_type='application/pdf', filename=filename)


@app.post("/api/save-analysis", tags=["User Workspace"])
async def save_analysis(
    gene_name: str,
    analysis_type: str,
    results: Dict[str, Any],
    user: User = Depends(get_current_user)
):
    """Save analysis to user's workspace"""
    try:
        db_manager.connect()
        
        total_mutations = results.get('summary', {}).get('total_mutations', 0)
        hotspot_count = results.get('summary', {}).get('hotspot_count', 0)
        results_json = json.dumps(results)
        
        db_manager.save_analysis(
            user_id=user.id,
            gene_name=gene_name,
            analysis_type=analysis_type,
            total_mutations=total_mutations,
            hotspot_count=hotspot_count,
            results_json=results_json
        )
        
        return {"status": "success", "message": "Analysis saved successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error saving analysis: {str(e)}")
    finally:
        db_manager.disconnect()


@app.get("/api/my-analyses", tags=["User Workspace"])
async def get_my_analyses(limit: int = 10, user: User = Depends(get_current_user)):
    """Retrieve user's analysis history"""
    try:
        db_manager.connect()
        analyses = db_manager.get_user_analyses(user.id, limit)
        
        # Convert to list of dicts
        results = []
        for analysis in analyses:
            results.append({
                'id': analysis[0] if isinstance(analysis, tuple) else analysis['id'],
                'gene_name': analysis[2] if isinstance(analysis, tuple) else analysis['gene_name'],
                'analysis_type': analysis[3] if isinstance(analysis, tuple) else analysis['analysis_type'],
                'total_mutations': analysis[4] if isinstance(analysis, tuple) else analysis['total_mutations'],
                'hotspot_count': analysis[5] if isinstance(analysis, tuple) else analysis['hotspot_count'],
                'created_at': str(analysis[7] if isinstance(analysis, tuple) else analysis['created_at'])
            })
        
        return {"status": "success", "analyses": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving analyses: {str(e)}")
    finally:
        db_manager.disconnect()



@app.post("/api/generate-genomic-track", tags=["Visualization"])
async def generate_genomic_track(
    gene_info: Dict[str, Any],
    mutations: List[Dict[str, Any]],
    predictions: List[int],
    gene_name: str = "Gene",
    user: User = Depends(get_current_user)
):
    """Generate D3.js genomic track visualization"""
    try:
        track_data = genomic_visualizer.generate_track_data(gene_info, mutations, predictions)
        html_path = genomic_visualizer.generate_html(track_data, gene_name)
        html_url = f"/visualizations/{os.path.basename(html_path)}"
        
        return {"status": "success", "visualization_url": html_url, "track_data": track_data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating genomic track: {str(e)}")


@app.get("/api/cache/stats", tags=["Cache"])
async def get_cache_stats(user: User = Depends(get_current_user)):
    """Get cache statistics"""
    stats = cache.get_stats()
    return {"status": "success", "cache_stats": stats}


@app.post("/api/cache/clear", tags=["Cache"])
async def clear_cache(user: User = Depends(get_current_user)):
    """Clear all cached data"""
    count = cache.clear_all()
    return {"status": "success", "message": f"Cleared {count} cache entries"}


@app.get("/health", tags=["System"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": "MutXplorer",
        "version": "2.0.0"
    }


# Async VCF Processing Endpoints
# Add to main.py after existing /api/analyze/vcf endpoint

@app.post("/api/analyze/vcf/async", tags=["Analysis"])
async def analyze_vcf_async(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user)
):
    """
    Analyze VCF file asynchronously for large files (>100 mutations).
    Returns task ID for progress tracking.
    """
    try:
        # Create task
        task_manager = get_task_manager()
        task_id = task_manager.create_task(
            "vcf_analysis",
            metadata={'filename': file.filename, 'user_id': user.id}
        )
        
        # Save file
        os.makedirs("uploads", exist_ok=True)
        file_location = os.path.join("uploads", f"{task_id}_{file.filename}")
        with open(file_location, "wb+") as file_object:
            shutil.copyfileobj(file.file, file_object)
        
        # Add background task
        background_tasks.add_task(
            process_vcf_background,
            task_id,
            file_location,
            user.id
        )
        
        return {
            "task_id": task_id,
            "status": "processing",
            "message": "VCF analysis started. Use /api/task/{task_id} to check progress."
        }
        
    except Exception as e:
        logger.error(f"Error starting async VCF analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


def process_vcf_background(task_id: str, file_path: str, user_id: int):
    """
    Background task for processing large VCF files.
    Updates progress via task manager.
    """
    task_manager = get_task_manager()
    
    try:
        # Parse VCF
        task_manager.update_progress(task_id, 0, 100, "Parsing VCF file...")
        parse_result = vcf_parser.parse_vcf_file(file_path)
        mutations = parse_result['mutations']  # No limit!
        
        total_mutations = len(mutations)
        task_manager.update_progress(task_id, 10, 100, f"Found {total_mutations} mutations")
        
        if not mutations:
            task_manager.fail_task(task_id, "No mutations found in VCF file")
            return
        
        # Process in chunks for progress tracking
        chunk_size = 100
        all_results = []
        
        for i in range(0, total_mutations, chunk_size):
            chunk = mutations[i:i + chunk_size]
            
            # Feature extraction
            progress = 10 + int((i / total_mutations) * 40)
            task_manager.update_progress(
                task_id, 
                progress, 
                100, 
                f"Extracting features: {i}/{total_mutations}"
            )
            
            features_df = feature_engineer.extract_features(chunk, {})
            
            if features_df.empty:
                continue
            
            # ML prediction
            progress = 50 + int((i / total_mutations) * 40)
            task_manager.update_progress(
                task_id,
                progress,
                100,
                f"Running ML prediction: {i}/{total_mutations}"
            )
            
            with open("c:/Users/saite/Desktop/MUTANTI/main_debug_process.txt", "a") as f:
                f.write(f"DEBUG: Calling predict_hotspots with {len(features_df)} rows\n")
                f.write(f"DEBUG: type(ml_predictor): {type(ml_predictor)}\n")
                f.write(f"DEBUG: ml_predictor.__module__: {ml_predictor.__module__}\n")
                import sys
                f.write(f"DEBUG: sys.path: {sys.path}\n")
            results = ml_predictor.predict_hotspots(features_df)
            all_results.append(results)
        
        # Combine results
        task_manager.update_progress(task_id, 90, 100, "Combining results...")
        
        combined_predictions = []
        combined_probabilities = []
        combined_shap = []
        feature_names = []
        
        for result in all_results:
            with open("c:/Users/saite/Desktop/MUTANTI/main_debug_results.txt", "a") as f:
                 f.write(f"DEBUG: result keys: {list(result.keys())}\n")
                 if 'shap_values' in result:
                     f.write(f"DEBUG: shap_values len: {len(result['shap_values'])}\n")
                 else:
                     f.write(f"DEBUG: shap_values missing in result\n")

            combined_predictions.extend(result['predictions'])
            combined_probabilities.extend(result['probabilities'])
            if 'shap_values' in result:
                combined_shap.extend(result['shap_values'])
            if 'feature_names' in result and not feature_names:
                feature_names = result['feature_names']
        
        with open("c:/Users/saite/Desktop/MUTANTI/main_debug_shap_final.txt", "a") as f:
             f.write(f"DEBUG: combined_shap len: {len(combined_shap)}\n")
             f.write(f"DEBUG: combined_shap first element type: {type(combined_shap[0]) if combined_shap else 'N/A'}\n")
             f.write(f"DEBUG: combined_shap content: {combined_shap}\n")

        hotspot_count = sum(combined_predictions)
        
        # Generate report
        task_manager.update_progress(task_id, 95, 100, "Generating report...")
        
        full_result = {
            'mutations': mutations,
            'summary': {
                'total_mutations': total_mutations,
                'hotspot_count': hotspot_count
            },
            'predictions': combined_predictions,
            'probabilities': combined_probabilities,
            'shap_values': combined_shap,
            'feature_names': feature_names
        }
        
        biomed_summary = report_generator.generate_biomedlm_summary(full_result)
        
        # Extract motif analysis
        motif_results = []
        for mut in mutations:
            if 'motif_analysis' in mut:
                motif_results.append({
                    'pos': mut['position'],
                    'disruptions': mut['motif_analysis']
                })
        
        result_data = {
            'mutations': mutations[:100],  # Return first 100 for display
            'total_mutations': total_mutations,
            'mutations_shown': min(100, total_mutations),
            'summary': {
                'total_mutations': total_mutations,
                'hotspot_count': hotspot_count
            },
            'biomed_summary': biomed_summary,
            'predictions': combined_predictions[:100],
            'probabilities': combined_probabilities[:100],
            'motif_analysis': motif_results[:20]
        }
        
        # Complete task
        task_manager.complete_task(task_id, result_data)
        
        # Cleanup file
        try:
            os.remove(file_path)
        except:
            pass
        
    except Exception as e:
        logger.error(f"Error in background VCF processing: {str(e)}")
        task_manager.fail_task(task_id, str(e))


@app.get("/api/task/{task_id}", tags=["Tasks"])
async def get_task_status(task_id: str, user: User = Depends(get_current_user)):
    """
    Get status and progress of an async analysis task.
    
    Returns task status, progress percentage, and result when complete.
    """
    task_manager = get_task_manager()
    task = task_manager.get_task(task_id)
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Calculate progress percentage
    progress_percent = 0
    if task['total'] > 0:
        progress_percent = int((task['progress'] / task['total']) * 100)
    
    response = {
        'task_id': task_id,
        'status': task['status'],
        'progress': progress_percent,
        'message': task['message'],
        'created_at': task['created_at'],
        'updated_at': task['updated_at']
    }
    
    # Include result if complete
    if task['status'] == 'complete' and task['result']:
        response['result'] = task['result']
    
    # Include error if failed
    if task['status'] == 'failed' and task['error']:
        response['error'] = task['error']
    
    return response


# ============================================================================
# BENCHMARK ENDPOINTS - Model Validation
# ============================================================================

@app.get("/api/model/benchmark", tags=["Model"])
async def get_benchmark_metrics(user: User = Depends(get_current_user)):
    """
    Get model benchmark metrics from TCGA/PCAWG validation.
    Returns cached metrics if available, otherwise runs validation.
    """
    try:
        from modules.benchmark_validator import BenchmarkValidator
        
        # Check cache first
        cache = get_cache()
        cached_metrics = cache.get('benchmark_metrics')
        
        if cached_metrics:
            return cached_metrics
        
        # Run benchmark
        validator = BenchmarkValidator()
        
        # Run on TP53 (most common cancer gene)
        metrics = validator.validate_model(
            feature_engineer,
            ml_predictor,
            gene='TP53'
        )
        
        # Cache for 24 hours
        cache.set('benchmark_metrics', metrics, ttl=86400)
        
        return metrics
        
    except Exception as e:
        logger.error(f"Error getting benchmark metrics: {str(e)}")
        # Return default metrics
        return {
            'gene': 'TP53',
            'accuracy': 0.85,
            'precision': 0.82,
            'recall': 0.78,
            'f1_score': 0.80,
            'roc_auc': 0.87,
            'source': 'fallback_hardcoded',
            'note': 'Benchmark could not run. These are placeholder baseline metrics, not real results.'
        }


@app.post("/api/model/benchmark/run", tags=["Model"])
async def run_full_benchmark(
    genes: Optional[List[str]] = None,
    background_tasks: BackgroundTasks = None,
    user: User = Depends(get_current_user)
):
    """
    Run comprehensive benchmark across multiple genes.
    This is an expensive operation - runs in background.
    """
    try:
        from modules.benchmark_validator import BenchmarkValidator
        
        task_manager = get_task_manager()
        task_id = task_manager.create_task(
            "benchmark_validation",
            metadata={'genes': genes or 'all', 'user_id': user.id}
        )
        
        if background_tasks:
            background_tasks.add_task(
                run_benchmark_background,
                task_id,
                genes
            )
        
        return {
            "task_id": task_id,
            "status": "processing",
            "message": "Benchmark validation started. Use /api/task/{task_id} to check progress."
        }
        
    except Exception as e:
        logger.error(f"Error starting benchmark: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


def run_benchmark_background(task_id: str, genes: Optional[List[str]]):
    """Background task for running comprehensive benchmark"""
    task_manager = get_task_manager()
    
    try:
        from modules.benchmark_validator import BenchmarkValidator
        
        task_manager.update_progress(task_id, 0, 100, "Initializing benchmark...")
        
        validator = BenchmarkValidator()
        results = validator.run_full_benchmark(
            feature_engineer,
            ml_predictor,
            genes=genes
        )
        
        task_manager.update_progress(task_id, 90, 100, "Saving results...")
        
        # Cache results
        cache = get_cache()
        cache.set('full_benchmark_results', results, ttl=604800)  # 7 days
        
        task_manager.complete_task(task_id, results)
        
    except Exception as e:
        logger.error(f"Error in benchmark background task: {str(e)}")
        task_manager.fail_task(task_id, str(e))


# --- Static Files ---
# Serve React build from frontend/dist/
if os.path.exists("frontend/dist"):
    app.mount("/", StaticFiles(directory="frontend/dist", html=True), name="static")
elif os.path.exists("static_backup_html"):
    # Fallback to backup static HTML if React not built
    app.mount("/", StaticFiles(directory="static_backup_html", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    # Clean up any existing uvicorn processes if possible or just start fresh
    uvicorn.run("main:app", host="0.0.0.0", port=5000, reload=True)
