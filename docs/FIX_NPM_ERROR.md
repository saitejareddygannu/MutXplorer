# Fixing npm "Scripts Disabled" Error

## 🚨 The Problem

You're getting this error:
```
npm : File C:\Users\saite\OneDrive\Documents\Downloads\node-v24.12.0-win-x64\node-v24.12.0-win-x64\npm.ps1 cannot be loaded because running scripts is disabled on this system.
```

**This happens because:**
1. Windows PowerShell blocks scripts by default (security feature)
2. Your Node.js is in Downloads folder (non-standard location)

---

## ✅ Solution (Choose One)

### **Option 1: Fix PowerShell Execution Policy** ⭐ RECOMMENDED

**Run PowerShell as Administrator:**
1. Press `Windows + X`
2. Click "Windows PowerShell (Admin)" or "Terminal (Admin)"
3. Run this command:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

4. Type `Y` and press Enter
5. Close and reopen PowerShell
6. Try `npm --version` again

---

### **Option 2: Use Command Prompt Instead**

npm works fine in Command Prompt (cmd.exe) without execution policy issues.

**Steps:**
1. Press `Windows + R`
2. Type `cmd` and press Enter
3. Navigate to frontend folder:
```cmd
cd "c:\Users\saite\Desktop\MutXplorer STEP 2 - Copy\frontend"
```
4. Install dependencies:
```cmd
npm install
```
5. Start React:
```cmd
npm run dev
```

---

### **Option 3: Use the Batch Script I Created**

Just double-click:
```
START_REACT_FRONTEND.bat
```

This automatically:
- Adds Node.js to PATH
- Installs dependencies (first time)
- Starts React server

**Works without fixing PowerShell!**

---

### **Option 4: Reinstall Node.js Properly**

Your Node.js is in Downloads folder, which is unusual.

**Proper installation:**
1. Uninstall current Node.js
2. Download from: https://nodejs.org/
3. Run installer (it will install to `C:\Program Files\nodejs\`)
4. Restart computer
5. npm will work everywhere

---

## 🎯 Quick Fix (Right Now)

**Easiest solution - Use Command Prompt:**

```cmd
# Open Command Prompt (not PowerShell)
cd "c:\Users\saite\Desktop\MutXplorer STEP 2 - Copy\frontend"
npm install
npm run dev
```

**Or just double-click:**
```
START_REACT_FRONTEND.bat
```

---

## 📋 After Fixing

Once npm works, you can:

```powershell
# Install React dependencies
cd "c:\Users\saite\Desktop\MutXplorer STEP 2 - Copy\frontend"
npm install

# Start React frontend
npm run dev
```

Then open: **http://localhost:5173**

---

## ✅ Verification

**Test if npm works:**
```powershell
npm --version
# Should show: 10.x.x
```

**Test if React works:**
```powershell
cd frontend
npm run dev
# Should start server on port 5173
```

---

## 🎯 Recommended Approach

**For now (quickest):**
1. Use **Command Prompt** instead of PowerShell
2. Or double-click `START_REACT_FRONTEND.bat`

**For future (best):**
1. Fix PowerShell execution policy (Option 1)
2. Or reinstall Node.js properly (Option 4)

---

## 💡 Why This Happened

- Node.js in Downloads folder isn't added to system PATH
- PowerShell has stricter security than Command Prompt
- npm uses PowerShell scripts (.ps1 files)
- Windows blocks these by default

**Solution**: Either fix PowerShell policy OR use Command Prompt!
