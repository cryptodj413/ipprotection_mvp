#!/usr/bin/env python3
"""Test database connection to Aiven PostgreSQL."""
import os
import sys
from urllib.parse import urlparse
import psycopg2
from dotenv import load_dotenv

def test_connection():
    """Test connection to Aiven PostgreSQL."""
    # Load environment variables
    load_dotenv()
    
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        print("❌ ERROR: DATABASE_URL not set in .env file")
        return False
    
    try:
        # Parse connection URI
        parsed = urlparse(database_url)
        
        print(f"Connecting to: {parsed.hostname}:{parsed.port}")
        print(f"Database: {parsed.path[1:] if parsed.path.startswith('/') else parsed.path}")
        print(f"User: {parsed.username}")
        print("")
        
        # Connect to database
        conn = psycopg2.connect(
            host=parsed.hostname,
            port=parsed.port,
            user=parsed.username,
            password=parsed.password,
            database=parsed.path[1:] if parsed.path.startswith('/') else parsed.path,
            sslmode='require'
        )
        
        # Test query
        cur = conn.cursor()
        cur.execute("SELECT version();")
        version = cur.fetchone()
        
        cur.execute("SELECT current_database();")
        db_name = cur.fetchone()
        
        print("✅ Connection successful!")
        print(f"PostgreSQL version: {version[0]}")
        print(f"Current database: {db_name[0]}")
        
        # Check if tables exist
        cur.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        tables = cur.fetchall()
        
        if tables:
            print(f"\nExisting tables: {len(tables)}")
            for table in tables[:10]:  # Show first 10
                print(f"  - {table[0]}")
            if len(tables) > 10:
                print(f"  ... and {len(tables) - 10} more")
        else:
            print("\nNo tables found (database is empty)")
        
        cur.close()
        conn.close()
        return True
        
    except psycopg2.OperationalError as e:
        print(f"❌ Connection failed: {e}")
        print("\nTroubleshooting:")
        print("1. Check your Aiven service is running")
        print("2. Verify the connection URI in .env file")
        print("3. Check firewall rules allow connections from your IP")
        print("4. Ensure SSL is enabled (sslmode=require)")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)

