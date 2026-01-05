# Setup Instructions - v3.0.0

## Prerequisites

- **Docker and Docker Compose** (v20.10+) - Required for PostgreSQL database
- **Git** for version control
- **Python 3.9+** for local development
- **PostgreSQL Client Tools** (optional) - for pg_dump/pg_restore backups

## Special Setup for Corporate Networks (Zscaler/Proxy)

If you're behind a corporate firewall or using Zscaler, use the dedicated setup script:

```bash
./start-zscaler.sh
```

This script automatically handles SSL certificate issues and proxy configurations.

## Installation

### Quick Start (Recommended)

Use the automated setup script that detects your environment:

```bash
./start.sh
```

### Using Docker with PostgreSQL (Recommended)

1. Clone the repository:

```bash
git clone <repository-url>
cd homelab-2
```

2. Copy environment configuration:

```bash
cp .env.example .env
# PostgreSQL is configured by default - no changes needed
```

3. (Optional) Edit `.env` file to customize PostgreSQL settings:

```bash
nano .env
# DATABASE_URL=postgresql://homelab_user:homelab_password@db:5432/homelab_db
# DB_POOL_SIZE=10
# DB_MAX_OVERFLOW=20
```

4. Start PostgreSQL and the application:

```bash
# Development mode (recommended)
./start.sh
# Choose option 1 for development mode with live reload

# OR Production mode
docker-compose up -d --build
```

5. Access the application at `http://localhost:5000`

6. Monitor startup and verify PostgreSQL connection:

```bash
# View logs
docker-compose logs -f

# Check PostgreSQL health
docker-compose exec db pg_isready -U homelab_user

# Verify application can connect
python3 check_postgresql.py
```

### Local Development Setup

#### Option 1: With PostgreSQL (Recommended)

1. Start PostgreSQL in Docker:

```bash
docker-compose up -d db
```

2. Create a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Configure environment:

```bash
cp .env.example .env
# DATABASE_URL is already set for PostgreSQL
```

5. Initialize the database:

```bash
./init_db.sh
# OR manually:
flask db upgrade
```

6. Run the application:

```bash
python run.py
# Access at http://localhost:5001
```

#### Option 2: With SQLite (Development Only)

1. Create a virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Configure for SQLite:

```bash
echo "DATABASE_URL=sqlite:///data/homelab.db" > .env
```

4. Initialize the database:

```bash
./init_db.sh
```

5. Run the application:

```bash
python run.py
```

#### Option 3: Standalone (Zero Dependencies)

For quick testing without any external dependencies:

```bash
python3 simple_app.py
# Uses built-in SQLite, no Flask/PostgreSQL needed
# Access at http://localhost:5000
```

## Configuration

### Environment Variables

**Database Configuration (v3.0.0):**
- `DATABASE_URL`: Database connection string
  - PostgreSQL: `postgresql://user:password@host:5432/dbname`
  - SQLite: `sqlite:///data/homelab.db`
- `DB_POOL_SIZE`: PostgreSQL connection pool size (default: 10)
- `DB_MAX_OVERFLOW`: Max overflow connections (default: 20)
- `DB_POOL_TIMEOUT`: Connection timeout in seconds (default: 30)
- `DB_POOL_RECYCLE`: Connection recycle time (default: 3600)

**Application Configuration:**
- `SECRET_KEY`: Flask secret key for sessions (auto-generated if not set)
- `FLASK_ENV`: Environment (development/production)

### PostgreSQL Connection Examples

**Docker Compose (default):**
```bash
DATABASE_URL=postgresql://homelab_user:homelab_password@db:5432/homelab_db
```

**External PostgreSQL Server:**
```bash
DATABASE_URL=postgresql://myuser:mypass@192.168.1.100:5432/homelab
```

**SQLite Fallback:**
```bash
DATABASE_URL=sqlite:///data/homelab.db
```

### Default Categories

The application comes with default device categories:

- Server (Blue)
- Network (Green)
- Storage (Orange)
- Security (Red)
- IoT (Purple)

## Platform Support

### x64 Systems

Standard Docker images work out of the box.

### Raspberry Pi (ARM)

Uses multi-architecture Docker images. No additional configuration needed.

## Migrating from SQLite to PostgreSQL (v2.x → v3.0.0)

If you're upgrading from version 2.x with existing SQLite data:

### Step 1: Backup Your Data

```bash
# Backup SQLite database
cp data/homelab.db data/homelab.db.backup-$(date +%Y%m%d)

# Backup using backup utility (recommended)
python3 backup_restore.py backup --format json
```

### Step 2: Start PostgreSQL

```bash
# Start PostgreSQL container
docker-compose up -d db

# Wait for PostgreSQL to be ready (30 seconds)
sleep 30

# Verify PostgreSQL is running
docker-compose exec db pg_isready -U homelab_user
```

### Step 3: Run Migration Script

```bash
# Automatic migration with default settings
python3 migrate_to_postgresql.py

# OR specify custom database URLs
python3 migrate_to_postgresql.py \
  --source sqlite:///data/homelab.db \
  --target postgresql://homelab_user:homelab_password@localhost:5432/homelab_db

# Dry run to preview migration
python3 migrate_to_postgresql.py --dry-run
```

### Step 4: Verify Migration

```bash
# Run health check with data verification
python3 check_postgresql.py --verify-data

# Check row counts match
python3 check_postgresql.py --verify-data --benchmark
```

### Step 5: Update Configuration

```bash
# Update .env to use PostgreSQL
nano .env
# Ensure: DATABASE_URL=postgresql://homelab_user:homelab_password@db:5432/homelab_db
```

### Step 6: Start Application

```bash
# Start the full application
./start.sh

# OR with Docker Compose
docker-compose up -d
```

### Migration Features

- **Automatic Table Detection**: Migrates all tables in correct dependency order
- **Data Verification**: Counts rows before and after migration
- **Sequence Reset**: Automatically resets PostgreSQL sequences for auto-increment fields
- **Error Handling**: Rollback on failure, preserves source database
- **Dry Run Mode**: Preview migration without making changes
- **Progress Tracking**: Color-coded output shows migration status

### Rollback Procedure

If migration fails or you need to rollback:

```bash
# 1. Stop the application
docker-compose down

# 2. Restore SQLite backup
cp data/homelab.db.backup-YYYYMMDD data/homelab.db

# 3. Update .env to use SQLite
echo "DATABASE_URL=sqlite:///data/homelab.db" > .env

# 4. Restart with SQLite
python run.py
```

## Troubleshooting

### Common Issues

1. **Port 5000 already in use**: Change the port in `docker-compose.yml`
2. **Database connection errors**: 
   - Check `DATABASE_URL` in `.env`
   - Verify PostgreSQL is running: `docker-compose ps`
   - Check logs: `docker-compose logs db`
3. **Permission issues**: Ensure Docker has proper permissions
4. **Migration fails**: 
   - Check PostgreSQL is ready: `python3 check_postgresql.py`
   - Verify source database exists: `ls -lh data/homelab.db`
   - Review migration logs for specific errors
5. **PostgreSQL won't start**:
   - Check disk space: `df -h`
   - Remove old volumes: `docker-compose down -v` (⚠️ deletes data!)
   - Check PostgreSQL logs: `docker-compose logs db`

### Database Performance

**Optimize PostgreSQL:**
```bash
# Run optimization script
python3 optimize_db.py

# Manual PostgreSQL optimization
docker-compose exec db psql -U homelab_user -d homelab_db -c "VACUUM ANALYZE;"
```

**Check Connection Pool Status:**
```bash
python3 check_postgresql.py --benchmark
```

### Logs

View application logs:

```bash
docker-compose logs -f web
```

View database logs:

```bash
docker-compose logs -f db
```

View PostgreSQL query logs (debugging):

```bash
# Enable query logging in docker-compose.yml
# Add to db service environment:
#   POSTGRES_INITDB_ARGS: "-c log_statement=all"
docker-compose restart db
docker-compose logs -f db
```
