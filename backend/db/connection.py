import duckdb
import os
import logging

logger = logging.getLogger(__name__)

DB_PATH = os.path.join(os.getcwd(), 'mutxplorerduckdb', 'mutxplorer.duckdb')

def get_db_connection():
    """
    Returns a native DuckDB connection to the single source of truth.
    """
    # Ensure directory exists
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    try:
        con = duckdb.connect(DB_PATH)
        return con
    except Exception as e:
        logger.critical(f"Failed to connect to DuckDB at {DB_PATH}: {e}")
        raise
