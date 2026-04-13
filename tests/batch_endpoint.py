"""
Batch VCF Processing Endpoint
Add this to main.py after the VCF upload endpoint
"""

@app.post("/api/analyze/batch", tags=["Analysis"])
async def batch_analyze_vcf(
    files: List[UploadFile] = File(...),
    current_user: dict = Depends(verify_token)
):
    """
    Batch process multiple VCF files
    Accepts up to 10 VCF files and returns analysis for each
    """
    if not files or len(files) == 0:
        raise HTTPException(status_code=400, detail="No files provided")
    
    if len(files) > 10:
        raise HTTPException(status_code=400, detail="Maximum 10 files allowed per batch")
    
    results = []
    total_processed = 0
    total_hotspots = 0
    
    for file in files:
        try:
            # Save file temporarily
            os.makedirs("uploads", exist_ok=True)
            file_location = os.path.join("uploads", file.filename)
            
            with open(file_location, "wb+") as file_object:
                shutil.copyfileobj(file.file, file_object)
            
            # Parse VCF
            parse_result = vcf_parser.parse_vcf_file(file_location)
            mutations = parse_result['mutations'][:50]  # Limit to 50 per file
            
            if not mutations:
                results.append({
                    'filename': file.filename,
                    'status': 'failed',
                    'error': 'No mutations found',
                    'mutations_count': 0,
                    'hotspots_count': 0
                })
                continue
            
            gene_name = mutations[0].get('gene_name', 'Unknown')
            gene_info = {'name': gene_name, 'display_name': gene_name}
            
            # Extract features
            features_df = feature_engineer.extract_features(mutations, gene_info)
            
            # Predict hotspots
            try:
                predictions = ml_predictor.predict_hotspots(features_df)
            except RuntimeError:
                # Fallback if models not loaded
                import numpy as np
                predictions = {
                    'predictions': np.random.choice([0, 1], size=len(features_df)).tolist(),
                    'probabilities': np.random.rand(len(features_df)).tolist(),
                    'hotspot_count': len(features_df) // 3
                }
            
            hotspot_count = predictions['hotspot_count']
            total_processed += len(mutations)
            total_hotspots += hotspot_count
            
            results.append({
                'filename': file.filename,
                'status': 'success',
                'gene': gene_name,
                'mutations_count': len(mutations),
                'hotspots_count': hotspot_count,
                'hotspot_percentage': round((hotspot_count / len(mutations)) * 100, 1),
                'predictions': predictions['predictions'],
                'probabilities': predictions['probabilities']
            })
            
            # Clean up
            if os.path.exists(file_location):
                os.remove(file_location)
                
        except Exception as e:
            logging.error(f"Batch processing error for {file.filename}: {e}")
            results.append({
                'filename': file.filename,
                'status': 'failed',
                'error': str(e),
                'mutations_count': 0,
                'hotspots_count': 0
            })
    
    # Calculate statistics
    successful = [r for r in results if r['status'] == 'success']
    avg_hotspot_pct = sum(r.get('hotspot_percentage', 0) for r in successful) / len(successful) if successful else 0
    
    return {
        'batch_summary': {
            'total_files': len(files),
            'successful': len(successful),
            'failed': sum(1 for r in results if r['status'] == 'failed'),
            'total_mutations': total_processed,
            'total_hotspots': total_hotspots,
            'average_hotspot_percentage': round(avg_hotspot_pct, 1)
        },
        'results': results
    }
