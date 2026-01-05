#!/usr/bin/env python3
"""
Direct database migration script for adding os_id column.
This script directly modifies the SQLite database to add the operating_system table
and device.os_id column without using Flask-Migrate.
"""
import sqlite3
from datetime import datetime

DB_PATH = '/app/data/homelab.db'

def check_column_exists(cursor, table, column):
    """Check if a column exists in a table."""
    cursor.execute(f"PRAGMA table_info({table})")
    columns = [row[1] for row in cursor.fetchall()]
    return column in columns

def check_table_exists(cursor, table):
    """Check if a table exists."""
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
    return cursor.fetchone() is not None

def main():
    print(f"Connecting to {DB_PATH}...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Step 1: Check and create operating_system table
        print("\n=== Step 1: Check operating_system table ===")
        if check_table_exists(cursor, 'operating_system'):
            print("✓ Table 'operating_system' already exists")
            cursor.execute("SELECT COUNT(*) FROM operating_system")
            count = cursor.fetchone()[0]
            print(f"  Current records: {count}")
        else:
            print("Creating 'operating_system' table...")
            cursor.execute("""
                CREATE TABLE operating_system (
                    id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
                    name VARCHAR(100) NOT NULL,
                    is_default BOOLEAN NOT NULL,
                    user_id INTEGER,
                    created_at DATETIME,
                    FOREIGN KEY(user_id) REFERENCES user (id)
                )
            """)
            print("✓ Table created")
            
            # Create indexes
            print("Creating indexes...")
            cursor.execute("CREATE INDEX ix_operating_system_user_id ON operating_system (user_id)")
            cursor.execute("CREATE INDEX ix_operating_system_is_default ON operating_system (is_default)")
            cursor.execute("CREATE INDEX ix_operating_system_name ON operating_system (name)")
            print("✓ Indexes created")
        
        # Step 2: Seed default OSes if table is empty
        print("\n=== Step 2: Seed default operating systems ===")
        cursor.execute("SELECT COUNT(*) FROM operating_system WHERE is_default = 1")
        default_count = cursor.fetchone()[0]
        
        if default_count == 0:
            print("Seeding 32 default operating systems...")
            now = datetime.utcnow().isoformat()
            default_oses = [
                "Windows Server 2022", "Windows Server 2019", "Windows Server 2016",
                "Windows 11", "Windows 10",
                "Ubuntu 24.04 LTS", "Ubuntu 22.04 LTS", "Ubuntu 20.04 LTS", "Ubuntu 18.04 LTS",
                "RHEL 9", "RHEL 8", "RHEL 7",
                "CentOS Stream 9", "CentOS 7",
                "Debian 12", "Debian 11", "Debian 10",
                "Rocky Linux 9", "Rocky Linux 8",
                "AlmaLinux 9", "AlmaLinux 8",
                "SUSE Linux Enterprise 15", "openSUSE Leap",
                "macOS Sonoma", "macOS Ventura", "macOS Monterey",
                "FreeBSD", "OpenBSD",
                "VMware ESXi", "Proxmox VE", "XCP-ng", "Hyper-V Server",
                "Other"
            ]
            
            for os_name in default_oses:
                cursor.execute(
                    "INSERT INTO operating_system (name, is_default, user_id, created_at) VALUES (?, 1, NULL, ?)",
                    (os_name, now)
                )
            print(f"✓ Inserted {len(default_oses)} default operating systems")
        else:
            print(f"✓ Already have {default_count} default operating systems")
        
        # Step 3: Add os_id column to device table
        print("\n=== Step 3: Add os_id column to device table ===")
        if check_column_exists(cursor, 'device', 'os_id'):
            print("✓ Column 'os_id' already exists in device table")
        else:
            print("Adding 'os_id' column to device table...")
            cursor.execute("ALTER TABLE device ADD COLUMN os_id INTEGER")
            print("✓ Column added")
            
            print("Creating index on device.os_id...")
            cursor.execute("CREATE INDEX ix_device_os_id ON device (os_id)")
            print("✓ Index created")
        
        # Step 4: Migrate existing operating_system data
        print("\n=== Step 4: Migrate existing OS data ===")
        cursor.execute("SELECT COUNT(*) FROM device WHERE os_id IS NULL AND operating_system IS NOT NULL")
        unmigrated = cursor.fetchone()[0]
        
        if unmigrated > 0:
            print(f"Migrating {unmigrated} devices with string OS values...")
            cursor.execute("SELECT DISTINCT operating_system FROM device WHERE operating_system IS NOT NULL")
            unique_oses = [row[0] for row in cursor.fetchall()]
            
            for os_name in unique_oses:
                # Find or skip matching default OS
                cursor.execute("SELECT id FROM operating_system WHERE name = ? AND is_default = 1", (os_name,))
                result = cursor.fetchone()
                
                if result:
                    os_id = result[0]
                    cursor.execute(
                        "UPDATE device SET os_id = ? WHERE operating_system = ? AND os_id IS NULL",
                        (os_id, os_name)
                    )
                    print(f"  Migrated devices with '{os_name}' to OS ID {os_id}")
        else:
            print("✓ No devices need OS data migration")
        
        # Step 5: Update alembic version
        print("\n=== Step 5: Update migration tracking ===")
        if check_table_exists(cursor, 'alembic_version'):
            cursor.execute("SELECT version_num FROM alembic_version")
            current_version = cursor.fetchone()
            if current_version and current_version[0] != 'add_operating_system_model':
                cursor.execute("UPDATE alembic_version SET version_num = 'add_operating_system_model'")
                print(f"✓ Updated alembic version from '{current_version[0]}' to 'add_operating_system_model'")
            else:
                print("✓ Alembic version already set correctly")
        else:
            print("Creating alembic_version table...")
            cursor.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL PRIMARY KEY)")
            cursor.execute("INSERT INTO alembic_version (version_num) VALUES ('add_operating_system_model')")
            print("✓ Alembic version table created")
        
        # Commit all changes
        conn.commit()
        print("\n" + "="*60)
        print("✅ MIGRATION COMPLETED SUCCESSFULLY!")
        print("="*60)
        
        # Verification
        print("\n=== Verification ===")
        cursor.execute("SELECT COUNT(*) FROM operating_system")
        os_count = cursor.fetchone()[0]
        print(f"Operating systems in DB: {os_count}")
        
        cursor.execute("PRAGMA table_info(device)")
        device_columns = [row[1] for row in cursor.fetchall()]
        print(f"Device table has os_id column: {'os_id' in device_columns}")
        
        cursor.execute("SELECT COUNT(*) FROM device WHERE os_id IS NOT NULL")
        migrated_devices = cursor.fetchone()[0]
        print(f"Devices with os_id set: {migrated_devices}")
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        conn.rollback()
        return 1
    finally:
        conn.close()
    
    return 0

if __name__ == '__main__':
    exit(main())
