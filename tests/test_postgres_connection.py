import psycopg2
from dotenv import load_dotenv
import os

load_dotenv()

def test_postgres_connection():
    """Test PostgreSQL connection"""
    db_url = os.getenv("DATABASE_URL")
    
    print("Testing PostgreSQL connection...")
    print(f"Database URL: {db_url[:40]}...")
    
    try:
        conn = psycopg2.connect(db_url)
        print("✅ PostgreSQL connection successful!")
        
        cur = conn.cursor()
        
        # Test 1: Get version
        cur.execute("SELECT version();")
        version = cur.fetchone()[0]
        print(f"✅ PostgreSQL version: {version[:50]}...")
        
        # Test 2: List tables
        cur.execute("""
            SELECT tablename FROM pg_tables 
            WHERE schemaname='public'
            ORDER BY tablename;
        """)
        tables = cur.fetchall()
        if tables:
            print(f"✅ Found {len(tables)} tables:")
            for table in tables:
                print(f"   - {table[0]}")
        else:
            print("⚠️  No tables found (database needs initialization)")
        
        # Test 3: Check connection settings
        cur.execute("SHOW max_connections;")
        max_conn = cur.fetchone()[0]
        print(f"✅ Max connections: {max_conn}")
        
        conn.close()
        print("\n✅ All connection tests passed!")
        return True
        
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return False

if __name__ == "__main__":
    success = test_postgres_connection()
    exit(0 if success else 1)
