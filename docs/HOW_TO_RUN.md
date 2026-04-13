# MutXplorer - How to Run Your Project

## 🎯 Quick Answer

**YES**, you need Docker Desktop running to use PostgreSQL (for ClinVar/gnomAD database).

---

## 🚀 Two Ways to Run MutXplorer

### **Option 1: Automated (Easiest)** ⭐ RECOMMENDED

Just double-click this file:
```
START_MUTXPLORER.bat
```

**What it does automatically:**
1. ✅ Checks if Docker Desktop is running
2. ✅ Starts PostgreSQL container if needed
3. ✅ Waits for database to be ready
4. ✅ Starts the backend server

**If Docker isn't running**, it will tell you to start it first.

---

### **Option 2: Manual (Step-by-Step)**

#### Step 1: Start Docker Desktop
- Open **Docker Desktop** application
- Wait for whale icon to be stable in system tray
- This is **required** for PostgreSQL

#### Step 2: Start Backend
```powershell
cd "c:\Users\saite\Desktop\MutXplorer STEP 2 - Copy"
$env:DATABASE_URL="postgresql://mutxplorer:mutxplorer@localhost:5432/mutxplorer"
python start.py
```

#### Step 3: Start React Frontend (Optional)
```powershell
# In a NEW terminal
cd "c:\Users\saite\Desktop\MutXplorer STEP 2 - Copy\frontend"
npm run dev
```

---

## 📊 What Runs Where

| Component | Needs Docker? | Port | URL |
|-----------|---------------|------|-----|
| **PostgreSQL** | ✅ YES | 5432 | Internal |
| **Backend API** | ❌ No (but needs PostgreSQL) | 5000 | http://localhost:5000 |
| **React Frontend** | ❌ No | 5173 | http://localhost:5173 |

---

## 🔄 Daily Workflow

### **Every Time You Want to Use MutXplorer:**

1. **Start Docker Desktop** (if not already running)
2. **Double-click** `START_MUTXPLORER.bat`
3. **Wait** for "MutXplorer is Starting!" message
4. **Open browser** to http://localhost:5000

### **For React UI:**
5. **Open new terminal**
6. **Run**: `cd frontend && npm run dev`
7. **Open browser** to http://localhost:5173

---

## ⚡ What Happens Behind the Scenes

### When You Run the Startup Script:

```
START_MUTXPLORER.bat
    ↓
Checks Docker Desktop
    ↓
Starts PostgreSQL container (if not running)
    ↓
Waits for database to be ready
    ↓
Sets DATABASE_URL environment variable
    ↓
Starts Python backend (FastAPI)
    ↓
✅ Ready to use!
```

---

## 🐳 Why Docker is Required

Docker runs **PostgreSQL** which stores:
- ✅ User accounts
- ✅ Analysis history
- ✅ ClinVar annotations (500,000+ variants)
- ✅ gnomAD population frequencies
- ✅ All mutation data

**Without Docker/PostgreSQL:**
- ❌ No centralized database
- ❌ No ClinVar/gnomAD integration
- ❌ No user workspaces

---

## 🛑 How to Stop Everything

### Stop Backend:
- Press **CTRL+C** in the terminal running `start.py`

### Stop React Frontend:
- Press **CTRL+C** in the terminal running `npm run dev`

### Stop PostgreSQL:
```powershell
docker-compose down
```

### Stop Docker Desktop:
- Right-click whale icon → Quit Docker Desktop

---

## 💡 Pro Tips

### **Tip 1: Keep Docker Desktop Running**
If you use MutXplorer frequently, just leave Docker Desktop running in the background. It uses minimal resources when idle.

### **Tip 2: Check if Everything is Running**
```powershell
# Check Docker containers
docker ps

# Should show: mutxplorerstep2-copy-db-1
```

### **Tip 3: Quick Restart**
If something goes wrong:
```powershell
# Restart PostgreSQL
docker-compose restart db

# Restart backend
# Just press CTRL+C and run START_MUTXPLORER.bat again
```

---

## 🐛 Troubleshooting

### "Docker Desktop is NOT running"
**Solution**: 
1. Open Docker Desktop app
2. Wait 30 seconds for it to fully start
3. Run `START_MUTXPLORER.bat` again

### "Port 5000 already in use"
**Solution**:
```powershell
# Find what's using port 5000
netstat -ano | findstr :5000

# Kill it (replace PID with actual number)
taskkill /PID <PID> /F
```

### "Cannot connect to database"
**Solution**:
```powershell
# Restart PostgreSQL
docker-compose restart db

# Wait 10 seconds, then try again
```

---

## ✅ Summary

**Question**: Do I need Docker running?  
**Answer**: **YES**, Docker Desktop must be running for PostgreSQL.

**Easiest way**: Double-click `START_MUTXPLORER.bat`

**What you need**:
1. ✅ Docker Desktop (running)
2. ✅ Python 3.13 (installed)
3. ✅ Node.js (for React frontend)

**What happens automatically**:
- Docker starts PostgreSQL
- Script starts backend
- You open browser to use the app

---

## 🎯 One-Line Answer

**Yes, start Docker Desktop first, then double-click `START_MUTXPLORER.bat`** 🚀
