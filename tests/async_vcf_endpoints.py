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
            
            results = ml_predictor.predict_hotspots(features_df)
            all_results.append(results)
        
        # Combine results
        task_manager.update_progress(task_id, 90, 100, "Combining results...")
        
        combined_predictions = []
        combined_probabilities = []
        for result in all_results:
            combined_predictions.extend(result['predictions'])
            combined_probabilities.extend(result['probabilities'])
        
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
            'shap_values': [],
            'feature_names': []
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
