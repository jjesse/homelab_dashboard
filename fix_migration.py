#!/usr/bin/env python3
"""Manually apply the operating_system migration"""
import sqlite3
from datetime import datetime

conn = sqlite3.connect('/app/data/homelab.db')
cursor = conn.cursor()

try:
    # Step 1: Create operating_system table
    print('Step 1: Creating operating_system table...')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS operating_system (
            id INTEGER PRIMARY KEY,
            name VARCHAR(100) NOT NULL,
            is_default BOOLEAN DEFAULT 0,
            user_id INTEGER,
            created_at DATETIME,
            FOREIGN KEY(user_id) REFERENCES user(id)
        )
    ''')
    print('✓ Table created')
    
    # Step 2: Add indexes
    print('\nStep 2: Creating indexes...')
    cursor.execute('CREATE INDEX IF NOT EXISTS ix_operating_system_user_id ON operating_system(user_id)')
    cursor.execute('CREATE INDEX IF NOT EXISTS ix_operating_system_is_default ON operating_system(is_default)')
    cursor.execute('CREATE INDEX IF NOT EXISTS ix_operating_system_name ON operating_system(name)')
    print('✓ Indexes created')
    
    # Step 3: Seed default OSes
    print('\nStep 3: Seeding default operating systems...')
    default_os_list = [
        'Windows Server 2022', 'Windows Server 2019', 'Windows Server 2016',
        'Windows 11', 'Windows 10',
        'Ubuntu 24.04 LTS', 'Ubuntu 22.04 LTS', 'Ubuntu 20.04 LTS', 'Ubuntu 18.04 LTS',
        'CentOS 9', 'CentOS 8', 'RHEL 9', 'RHEL 8',
        'Debian 13', 'Debian 12', 'Debian 11',
        'Rocky Linux 9', 'Rocky Linux 8',
        'AlmaLinux 9', 'AlmaLinux 8',
        'SUSE Linux Enterprise 15', 'openSUSE Leap 15',
        'macOS Sonoma', 'macOS Ventura', 'macOS Monterey',
        'FreeBSD 14', 'FreeBSD 13',
        'VMware ESXi 8.0', 'VMware ESXi 7.0',
        'Proxmox VE 8', 'Proxmox VE 7',
        'Other'
    ]
    
    now = datetime.utcnow().isoformat()
    for os_name in default_os_list:
        cursor.execute(
            'INSERT INTO operating_system (name, is_default, user_id, created_at) VALUES (?, ?, ?, ?)',
            (os_name, 1, None, now)
        )
    print(f'✓ Created {len(default_os_list)} default OSes')
    
    # Step 4: Add os_id column to device table
    print('\nStep 4: Adding os_id column to device table...')
    cursor.execute('ALTER TABLE device ADD COLUMN os_id INTEGER')
    print('✓ Column added')
    
    # Step 5: Create foreign key index
    print('\nStep 5: Creating foreign key index...')
    cursor.execute('CREATE INDEX IF NOT EXISTS ix_device_os_id ON device(os_id)')
    print('✓ Index created')
    
    # Step 6: Migrate existing data
    print('\nStep 6: Migrating existing operating_system data...')
    cursor.execute('''
        UPDATE device
        SET os_id = (
            SELECT id FROM operating_system
            WHERE operating_system.name = device.operating_system
            LIMIT 1
        )
        WHERE device.operating_system IS NOT NULL
        AND device.operating_system != ''
    ''')
    migrated = cursor.rowcount
    print(f'✓ Migrated {migrated} device records')
    
    # Step 7: Update alembic version
    print('\nStep 7: Marking migration as applied...')
    cursor.execute("UPDATE alembic_version SET version_num = 'add_operating_system_model'")
    
    conn.commit()
    print('\n🎉 Migration completed successfully!')
    
    # Verify
    print('\n=== Verification ===')
    cursor.execute('SELECT COUNT(*) FROM operating_system')
    print(f'Operating systems: {cursor.fetchone()[0]}')
    
    cursor.execute('SELECT COUNT(*) FROM device WHERE os_id IS NOT NULL')
    print(f'Devices with OS assigned: {cursor.fetchone()[0]}')
    
except Exception as e:
    print(f'\n❌ Error: {e}')
    import traceback
    traceback.print_exc()
    conn.rollback()
finally:
    conn.close()
