# MutXplorer Setup Instructions - PostgreSQL with ClinVar/gnomAD

## 🎯 Goal
Set up PostgreSQL database with centralized ClinVar and gnomAD annotations for automated variant annotation.

---

## ✅ Step-by-Step Instructions

### Step 1: Start Docker Desktop
**IMPORTANT**: Docker Desktop must be running before proceeding.

1. Open **Docker Desktop** application
2. Wait for it to fully start (whale icon in system tray should be stable)
3. Verify it's running by opening PowerShell and typing:
   ```powershell
   docker ps
   ```
   You should see a table (even if empty)

---

### Step 2: Start PostgreSQL Database
Once Docker Desktop is running:

```powershell
cd "c:\Users\saite\Desktop\MutXplorer STEP 2 - Copy"
docker-compose up -d db
```

This will:
- Download PostgreSQL 13 image (if not already downloaded)
- Start PostgreSQL container
- Create database named `mutxplorer`
- Set up user: `mutxplorer` / password: `mutxplorer`

**Wait 10-15 seconds** for PostgreSQL to fully start.

---

### Step 3: Initialize Database Tables
```powershell
python -c "import os; os.environ['DATABASE_URL']='postgresql://mutxplorer:mutxplorer@localhost:5432/mutxplorer'; from modules.database import DatabaseManager; db = DatabaseManager(); db.initialize_database(); print('PostgreSQL database initialized!')"
```

This creates all 10 tables including:
- `users` - User authentication
- `mutations` - Mutation data
- `clinvar_annotations` - ClinVar clinical significance
- `gnomad_frequencies` - Population frequencies
- `analysis_history` - User workspaces
- And 5 more tables

---

### Step 4: Populate ClinVar and gnomAD Data (Optional but Recommended)
**WARNING**: This downloads 250MB+ of data and takes 15-30 minutes.

```powershell
$env:DATABASE_URL="postgresql://mutxplorer:mutxplorer@localhost:5432/mutxplorer"
python modules/db_populator.py
```

This will:
1. Download ClinVar VCF (~250MB)
2. Parse and insert 500,000+ variants
3. Download gnomAD chromosome 1 sample
4. Insert population frequency data

**You can skip this step** and the app will still work with demo data.

---

### Step 5: Start the Application
```powershell
$env:DATABASE_URL="postgresql://mutxplorer:mutxplorer@localhost:5432/mutxplorer"
python start.py
```

Or use uvicorn directly:
```powershell
$env:DATABASE_URL="postgresql://mutxplorer:mutxplorer@localhost:5432/mutxplorer"
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

---

### Step 6: Access the Application
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Static Frontend**: http://localhost:8000/index.html
- **React Frontend**: Run `cd frontend && npm run dev` (port 5173)

---

## 🧪 Verify PostgreSQL Setup

### Check Database Connection
```powershell
docker exec -it mutxplorer_step_2_-_copy-db-1 psql -U mutxplorer -d mutxplorer -c "\dt"
```

You should see 10 tables listed.

### Check ClinVar Data (if populated)
```powershell
docker exec -it mutxplorer_step_2_-_copy-db-1 psql -U mutxplorer -d mutxplorer -c "SELECT COUNT(*) FROM clinvar_annotations;"
```

---

## 🔄 Alternative: Use SQLite (Simpler)
If you prefer not to use Docker/PostgreSQL:

```powershell
# Don't set DATABASE_URL (it will default to SQLite)
python -c "from modules.database import DatabaseManager; db = DatabaseManager(); db.initialize_database()"
python start.py
```

**Note**: SQLite won't have ClinVar/gnomAD data, but the app will work with demo mutations.

---

## 🐛 Troubleshooting

### Docker Desktop Not Running
**Error**: `error during connect: This error may indicate that the docker daemon is not running`

**Solution**: 
1. Open Docker Desktop
2. Wait for it to fully start
3. Try again

### Port Already in Use
**Error**: `Address already in use`

**Solution**:
```powershell
# Find process using port 8000
netstat -ano | findstr :8000

# Kill the process (replace PID with actual process ID)
taskkill /PID <PID> /F
```

### PostgreSQL Connection Failed
**Error**: `could not connect to server`

**Solution**:
```powershell
# Check if PostgreSQL container is running
docker ps

# Restart PostgreSQL
docker-compose restart db

# Wait 10 seconds, then try again
```

---

## 📊 What You Get with PostgreSQL + ClinVar/gnomAD

### Without Data Population (Quick Start)
- ✅ User authentication
- ✅ Gene analysis with demo data
- ✅ ML predictions
- ✅ SHAP explanations
- ✅ PDF reports
- ❌ Real ClinVar annotations
- ❌ Population frequencies

### With Data Population (Full Features)
- ✅ Everything above PLUS:
- ✅ 500,000+ ClinVar variants
- ✅ Clinical significance data
- ✅ Population frequencies from gnomAD
- ✅ Automated variant annotation
- ✅ Real-world genomic database

---

## 🚀 Recommended Workflow

### For Quick Testing (5 minutes)
1. Start Docker Desktop
2. Run `docker-compose up -d db`
3. Initialize database (Step 3)
4. Start application (Step 5)
5. Test with demo data

### For Full Production Setup (30 minutes)
1. Follow all steps above
2. Run data population (Step 4)
3. Wait for ClinVar/gnomAD download
4. Start application
5. Enjoy full annotation features!

---

**Current Status**: Ready to proceed once Docker Desktop is running!
