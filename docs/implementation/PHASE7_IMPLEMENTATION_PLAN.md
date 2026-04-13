# MutXplorer Phase 7 - Critical Fixes Implementation Plan

**Date**: January 21, 2026  
**Status**: READY TO START  
**Estimated Total Time**: 4-6 hours

---

## Phase 7A: Gene-Specific Data Integration (CRITICAL)

**Priority**: 🔴 CRITICAL - Must fix before Phase 7B  
**Duration**: 2-3 hours  
**Goal**: Replace hardcoded synthetic mutations with real, gene-specific data from database/APIs

### Problem Statement
Currently ALL genes (TP53, BRCA1, EGFR, etc.) return the SAME 3 hardcoded mutations, making analysis non-functional for gene-specific insights.

### Tasks

#### 1. Add Database Query Method
**File**: `modules/database.py`  
**Action**: Add method to fetch gene-specific mutations from ClinVar

```python
def get_mutations_by_gene(self, gene_name: str, limit: int = 100) -> List[Dict[str, any]]:
    """
    Fetch mutations from ClinVar database for a specific gene.
    
    Args:
        gene_name: Official gene symbol (e.g., 'TP53', 'BRCA1')
        limit: Maximum number of mutations to return
        
    Returns:
        List of mutation dictionaries with chromosome, position, ref/alt alleles
    """
    try:
        self.connect()
        cur = self.connection.cursor()
        
        if self.is_postgres:
            cur.execute("""
                SELECT chromosome, position, reference_allele, 
                       alternate_allele, clinical_significance, 
                       allele_frequency
                FROM clinvar_annotations 
                WHERE gene_name = %s 
                ORDER BY position
                LIMIT %s
            """, (gene_name, limit))
        else:
            cur.execute("""
                SELECT chromosome, position, reference_allele,
                       alternate_allele, clinical_significance,
                       allele_frequency
                FROM clinvar_annotations 
                WHERE gene_name = ? 
                ORDER BY position
                LIMIT ?
            """, (gene_name, limit))
        
        rows = cur.fetchall()
        mutations = []
        
        for row in rows:
            if self.is_postgres:
                mutations.append({
                    'chromosome': row['chromosome'],
                    'position': row['position'],
                    'reference_allele': row['reference_allele'],
                    'alternate_allele': row['alternate_allele'],
                    'clinical_significance': row.get('clinical_significance', 'Unknown'),
                    'allele_frequency': row.get('allele_frequency', 0.0),
                    'quality': 50  # Default quality score
                })
            else:
                mutations.append({
                    'chromosome': row[0],
                    'position': row[1],
                    'reference_allele': row[2],
                    'alternate_allele': row[3],
                    'clinical_significance': row[4] if len(row) > 4 else 'Unknown',
                    'allele_frequency': row[5] if len(row) > 5 else 0.0,
                    'quality': 50
                })
        
        return mutations
        
    except Exception as e:
        logger.error(f"Error fetching mutations for {gene_name}: {e}")
        return []
    finally:
        self.disconnect()
```

**Time**: 30 minutes

---

#### 2. Update Main Gene Analysis Endpoint
**File**: `main.py`  
**Lines to Modify**: 231-241  
**Action**: Replace hardcoded mutations with database query

**BEFORE** (lines 231-241):
```python
# 2. Fetch mutations
mutations = []
# If DB empty -> Return empty or fetch from API

if not mutations:
    # Synthetic mutations for demonstration
    mutations = [
        {'chromosome': '17', 'position': 7673802, 'reference_allele': 'C', 'alternate_allele': 'T', 'quality': 50, 'allele_frequency': 0.001},
        {'chromosome': '17', 'position': 7674230, 'reference_allele': 'G', 'alternate_allele': 'A', 'quality': 60, 'allele_frequency': 0.005},
         {'chromosome': '17', 'position': 7675000, 'reference_allele': 'T', 'alternate_allele': 'C', 'quality': 45, 'allele_frequency': 0.02}
    ]
```

**AFTER**:
```python
# 2. Fetch real mutations from database
gene_symbol = gene_info.get('display_name') or gene_info.get('name') or request.query
logger.info(f"Fetching mutations for gene: {gene_symbol}")

# Try fetching from ClinVar database
mutations = db_manager.get_mutations_by_gene(gene_symbol, limit=50)
logger.info(f"Found {len(mutations)} mutations in ClinVar for {gene_symbol}")

# Fallback to COSMIC API if database is empty
if not mutations:
    logger.warning(f"No ClinVar data for {gene_symbol}, attempting COSMIC API...")
    mutations = data_retriever.get_mutations_from_cosmic(gene_symbol)

# Last resort: Generate gene-specific synthetic data for demo
if not mutations:
    logger.warning(f"No real data found for {gene_symbol}, generating synthetic data")
    mutations = generate_gene_specific_synthetic_mutations(gene_info, count=10)
```

**Time**: 20 minutes

---

#### 3. Add Helper Function for Gene-Specific Synthetic Data
**File**: `main.py`  
**Location**: After imports, before FastAPI app initialization  
**Action**: Create fallback function that generates gene-aware synthetic mutations

```python
def generate_gene_specific_synthetic_mutations(gene_info: Dict[str, Any], count: int = 10) -> List[Dict[str, Any]]:
    """
    Generate synthetic mutations based on gene's actual genomic location.
    Used as fallback when no real data is available.
    
    Args:
        gene_info: Gene information from Ensembl/NCBI (contains chromosome, start, end)
        count: Number of mutations to generate
        
    Returns:
        List of synthetic mutation dictionaries
    """
    import random
    
    # Extract gene location from Ensembl data
    chromosome = gene_info.get('seq_region_name', '17')  # Default chr17
    start_pos = gene_info.get('start', 7000000)
    end_pos = gene_info.get('end', 8000000)
    
    mutations = []
    bases = ['A', 'T', 'G', 'C']
    
    for i in range(count):
        # Random position within gene range
        position = random.randint(start_pos, end_pos)
        ref = random.choice(bases)
        alt = random.choice([b for b in bases if b != ref])
        
        mutations.append({
            'chromosome': str(chromosome),
            'position': position,
            'reference_allele': ref,
            'alternate_allele': alt,
            'quality': random.randint(30, 90),
            'allele_frequency': round(random.uniform(0.0001, 0.05), 4),
            'synthetic': True  # Flag to indicate synthetic data
        })
    
    return mutations
```

**Time**: 20 minutes

---

#### 4. Verify ClinVar Gene Names
**Task**: Check if ClinVar table has correct gene names  
**Action**: Run SQL query to verify data

```sql
-- Check gene name variations in ClinVar
SELECT DISTINCT gene_name, COUNT(*) as variant_count
FROM clinvar_annotations 
WHERE gene_name IN ('TP53', 'BRCA1', 'EGFR', 'KRAS', 'BRCA2', 'PIK3CA')
GROUP BY gene_name
ORDER BY variant_count DESC;
```

**Expected Output**: Should show counts for each gene

**Time**: 15 minutes

---

#### 5. Add Logging and Debugging
**File**: `main.py`  
**Action**: Add detailed logging to track data sources

```python
# Add to analyze_gene endpoint after mutation fetching
logger.info(f"Analysis for {gene_symbol}:")
logger.info(f"  - Total mutations: {len(mutations)}")
if mutations:
    logger.info(f"  - Chromosome: {mutations[0].get('chromosome')}")
    logger.info(f"  - Position range: {min(m['position'] for m in mutations)} - {max(m['position'] for m in mutations)}")
    logger.info(f"  - Data source: {'ClinVar' if not mutations[0].get('synthetic') else 'Synthetic'}")
```

**Time**: 10 minutes

---

#### 6. Testing Phase 7A
**Action**: Test different genes to verify unique results

**Test Cases**:
```python
# Test genes (should return DIFFERENT results)
1. TP53   → Chromosome 17, ~7.5M positions
2. BRCA1  → Chromosome 17, ~43M positions (different from TP53!)
3. BRCA2  → Chromosome 13
4. EGFR   → Chromosome 7
5. KRAS   → Chromosome 12
```

**Verification**:
- [ ] Each gene shows different chromosome (if applicable)
- [ ] Each gene shows different position ranges
- [ ] Pie charts show different hotspot distributions
- [ ] Scatter plots show different patterns
- [ ] BioMedLM summaries mention correct gene

**Time**: 30 minutes

---

### Phase 7A Success Criteria ✅
- [ ] Database query method implemented
- [ ] Hardcoded mutations removed
- [ ] Real ClinVar data being fetched
- [ ] Different genes return different mutations
- [ ] Visualizations vary by gene input
- [ ] Fallback logic works when no data available
- [ ] All tests passing

**Total Phase 7A Time**: 2-3 hours

---

## Phase 7B: VCF File Upload Interface

**Priority**: 🟡 HIGH - Implement after Phase 7A  
**Duration**: 2-3 hours  
**Goal**: Add frontend UI for VCF file uploads to connect with existing backend

### Problem Statement
Backend VCF analysis endpoint exists and works, but users have no way to upload VCF files through the web interface.

### Tasks

#### 1. Add VCF Upload UI to Dashboard
**File**: `static/home.html`  
**Location**: After line 84 (after gene input form)  
**Action**: Add file upload section with drag-and-drop

```html
<!-- VCF File Upload Section -->
<div class="row justify-content-center mt-4">
    <div class="col-md-8">
        <div class="search-card-container">
            <div class="search-card">
                <h4 class="mb-4 text-center">
                    <i class="fas fa-file-upload me-2 text-primary"></i>
                    Upload VCF File
                </h4>
                
                <!-- Drag & Drop Zone -->
                <div class="upload-zone" id="dropZone">
                    <div class="upload-zone-content">
                        <i class="fas fa-cloud-upload-alt fa-4x mb-3 text-primary"></i>
                        <h5 class="mb-2">Drag & drop your VCF file here</h5>
                        <p class="text-muted mb-3">or</p>
                        <input type="file" id="vcfFileInput" accept=".vcf,.vcf.gz" class="d-none" onchange="handleFileSelect(event)">
                        <button class="btn btn-outline-primary btn-lg" onclick="document.getElementById('vcfFileInput').click()">
                            <i class="fas fa-folder-open me-2"></i>Browse Files
                        </button>
                        <p class="text-muted small mt-3">
                            Supported formats: .vcf, .vcf.gz (Max 10MB)
                        </p>
                    </div>
                    
                    <!-- Selected File Display -->
                    <div id="selectedFileInfo" class="selected-file-info hidden">
                        <div class="d-flex align-items-center justify-content-between">
                            <div>
                                <i class="fas fa-file-alt text-success me-2"></i>
                                <span id="fileName">file.vcf</span>
                                <span class="text-muted small ms-2" id="fileSize">0 KB</span>
                            </div>
                            <button class="btn btn-sm btn-danger" onclick="clearFile()">
                                <i class="fas fa-times"></i>
                            </button>
                        </div>
                        <button class="btn btn-primary w-100 mt-3" onclick="uploadVCF()">
                            <i class="fas fa-upload me-2"></i>Analyze VCF File
                        </button>
                    </div>
                </div>
            </div>
        </div>
    </div>
</div>
```

**Time**: 30 minutes

---

#### 2. Add Upload Styling
**File**: `static/css/style.css`  
**Action**: Add styles for upload zone

```css
/* VCF Upload Zone */
.upload-zone {
    border: 3px dashed rgba(59, 130, 246, 0.3);
    border-radius: 12px;
    padding: 3rem 2rem;
    text-align: center;
    transition: all 0.3s ease;
    background: rgba(59, 130, 246, 0.05);
    cursor: pointer;
}

.upload-zone:hover {
    border-color: rgba(59, 130, 246, 0.6);
    background: rgba(59, 130, 246, 0.1);
    transform: translateY(-2px);
}

.upload-zone.drag-over {
    border-color: #3b82f6;
    background: rgba(59, 130, 246, 0.15);
    transform: scale(1.02);
}

.upload-zone-content {
    transition: all 0.3s ease;
}

.selected-file-info {
    padding: 1.5rem;
    background: rgba(16, 185, 129, 0.1);
    border-radius: 8px;
    border: 2px solid rgba(16, 185, 129, 0.3);
}

.hidden {
    display: none !important;
}
```

**Time**: 15 minutes

---

#### 3. Add VCF Upload JavaScript
**File**: `static/js/dashboard.js`  
**Action**: Add file handling functions

```javascript
// VCF File Upload Variables
let selectedVCFFile = null;

// Drag and Drop Handlers
const dropZone = document.getElementById('dropZone');

if (dropZone) {
    // Prevent default drag behaviors
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
        document.body.addEventListener(eventName, preventDefaults, false);
    });

    // Highlight drop zone when item is dragged over
    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.add('drag-over');
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => {
            dropZone.classList.remove('drag-over');
        }, false);
    });

    // Handle dropped files
    dropZone.addEventListener('drop', handleDrop, false);
}

function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
}

function handleDrop(e) {
    const dt = e.dataTransfer;
    const files = dt.files;
    
    if (files.length > 0) {
        handleFileSelect({ target: { files: files } });
    }
}

function handleFileSelect(event) {
    const file = event.target.files[0];
    
    if (!file) return;
    
    // Validate file type
    if (!file.name.endsWith('.vcf') && !file.name.endsWith('.vcf.gz')) {
        showToast('Please select a valid VCF file (.vcf or .vcf.gz)', 'error');
        return;
    }
    
    // Validate file size (10MB max)
    const maxSize = 10 * 1024 * 1024; // 10MB
    if (file.size > maxSize) {
        showToast('File size exceeds 10MB limit', 'error');
        return;
    }
    
    selectedVCFFile = file;
    
    // Show file info
    document.getElementById('fileName').textContent = file.name;
    document.getElementById('fileSize').textContent = formatFileSize(file.size);
    document.querySelector('.upload-zone-content').classList.add('hidden');
    document.getElementById('selectedFileInfo').classList.remove('hidden');
}

function clearFile() {
    selectedVCFFile = null;
    document.getElementById('vcfFileInput').value = '';
    document.querySelector('.upload-zone-content').classList.remove('hidden');
    document.getElementById('selectedFileInfo').classList.add('hidden');
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(2) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(2) + ' MB';
}

async function uploadVCF() {
    if (!selectedVCFFile) {
        showToast('Please select a file first', 'error');
        return;
    }
    
    // Show loading state
    showLoadingState();
    hideError();
    
    const formData = new FormData();
    formData.append('file', selectedVCFFile);
    
    const startTime = Date.now();
    
    try {
        const response = await fetch('/api/analyze/vcf', {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`
            },
            body: formData
        });
        
        const analysisTime = ((Date.now() - startTime) / 1000).toFixed(2);
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'VCF analysis failed');
        }
        
        const data = await response.json();
        
        // Display results
        hideLoadingState();
        displayResults(data, analysisTime);
        
        showToast(`VCF file analyzed successfully! (${analysisTime}s)`, 'success');
        
        // Clear file selection
        clearFile();
        
    } catch (error) {
        console.error('VCF Upload Error:', error);
        hideLoadingState();
        showError(`VCF Analysis Error: ${error.message}`);
    }
}

function showToast(message, type = 'info') {
    // Simple toast notification
    const toast = document.createElement('div');
    toast.className = `alert alert-${type === 'error' ? 'danger' : 'success'} position-fixed top-0 end-0 m-3`;
    toast.style.zIndex = '9999';
    toast.textContent = message;
    document.body.appendChild(toast);
    
    setTimeout(() => {
        toast.remove();
    }, 3000);
}
```

**Time**: 45 minutes

---

#### 4. Update Dashboard Display Logic
**File**: `static/js/dashboard.js`  
**Action**: Ensure results display works for both gene and VCF analysis

The existing `displayResults()` function should already work, but verify it handles both data sources correctly.

**Time**: 15 minutes

---

#### 5. Testing Phase 7B
**Action**: Test VCF upload functionality

**Test Cases**:
```
1. Upload sample_tp53.vcf → Should show TP53 mutations
2. Upload sample_brca1.vcf → Should show BRCA1 mutations
3. Upload sample_egfr.vcf → Should show EGFR mutations
4. Test drag-and-drop functionality
5. Test file validation (wrong format, too large)
6. Test error handling (corrupt VCF)
```

**Verification**:
- [ ] Drag-and-drop works
- [ ] File selection button works
- [ ] File info displays correctly
- [ ] Upload progress shows
- [ ] Results display with charts
- [ ] Error handling works
- [ ] File validation works

**Time**: 30 minutes

---

#### 6. Add Sample VCF Files Section
**File**: `static/home.html`  
**Action**: Add quick access to example files

```html
<!-- Sample Files -->
<div class="mt-3 text-center">
    <p class="text-muted small">
        <i class="fas fa-info-circle me-1"></i>
        Don't have a VCF file? Try our 
        <a href="/example/vcf_samples/" target="_blank">sample files</a>
    </p>
</div>
```

**Time**: 10 minutes

---

### Phase 7B Success Criteria ✅
- [ ] VCF upload UI visible on dashboard
- [ ] Drag-and-drop functionality works
- [ ] File selection button works
- [ ] File validation implemented
- [ ] Upload connects to backend endpoint
- [ ] Results display correctly for VCF uploads
- [ ] Sample files accessible
- [ ] All tests passing

**Total Phase 7B Time**: 2-3 hours

---

## Implementation Order

### Day 1: Phase 7A (Morning)
1. ✅ Add database query method (30 min)
2. ✅ Update main.py gene analysis (20 min)
3. ✅ Add synthetic data generator (20 min)
4. ✅ Verify ClinVar data (15 min)
5. ✅ Add logging (10 min)
6. ✅ Test different genes (30 min)

**Break & Review** (15 min)

### Day 1: Phase 7B (Afternoon)
7. ✅ Add VCF upload HTML (30 min)
8. ✅ Add CSS styling (15 min)
9. ✅ Add JavaScript handlers (45 min)
10. ✅ Update display logic (15 min)
11. ✅ Test VCF uploads (30 min)
12. ✅ Add sample files link (10 min)

**Final Testing & Validation** (30 min)

---

## Testing Checklist

### Phase 7A Testing
- [ ] Test TP53 → Returns chr17 ~7.5M positions
- [ ] Test BRCA1 → Returns chr17 ~43M positions (DIFFERENT from TP53)
- [ ] Test BRCA2 → Returns chr13 positions
- [ ] Test EGFR → Returns chr7 positions
- [ ] Test KRAS → Returns chr12 positions
- [ ] Verify pie charts differ for each gene
- [ ] Verify scatter plots differ for each gene
- [ ] Verify BioMedLM summaries are gene-specific

### Phase 7B Testing
- [ ] Upload sample_tp53.vcf via button
- [ ] Upload sample_brca1.vcf via drag-and-drop
- [ ] Try uploading .txt file (should reject)
- [ ] Try uploading 20MB file (should reject)
- [ ] Verify results display correctly
- [ ] Verify charts render properly
- [ ] Test error messages

---

## Rollback Plan

### If Phase 7A Fails
- Keep changes in feature branch
- Revert main.py to previous version
- Debug database connection issues
- Check ClinVar table schema

### If Phase 7B Fails
- Phase 7A improvements still work
- VCF upload can be accessed via API only
- Frontend reverts to gene-only input

---

## Success Metrics

### Phase 7A Success
- ✅ Different genes return unique mutation sets
- ✅ Database queries execute successfully
- ✅ Visualizations vary by gene
- ✅ No hardcoded data in production

### Phase 7B Success
- ✅ Users can upload VCF files via UI
- ✅ Drag-and-drop works smoothly
- ✅ File validation prevents errors
- ✅ Results display correctly

### Overall Success
- ✅ MutXplorer provides gene-specific, accurate analysis
- ✅ Users can analyze both genes and VCF files
- ✅ System uses real genomic data from database
- ✅ All 6 sample VCF files work correctly

---

**After Phase 7 Completion**: MutXplorer will be a fully functional genomics analysis platform with real data integration and complete VCF support.
