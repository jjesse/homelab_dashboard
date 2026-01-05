# OS Management System Deployment Fix

## Problem
After implementing the OS management system with database migration, the application failed to start in Docker due to database schema mismatches and persistence issues.

## Root Causes
1. **Ephemeral Instance Database**: The app was configured to use `sqlite:///homelab.db`, which Flask resolves to `/app/instance/homelab.db` - an ephemeral directory that resets on container recreation
2. **Docker Volume Not Used**: The persistent volume mounted at `/app/data/` was not being used by the application
3. **Migration Applied to Wrong Database**: Initial migration attempts targeted `/app/data/homelab.db` but the app was actually using `/app/instance/homelab.db`

## Solution

### 1. Updated Database Configuration

**File: `.env`**
Changed:
```
DATABASE_URL=sqlite:///homelab.db
```
To:
```
DATABASE_URL=sqlite:////app/data/homelab.db
```

**File: `docker-compose.yml`**
Updated default value:
```yaml
environment:
  - DATABASE_URL=${DATABASE_URL:-sqlite:////app/data/homelab.db}
```

### 2. Applied Migration to Persistent Database

Created `apply_migration.py` script that:
- Creates `operating_system` table with proper schema
- Creates indexes for performance (user_id, is_default, name)
- Seeds 32 default operating systems
- Adds `device.os_id` column as foreign key
- Creates index on device.os_id
- Migrates existing string OS data to relationships
- Updates alembic version tracking

### 3. Verification

After fixes:
- Application responds: HTTP 200 ✓
- Database path correct: `sqlite:////app/data/homelab.db` ✓
- 32 operating systems loaded ✓
- All existing devices preserved (222 devices) ✓
- Migration tracked in alembic_version ✓

## Files Changed

1. `.env` - Updated DATABASE_URL to use persistent path
2. `docker-compose.yml` - Updated default DATABASE_URL
3. `apply_migration.py` - Created migration script for manual application

## Testing Checklist

- [x] Application starts successfully
- [x] Database uses persistent volume
- [x] Operating systems table populated
- [x] Device table has os_id column
- [x] Existing device data preserved
- [ ] UI navigation to Operating Systems page (requires authentication)
- [ ] Add custom operating system
- [ ] Edit custom operating system
- [ ] Delete custom operating system (with safety check)
- [ ] Assign OS to device
- [ ] Export/import with OS data

## Known Issues

1. **SQLite Concurrent Write Limitations**: The monitoring service may encounter "database is locked" errors when trying to write health checks while other operations are in progress. This is a known SQLite limitation and can be resolved by:
   - Using WAL mode (Write-Ahead Logging)
   - Implementing retry logic in monitoring service
   - Or migrating to PostgreSQL for production

## Next Steps

1. Test OS management UI with authentication
2. Verify form dropdown populates with database OSes
3. Test CRUD operations for custom OSes
4. Test device OS assignment
5. Update export/import to handle os_id relationships
6. Consider PostgreSQL migration for production use
