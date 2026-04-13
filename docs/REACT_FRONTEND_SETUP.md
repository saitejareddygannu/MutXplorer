# React Frontend Setup Guide

## 🎯 You Want: React + Vite Frontend (Modern UI)

Your project has **2 frontends**:
- ❌ **Static HTML** (`static/` folder) - Basic, old-school
- ✅ **React + Vite** (`frontend/` folder) - **This is what you want!**

---

## 📋 What You Need to Do

### Step 1: Install Node.js (if not installed)

**Check if Node.js is installed:**
```powershell
node --version
npm --version
```

**If not installed:**
1. Download from: https://nodejs.org/
2. Install the LTS version (recommended)
3. Restart PowerShell after installation

---

### Step 2: Install React Frontend Dependencies

```powershell
cd "c:\Users\saite\Desktop\MutXplorer STEP 2 - Copy\frontend"
npm install
```

This installs:
- React 18.2.0
- Vite (fast build tool)
- Axios (API calls)
- Plotly.js (visualizations)
- React-Dropzone (file uploads)
- All other dependencies

**Time**: 2-3 minutes

---

### Step 3: Start React Development Server

```powershell
npm run dev
```

This will:
- Start React app on **http://localhost:5173**
- Enable hot reload (changes update instantly)
- Show modern, professional UI

---

## 🚀 How to Use Both Together

### Terminal 1: Backend (Already Running)
```powershell
# PostgreSQL + FastAPI backend
$env:DATABASE_URL="postgresql://mutxplorer:mutxplorer@localhost:5432/mutxplorer"
python start.py
```
**Running on**: http://localhost:5000

### Terminal 2: Frontend (React)
```powershell
cd frontend
npm run dev
```
**Running on**: http://localhost:5173

---

## 🎨 What You'll Get with React Frontend

### Modern Features:
- ✅ **Beautiful UI** - Modern design with Tailwind CSS
- ✅ **Fast** - Instant updates with hot reload
- ✅ **Interactive** - Smooth animations and transitions
- ✅ **Component-based** - Reusable UI components
- ✅ **Type-safe** - Better error handling

### React Components:
1. **Login.jsx** - Modern login form
2. **Register.jsx** - User registration
3. **GeneInput.jsx** - Gene symbol input with validation
4. **FileUpload.jsx** - Drag & drop VCF upload
5. **ResultsDisplay.jsx** - Beautiful results table
6. **BioMedLMCard.jsx** - AI summary display
7. **ShapModal.jsx** - SHAP explanation popup
8. **Toast.jsx** - Notification system

---

## 🔗 How They Work Together

```
User Browser (http://localhost:5173)
         ↓
   React Frontend
         ↓ (API calls via Axios)
   Backend API (http://localhost:5000)
         ↓
   PostgreSQL Database
```

---

## 📝 Quick Commands

### First Time Setup:
```powershell
# 1. Install dependencies
cd "c:\Users\saite\Desktop\MutXplorer STEP 2 - Copy\frontend"
npm install

# 2. Start React app
npm run dev
```

### Daily Use:
```powershell
# Just run this:
cd frontend
npm run dev
```

---

## 🎯 What Happens Next

Once you run `npm run dev`, you'll see:
```
VITE v5.x.x  ready in 500 ms

➜  Local:   http://localhost:5173/
➜  Network: use --host to expose
➜  press h + enter to show help
```

**Open http://localhost:5173** in your browser to see the modern React UI!

---

## ⚠️ Important Notes

1. **Backend must be running** on port 5000 for API calls to work
2. **PostgreSQL must be running** in Docker
3. **React runs on port 5173** (different from backend port 5000)
4. Both servers run simultaneously in different terminals

---

## 🐛 Troubleshooting

### "npm not found"
**Solution**: Install Node.js from https://nodejs.org/

### "Port 5173 already in use"
**Solution**: 
```powershell
# Kill the process
netstat -ano | findstr :5173
taskkill /PID <PID> /F
```

### "Cannot connect to backend"
**Solution**: Make sure backend is running on http://localhost:5000

---

## ✅ Summary

**You want**: Modern React UI (Option B)
**Location**: `frontend/` folder
**To start**: `cd frontend && npm run dev`
**Access at**: http://localhost:5173

The static HTML (Option A) in `static/` folder is just a backup/alternative. You can ignore it!
