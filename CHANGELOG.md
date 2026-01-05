# Changelog

All notable changes to the Homelab Device Tracker project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [3.0.0] - 2024-12-05

### 🎉 Major Release: PostgreSQL Migration

This is a major version release that adds production-grade PostgreSQL database support while maintaining backward compatibility with SQLite for development environments.

### Added

#### Database Layer
- **PostgreSQL Support**: Full production PostgreSQL 13+ compatibility with connection pooling
- **Multi-Database Configuration**: Automatic database detection via `DATABASE_URL` environment variable
- **Database Migration Script** (`migrate_db.py`): Database-agnostic migration utility using SQLAlchemy Inspector
- **Database Optimization** (`optimize_db.py`): Cross-database performance optimization with proper index creation
- **Database Initialization** (`init_db.sh`): Enhanced initialization script with PostgreSQL health checks and Docker support

#### Backup & Restore
- **Multi-Format Backup System** (`backup_restore.py`):
  - JSON format (database-agnostic, human-readable)
  - PostgreSQL native backup (`pg_dump`)
  - SQLite file-based backup
- **Automatic Restore**: Intelligent restore with format auto-detection
- **Data Validation**: Comprehensive pre-restore and post-restore validation
- **Error Recovery**: Automatic rollback on restore failure

#### Deployment Options
- **Production Docker Compose**: PostgreSQL-based deployment with persistent volumes
- **Development Docker Compose** (`docker-compose.dev.yml`): SQLite-based quick development setup
- **Corporate Network Support** (`docker-compose.zscaler.yml`): Proxy-aware configuration for enterprise environments
- **Standalone Mode** (`simple_app.py`): Zero-dependency single-file application for testing

#### Run Scripts
- **Smart Development Runner** (`run-dev.sh`): Auto-detects environment and launches appropriate configuration
- **Zscaler Support** (`start-zscaler.sh`): Specialized script for corporate proxy environments
- **Standard Launcher** (`start.sh`): Production deployment with PostgreSQL auto-detection

#### Testing Infrastructure
- **PostgreSQL Test Support**: pytest configuration with optional PostgreSQL testing via `PYTEST_DATABASE_URL`
- **Dual Database Testing**: Automatic test database creation/cleanup for both SQLite and PostgreSQL
- **Performance Benchmarks** (`benchmark_databases.py`): Comprehensive performance comparison between SQLite and PostgreSQL
- **Health Check Script** (`check_postgresql.py`): PostgreSQL connection validation, schema verification, and performance testing

#### Monitoring Enhancements
- **Monitoring Service** (`monitor_service.py`): Standalone background service for device health monitoring
- **Database Context Management**: Fixed Flask application context handling in background threads (resolves GitLab Issue #8)
- **Cross-Database Monitoring**: Monitoring system works with both SQLite and PostgreSQL

### Changed

#### Application Core
- **Database Engine Configuration**: Dynamic engine selection based on `DATABASE_URL` with connection pooling for PostgreSQL
- **SQLite PRAGMA Optimization**: Database-specific connection event listeners (fixed global Engine listener issue)
- **Session Management**: Improved database session handling for background services
- **Error Handling**: Enhanced error messages with database-specific troubleshooting guidance

#### Documentation
- **README.md**: Complete rewrite with v3.0.0 features, PostgreSQL deployment guide, and migration instructions
- **Setup.md**: Comprehensive setup documentation for all deployment scenarios (PostgreSQL, SQLite, Docker, standalone)
- **PROJECT_SUMMARY.md**: Updated architecture diagrams, deployment options, and progress tracking
- **ADMIN_SYSTEM_SUMMARY.md**: Added PostgreSQL-specific administration notes

#### Database Schema
- **PostgreSQL Type Compatibility**: Proper handling of PostgreSQL `TIMESTAMP` vs SQLite `DATETIME` types
- **Reserved Word Handling**: Quoted table/column names for PostgreSQL reserved words (e.g., `"user"`)
- **Index Optimization**: Database-specific index creation strategies

### Fixed

- **Backup Field Name Bug**: Corrected `operating_system_id` to `os_id` in backup_restore.py (matches Device model)
- **SQLite PRAGMA on PostgreSQL**: Fixed event listener applying SQLite commands to PostgreSQL connections
- **Application Context in Threads**: Proper Flask app context management in monitoring service background threads
- **Connection Hostname**: Updated documentation for localhost vs Docker network hostname resolution
- **Migration Column Checking**: Database-agnostic column existence checking using SQLAlchemy Inspector

### Migration Guide

#### From v2.x to v3.0.0

**For Development (SQLite)**:
No changes required! The application continues to use SQLite by default.

**For Production (PostgreSQL)**:

1. **Backup existing data**:
   ```bash
   python backup_restore.py backup --format json
   ```

2. **Start PostgreSQL**:
   ```bash
   docker-compose up -d
   ```

3. **Run migrations**:
   ```bash
   export DATABASE_URL="postgresql://homelab_user:your-password@localhost:5432/homelab_db"
   flask db upgrade
   ```

4. **Restore data**:
   ```bash
   python backup_restore.py restore backup_homelab_YYYYMMDD_HHMMSS.json
   ```

5. **Update environment**:
   ```bash
   echo 'DATABASE_URL=postgresql://homelab_user:your-password@localhost:5432/homelab_db' >> .env
   ```

6. **Restart application**:
   ```bash
   ./start.sh
   ```

### Breaking Changes

⚠️ **PostgreSQL Migration Required for Production**:
- Production deployments should migrate to PostgreSQL for improved performance, concurrency, and data integrity
- SQLite remains supported for development but is not recommended for multi-user production environments
- Environment variable `DATABASE_URL` must be set for PostgreSQL usage

⚠️ **Backup Format Changes**:
- Backup files now include format metadata
- Old JSON backups are compatible but will be migrated to new format on restore

⚠️ **Docker Compose Changes**:
- Default `docker-compose.yml` now uses PostgreSQL
- Development setups should use `docker-compose.dev.yml` for SQLite
- New volume mounts for PostgreSQL data persistence

### Performance

**Benchmark Results** (50 devices, 5 users):

| Operation | SQLite | PostgreSQL | Notes |
|-----------|--------|------------|-------|
| Simple SELECT | 0.35ms | 0.64ms | SQLite faster for small datasets |
| JOIN Query | 0.26ms | 0.97ms | PostgreSQL better at scale |
| Aggregation | 0.32ms | 0.79ms | Connection pooling helps PostgreSQL |
| Filtered Search | 0.59ms | 0.97ms | Index optimization benefits both |
| Bulk Insert (100) | 10.55ms | 21.48ms | PostgreSQL ACID compliance overhead |

**Key Insights**:
- SQLite: Faster for single-user, small datasets (<1000 devices)
- PostgreSQL: Better for production with concurrent users and larger datasets
- PostgreSQL provides superior data integrity, ACID compliance, and connection pooling

### Security

- Enhanced input validation across all database operations
- Proper SQL injection prevention with parameterized queries
- Connection string security with environment variable storage
- Database credential management via Docker secrets (production)

### Dependencies

**New**:
- `psycopg2-binary==2.9.7` - PostgreSQL adapter
- PostgreSQL 13+ (production deployment)

**Updated**:
- SQLAlchemy configuration for multi-database support
- Flask-Migrate with PostgreSQL dialect support

### Infrastructure

**Docker**:
- PostgreSQL 13-alpine container with persistent volumes
- Development and production compose configurations
- Zscaler/corporate proxy support
- Health checks for database readiness

**Testing**:
- 80% code coverage requirement maintained
- PostgreSQL integration testing support
- Performance benchmarking framework
- Automated test database management

### Documentation

**New Files**:
- `CHANGELOG.md` - This file
- `benchmark_databases.py` - Performance testing tool
- `check_postgresql.py` - PostgreSQL health check utility
- `docker-compose.dev.yml` - Development configuration
- `docker-compose.zscaler.yml` - Corporate network configuration

**Updated Files**:
- `README.md` - Complete v3.0.0 documentation (542 lines modified)
- `Setup.md` - PostgreSQL setup guide (155 lines added)
- `PROJECT_SUMMARY.md` - Architecture and status updates
- All database utility scripts with PostgreSQL support

### Contributors

Thanks to all contributors who made this release possible!

### Known Issues

- Network discovery feature temporarily disabled (will be re-enabled in v3.1.0)
- PostgreSQL connection requires localhost when accessing from outside Docker network
- First-time PostgreSQL setup may take 30-60 seconds for initialization

### Upgrade Checklist

- [ ] Backup existing SQLite database
- [ ] Review PostgreSQL requirements (disk space, memory)
- [ ] Update `DATABASE_URL` environment variable
- [ ] Run database migrations
- [ ] Restore backup data
- [ ] Verify monitoring service connectivity
- [ ] Test backup/restore with new format
- [ ] Update deployment scripts if customized
- [ ] Review logs for any migration warnings

### Support

For issues or questions:
- Check the [Setup Guide](Setup.md) for detailed instructions
- Review [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) for architecture details
- See [README.md](README.md) for quick start and common scenarios

---

## [2.4.0] - 2024-11-XX

### Added
- Enhanced device statistics and reporting
- Improved dashboard visualizations
- Export/import functionality for device configurations

### Changed
- UI improvements for better user experience
- Performance optimizations for large device lists

---

## [2.3.0] - 2024-10-XX

### Added
- Bulk operations for device management
- Professional table sorting with column headers
- Enhanced filtering capabilities

---

## [2.2.0] - 2024-09-XX

### Added
- Real-time device monitoring system
- Background health check service
- Device status history tracking
- Uptime statistics

### Fixed
- Flask application context in monitoring threads (GitLab Issue #8)

---

## [2.1.0] - 2024-08-XX

### Added
- Admin user management system
- Password recovery (admin-based, no email)
- User role management

---

## [2.0.0] - 2024-07-XX

### Added
- Full Flask application architecture
- User authentication system
- Multi-platform support (Docker, standalone)
- SQLite database backend

---

## [1.0.0] - 2024-06-XX

### Added
- Initial release
- Basic device tracking functionality
- Simple web interface
- CSV import/export

---

[3.0.0]: https://github.com/yourusername/homelab-2/compare/v2.4.0...v3.0.0
[2.4.0]: https://github.com/yourusername/homelab-2/compare/v2.3.0...v2.4.0
[2.3.0]: https://github.com/yourusername/homelab-2/compare/v2.2.0...v2.3.0
[2.2.0]: https://github.com/yourusername/homelab-2/compare/v2.1.0...v2.2.0
[2.1.0]: https://github.com/yourusername/homelab-2/compare/v2.0.0...v2.1.0
[2.0.0]: https://github.com/yourusername/homelab-2/compare/v1.0.0...v2.0.0
[1.0.0]: https://github.com/yourusername/homelab-2/releases/tag/v1.0.0
