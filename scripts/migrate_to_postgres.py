"""
Migrate data from SQLite to PostgreSQL
"""
import sqlite3
import psycopg2
from dotenv import load_dotenv
import os
import sys

load_dotenv()

def migrate_users():
    """Migrate users from SQLite to PostgreSQL"""
    print("=" * 60)
    print("MIGRATING USERS FROM SQLITE TO POSTGRESQL")
    print("=" * 60)
    
    # Check if SQLite database exists
    if not os.path.exists('mutxplorer.db'):
        print("\n⚠️  No SQLite database found (mutxplorer.db)")
        print("   This is expected if you haven't used SQLite before.")
        print("   Skipping user migration.")
        return True
    
    try:
        # Connect to SQLite
        print("\n1. Connecting to SQLite database...")
        sqlite_conn = sqlite3.connect('mutxplorer.db')
        sqlite_cur = sqlite_conn.cursor()
        
        # Get users
        sqlite_cur.execute("SELECT email, password_hash, created_at FROM users")
        users = sqlite_cur.fetchall()
        print(f"✅ Found {len(users)} users in SQLite")
        
        if len(users) == 0:
            print("   No users to migrate.")
            sqlite_conn.close()
            return True
        
        # Connect to PostgreSQL
        print("\n2. Connecting to PostgreSQL...")
        db_url = os.getenv('DATABASE_URL')
        pg_conn = psycopg2.connect(db_url)
        pg_cur = pg_conn.cursor()
        print("✅ Connected to PostgreSQL")
        
        # Migrate users
        print("\n3. Migrating users...")
        migrated = 0
        skipped = 0
        
        for user in users:
            email, password_hash, created_at = user
            try:
                pg_cur.execute(
                    """
                    INSERT INTO users (email, password_hash, created_at) 
                    VALUES (%s, %s, %s) 
                    ON CONFLICT (email) DO NOTHING
                    """,
                    (email, password_hash, created_at)
                )
                if pg_cur.rowcount > 0:
                    migrated += 1
                    print(f"   ✅ Migrated: {email}")
                else:
                    skipped += 1
                    print(f"   ⏭️  Skipped (exists): {email}")
            except Exception as e:
                print(f"   ❌ Failed to migrate {email}: {e}")
        
        pg_conn.commit()
        
        print(f"\n✅ Migration complete!")
        print(f"   Migrated: {migrated} users")
        print(f"   Skipped: {skipped} users")
        
        # Verify
        print("\n4. Verifying PostgreSQL users...")
        pg_cur.execute("SELECT COUNT(*) FROM users")
        total_users = pg_cur.fetchone()[0]
        print(f"✅ Total users in PostgreSQL: {total_users}")
        
        # Close connections
        sqlite_conn.close()
        pg_conn.close()
        
        # Create backup
        print("\n5. Creating SQLite backup...")
        import shutil
        backup_path = 'mutxplorer.db.backup'
        shutil.copy('mutxplorer.db', backup_path)
        print(f"✅ Backup created: {backup_path}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Migration failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def verify_postgresql():
    """Verify PostgreSQL connection and tables"""
    print("\n" + "=" * 60)
    print("VERIFYING POSTGRESQL DATABASE")
    print("=" * 60)
    
    try:
        db_url = os.getenv('DATABASE_URL')
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        
        # Check tables
        cur.execute("""
            SELECT tablename FROM pg_tables 
            WHERE schemaname='public'
            ORDER BY tablename
        """)
        tables = [t[0] for t in cur.fetchall()]
        
        print(f"\n✅ Found {len(tables)} tables:")
        for table in tables:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            count = cur.fetchone()[0]
            print(f"   - {table}: {count} rows")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Verification failed: {e}")
        return False

if __name__ == "__main__":
    print("\n" + "🗄️" * 30)
    print(" POSTGRESQL MIGRATION SCRIPT")
    print("🗄️" * 30 + "\n")
    
    # Verify PostgreSQL first
    if not verify_postgresql():
        print("\n❌ PostgreSQL verification failed!")
        print("   Please ensure PostgreSQL is running and .env is configured.")
        sys.exit(1)
    
    # Migrate users
    if migrate_users():
        print("\n" + "=" * 60)
        print("✅ MIGRATION COMPLETE!")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Verify users can log in")
        print("2. Run: python scripts/populate_clinvar.py")
    else:
        print("\n❌ Migration incomplete - please check errors above")
        sys.exit(1)
