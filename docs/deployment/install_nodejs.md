# Node.js Installation Guide

Since npm is not available on your system, you'll need to install Node.js first.

## Option 1: Download from Official Website (Recommended)

1. Go to https://nodejs.org/
2. Download the LTS version for Windows
3. Run the installer and follow the setup wizard
4. Restart your terminal/command prompt
5. Verify installation:
   ```bash
   node --version
   npm --version
   ```

## Option 2: Using Chocolatey (if you have it)

```bash
choco install nodejs
```

## Option 3: Using Winget (Windows 10/11)

```bash
winget install OpenJS.NodeJS
```

## After Installation

Once Node.js is installed, you can run the frontend:

```bash
cd frontend
npm install
npm run dev
```

## Alternative: Use Backend Only

If you prefer to test just the backend functionality without the frontend:

1. Run the backend: `python start.py`
2. Test the API endpoints directly:
   - Health check: http://localhost:5000/api/health
   - Gene analysis: POST to http://localhost:5000/api/analyze/gene
   - VCF analysis: POST to http://localhost:5000/api/analyze/vcf

## Testing the Backend API

You can test the API using curl or any REST client:

```bash
# Health check
curl http://localhost:5000/api/health

# Gene analysis
curl -X POST http://localhost:5000/api/analyze/gene \
  -H "Content-Type: application/json" \
  -d '{"gene_name": "BRCA1"}'
```