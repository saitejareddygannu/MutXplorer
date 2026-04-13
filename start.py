#!/usr/bin/env python3
"""
MutXplorer Unified Startup Script
Starts the FastAPI backend (port 5000) + React frontend (port 3000).
Updated to reflect backend refactor (DuckDB-only, gene-agnostic).
"""

import os
import sys
import subprocess
import time
import socket
import logging
import webbrowser
import shutil

# ─────────────────────────────────────────────────────
# Logging
# ─────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  [STARTUP]  %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────────────
BACKEND_PORT  = 5000
FRONTEND_PORT = 3000
BACKEND_URL   = f"http://localhost:{BACKEND_PORT}"
FRONTEND_URL  = f"http://localhost:{FRONTEND_PORT}"

# Prefer 'frontend/' (has the /api proxy); fall back to 'MUTXPLOV/'
FRONTEND_DIRS = ["frontend", "MUTXPLOV"]

shutting_down = False


# ─────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────
def ensure_node_in_path():
    """Ensure Node.js/npm is available in the environment."""
    if shutil.which("npm"):
        return True

    # User-provided portable Node.js path
    portable_path = r"C:\Downloads\node-v24.14.1-win-x64\node-v24.14.1-win-x64"
    if os.path.isdir(portable_path):
        logger.info(f"Adding portable Node.js to PATH: {portable_path}")
        os.environ["PATH"] = portable_path + os.pathsep + os.environ.get("PATH", "")
        if shutil.which("npm"):
            return True

    return False


def is_port_open(port: int, host: str = "localhost", timeout: float = 1.0) -> bool:
    """Check if a TCP port is accepting connections."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def wait_for_port(port: int, label: str, retries: int = 30, delay: float = 1.5):
    """Block until the port is open or retries exhausted."""
    logger.info(f"Waiting for {label} on port {port}…")
    for i in range(retries):
        if is_port_open(port):
            logger.info(f"✅  {label} is ready on port {port}")
            return True
        time.sleep(delay)
    logger.error(f"❌  {label} did not respond on port {port} after {retries} attempts")
    return False


def find_frontend_dir() -> str | None:
    """Return the first frontend directory that exists."""
    root = os.getcwd()
    for d in FRONTEND_DIRS:
        path = os.path.join(root, d)
        if os.path.isdir(path) and os.path.isfile(os.path.join(path, "package.json")):
            return path
    return None


# ─────────────────────────────────────────────────────
# Pre-flight checks
# ─────────────────────────────────────────────────────
def preflight():
    """Validate the environment before attempting to start."""
    ok = True

    if not os.path.isfile("main.py"):
        logger.error("main.py not found — are you in the project root?")
        ok = False

    # Verify critical Python modules are importable
    required = ["duckdb", "fastapi", "uvicorn"]
    for mod in required:
        try:
            __import__(mod)
        except ImportError:
            logger.error(f"Missing Python module: '{mod}'  →  run: pip install {mod}")
            ok = False

    if not find_frontend_dir():
        logger.warning("No frontend directory found — will skip frontend startup.")

    return ok


# ─────────────────────────────────────────────────────
# Bootstrap DuckDB schema (non-blocking, best-effort)
# ─────────────────────────────────────────────────────
def bootstrap_database():
    """
    Run the DuckDB bootstrap once before the server starts.
    If it fails, the startup continues — uvicorn will re-bootstrap anyway.
    """
    try:
        logger.info("Bootstrapping DuckDB schema…")
        result = subprocess.run(
            [sys.executable, "-c",
             "from backend.db.connection import get_db_connection; "
             "from backend.data_ingestion.bootstrap import bootstrap_db; "
             "conn = get_db_connection(); bootstrap_db(conn); conn.close(); "
             "print('DB bootstrap OK')"],
            capture_output=True, text=True, timeout=30
        )
        if result.returncode == 0:
            logger.info(result.stdout.strip())
        else:
            logger.warning(f"DB bootstrap warning: {result.stderr.strip()[:200]}")
    except Exception as e:
        logger.warning(f"DB bootstrap skipped: {e}")


# ─────────────────────────────────────────────────────
# Process launchers
# ─────────────────────────────────────────────────────
def start_backend() -> subprocess.Popen | None:
    logger.info("Starting FastAPI backend (port 5000)…")
    cmd = [
        sys.executable, "-m", "uvicorn",
        "main:app",
        "--host", "0.0.0.0",
        "--port", str(BACKEND_PORT),
        "--reload",
    ]
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=sys.stdout,
            stderr=sys.stderr,
            cwd=os.getcwd(),
        )
        return proc
    except Exception as e:
        logger.error(f"Failed to start backend: {e}")
        return None


def start_frontend(frontend_dir: str) -> subprocess.Popen | None:
    if not ensure_node_in_path():
        logger.warning("npm not found and could not be added to PATH. Falling back to built assets.")
        return None

    logger.info(f"Starting React frontend from '{os.path.basename(frontend_dir)}' (port 3000)…")
    if os.name == "nt":
        cmd = ["cmd", "/c", "npm", "run", "dev"]
    else:
        cmd = ["npm", "run", "dev"]
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=sys.stdout,
            stderr=sys.stderr,
            cwd=frontend_dir,
        )
        return proc
    except Exception as e:
        logger.error(f"Failed to start frontend: {e}")
        return None


# ─────────────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────────────
def main():
    global shutting_down

    print()
    print("=" * 54)
    print("         MutXplorer — Gene-Agnostic Mutation Analysis")
    print("=" * 54)
    print()

    # 1. Pre-flight
    if not preflight():
        sys.exit(1)

    # 2. Bootstrap DB schema
    bootstrap_database()

    # 3. Start backend
    backend_proc = start_backend()
    if not backend_proc:
        sys.exit(1)

    # 4. Wait for backend  (up to ~45 s)
    if not wait_for_port(BACKEND_PORT, "Backend", retries=30, delay=1.5):
        logger.error("Backend did not start in time. Check for errors above.")
        backend_proc.terminate()
        sys.exit(1)

    # 5. Start frontend
    frontend_dir = find_frontend_dir()
    frontend_proc = None
    if frontend_dir:
        frontend_proc = start_frontend(frontend_dir)
        if frontend_proc:
            wait_for_port(FRONTEND_PORT, "Frontend", retries=30, delay=1.5)
        else:
            # Fallback to backend serving static files if npm start failed
            dist_path = os.path.join(frontend_dir, "dist")
            if os.path.isdir(dist_path):
                logger.info("Using pre-built frontend from 'dist/' (served by backend on port 5000).")
                global FRONTEND_URL
                FRONTEND_URL = BACKEND_URL
            else:
                logger.warning("No 'dist/' folder found for fallback. Frontend might not be accessible.")
    else:
        logger.warning("No frontend started — backend only mode.")

    # 6. Print info
    print()
    print("-" * 54)
    print("🚀  MutXplorer is running!")
    print(f"   Backend API:  {BACKEND_URL}/docs")
    if frontend_proc:
        print(f"   Frontend:     {FRONTEND_URL}")
    print("-" * 54)
    print("Press Ctrl+C to stop all servers.\n")

    # 7. Open browser
    try:
        url = FRONTEND_URL if frontend_proc else f"{BACKEND_URL}/docs"
        webbrowser.open(url)
    except Exception:
        pass

    # 8. Monitor
    try:
        while True:
            if backend_proc.poll() is not None:
                logger.error("⚠️  Backend stopped unexpectedly. Check logs above.")
                break
            if frontend_proc and frontend_proc.poll() is not None:
                logger.error("⚠️  Frontend stopped unexpectedly. Check logs above.")
                break
            time.sleep(1)

    except KeyboardInterrupt:
        print("\n\n🛑  Shutting down MutXplorer…")
        shutting_down = True

    finally:
        if backend_proc:
            backend_proc.terminate()
        if frontend_proc:
            frontend_proc.terminate()
        print("Goodbye!\n")


if __name__ == "__main__":
    main()