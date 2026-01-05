# Homelab Device Tracker v3.0.0

A comprehensive web application for tracking and managing homelab devices with **PostgreSQL database support**, **professional dashboard sorting**, **bulk operations UI**, **monitoring system**, **admin user management**, and advanced security features with multi-platform support.

## 🎉 What's New in v3.0.0

### 🗄️ **PostgreSQL Database Support**
- **Production-Ready Database**: PostgreSQL as the default database engine for better concurrency and performance
- **Automatic Migration**: Seamless migration from SQLite to PostgreSQL with data preservation
- **Connection Pooling**: Optimized database connections with configurable pool sizes
- **Health Checks**: Automatic PostgreSQL readiness checks before application startup
- **Native Backups**: PostgreSQL pg_dump/pg_restore support for efficient backups
- **SQLite Fallback**: Maintains SQLite support for development and testing environments

## ✨ Features

### 🏠 **Core Device Management**
- **Device Tracking**: Monitor hostname, IP address, category, network, hypervisor, and status
- **User Authentication**: Secure login system with user-specific device visibility
- **Category Management**: Color-coded categories with custom creation and editing
- **Device Status**: Real-time status indicators (online/offline/unknown) with visual badges
- **Last Seen Tracking**: Human-readable timestamps showing when devices were last active
- **Professional Dashboard Sorting**: Click any column header to sort - Status, Hostname, Short Name, IP Address, Category, Network, Last Seen ✅ NEW v2.3.0
- **Bulk Device Operations**: Select multiple devices for bulk delete, category change, status update, and export ✅ ENHANCED v2.3.0

### 🗺️ **Network Topology Visualization** ✅ **NEW FEATURE**
- **Interactive Graph Visualization**: Vis.js-powered network topology showing device relationships
- **Hypervisor Relationships**: Visual connections between VMs and their hypervisors
- **Network Groupings**: Devices organized by network with smart clustering
- **Network-to-Network Connections**: Define and visualize how networks interconnect (e.g., Server Network → Internet) ✅ NEW
- **Device Type Indicators**: Physical vs Virtual machine visual distinction
- **Status-Based Coloring**: Green/red/yellow borders for online/offline/unknown devices
- **Interactive Controls**: Drag nodes, zoom, pan, toggle physics simulation
- **Export Topology**: Download network diagram as PNG image for documentation ✅ NEW
- **Smart Filtering**: Show/hide physical devices, VMs, or network groups
- **Statistics Dashboard**: Real-time counts for devices, networks, connections, and hypervisors
- **Device Details Panel**: Click any node to see full device information
- **Security-Hardened**: XSS protection, authentication required, rate limiting
- **Network Connection Management**: Dedicated UI for creating directional network relationships

### 🔐 **Admin User Management** ✅ **TESTED & VERIFIED**
- **Automatic Admin Setup**: First registered user automatically becomes administrator
- **Password Recovery**: Admin-based password reset system with temporary passwords
- **User Management**: Complete admin panel for managing all users
- **Admin Privileges**: Grant/revoke admin status with safety restrictions
- **User Operations**: Admin can reset passwords, manage privileges, and delete users
- **Security Safeguards**: Cannot modify own admin status, maintains at least one admin
- **Production Ready**: Comprehensive testing completed - all features working correctly
- **No Email Required**: Perfect for homelab environments without email infrastructure

### ⚡ **Monitoring System** ✅ **v2.2.0 COMPLETE**
- **Monitoring Configuration Interface**: Complete web interface for monitoring settings ✅ WORKING
- **Device Health Monitoring**: Full monitoring system with proper error handling and session management ✅ WORKING
- **Background Monitoring Service**: Enhanced background monitoring with improved context management
- **Monitoring Routes**: Robust error handling, database session management, and CSRF protection ✅ COMPLETE
- **Form Validation**: Flask-WTF forms with proper import structure and validation ✅ COMPLETE
- **Status**: Monitoring system fully functional - GitLab Issue #8 resolved ✅

### 📊 **Analytics & Reporting**
- **Statistics Dashboard**: Interactive charts showing device distribution by category, network, and hypervisor
- **Uptime Metrics**: 7-day and 30-day uptime percentage tracking
- **Response Time Analysis**: Average response time monitoring and trends
- **Status Change History**: Complete log of device status transitions
- **Data Export/Import**: Full CSV format support for device lists with validation
- **Advanced Search**: Real-time device search with filtering by category and network
- **Network Grouping**: Organize devices by network with collapsible groups

### 🔌 **API & Integration**
- **REST API**: Complete API endpoints for external integration
- **API Documentation**: Interactive documentation with examples
- **JSON Export**: Programmatic access to device data
- **Health Monitoring**: API health checks and status endpoints

### 🎨 **User Experience**
- **Dark/Light Theme**: Toggle between themes with persistent preferences
- **Responsive Design**: Mobile-optimized interface accessible from any device
- **Interactive Charts**: Dynamic visualizations with Chart.js
- **Intuitive Navigation**: Clean, modern interface with Bootstrap 5
- **Professional Table Sorting**: Enterprise-grade sortable columns with visual indicators ✅ NEW v2.3.0
- **Bulk Operations Interface**: Professional bulk device management with floating toolbar ✅ NEW v2.3.0
- **Smart Form Controls**: Enhanced checkboxes, dropdowns, and confirmation dialogs ✅ NEW v2.3.0

### 🔧 **Technical Features**
- **Multi-Platform**: Runs on x64 and Raspberry Pi via Docker
- **Corporate Network Support**: Special configurations for Zscaler/proxy environments
- **Database Migrations**: Automatic schema updates and data preservation
- **Error Handling**: Comprehensive validation and user feedback

### 🌐 **Network Discovery** ⏸️ *Temporarily Disabled*
> **Note**: Network discovery features have been temporarily disabled for stability while core functionality is prioritized. All code is preserved in Git history for future re-enablement.

**Available Features** (when re-enabled):
- **Automatic Network Detection**: Discover local network ranges automatically
- **NMAP Integration**: Advanced port scanning and device detection
- **Network Range Scanning**: Custom IP range scanning with configurable options
- **Device Auto-Import**: Bulk import discovered devices with category assignment
- **Ping Fallback**: Reliable device detection with multiple scanning methods
- **Real-time Progress**: Live progress tracking during network discovery operations

### 🔧 **Monitoring & Alerting** (v2.2.0 Complete)
- **Monitoring Configuration Interface**: Complete web interface for configuring monitoring settings ✅ COMPLETE
- **Device Health Monitoring**: Full monitoring system with error handling and session management ✅ COMPLETE
- **Background Monitoring Service**: Enhanced monitoring service with improved application context handling ✅ WORKING
- **Form-based Configuration**: User-friendly monitoring setup through web interface ✅ COMPLETE
- **Issue Resolution**: GitLab Issue #8 monitoring page errors completely resolved ✅ CLOSED
- **Status**: Monitoring system fully functional and production-ready ✅

## Technology Stack

- **Backend**: Python Flask with SQLAlchemy ORM and Flask-SocketIO
- **Database**: PostgreSQL 13 (production) / SQLite (development fallback)
- **Database Driver**: psycopg2-binary for PostgreSQL connectivity
- **Connection Pooling**: SQLAlchemy connection pooling with configurable parameters
- **Frontend**: HTML5/CSS3/JavaScript with Bootstrap 5 and interactive features
- **Authentication**: Flask-Login with secure session management and admin system
- **User Management**: Admin-based password recovery and user administration
- **Device Management**: Professional sorting, bulk operations, and advanced filtering
- **Monitoring**: Enhanced monitoring configuration interface with background services
- **Table Interface**: Enterprise-grade sortable columns with FontAwesome indicators
- **Bulk Operations**: Professional UI with floating toolbar and confirmation dialogs
- **Charts**: Chart.js for interactive data visualization
- **API**: RESTful endpoints with JSON responses
- **Network Discovery**: NMAP, python-nmap, netaddr, ping3 (temporarily disabled)
- **Containerization**: Docker & Docker Compose with multi-arch support
- **Security**: CSRF protection, rate limiting, input validation, admin access controls
- **Backup System**: Multi-format backups (JSON, PostgreSQL native, SQLite file)

## 🚀 Quick Start

### 🐳 Docker Deployment (Recommended)

**Default Setup with PostgreSQL:**
```bash
# Clone the repository
git clone <your-repo-url>/homelab-2.git
cd homelab-2

# Copy and configure environment
cp .env.example .env
# PostgreSQL is configured by default - no changes needed for development

# Start the application (PostgreSQL + Web app)
./start.sh
# Choose option 1 for development mode

# Access at http://localhost:5000
```

**PostgreSQL Configuration (already set in .env.example):**
```bash
DATABASE_URL=postgresql://homelab_user:homelab_password@db:5432/homelab_db
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
```

### 🛑 Starting and Stopping
```bash
# Start application
./start-simple.sh              # Start with automatic migrations

# Stop application  
./stop.sh                      # Simple stop
./stop.sh --cleanup           # Stop + cleanup old containers/images

# Manual Docker commands (alternative)
docker compose -f docker-compose.dev.yml up -d --build    # Start
docker compose -f docker-compose.dev.yml down             # Stop
docker compose -f docker-compose.dev.yml logs -f          # View logs
```

### 🐍 Local Python Development

**With PostgreSQL (Recommended):**
```bash
# Start PostgreSQL in Docker
docker-compose up -d db

# Set up Python virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment for PostgreSQL
cp .env.example .env
# DATABASE_URL is already set for PostgreSQL

# Initialize database
./init_db.sh

# Run the application
python run.py
# Access at http://localhost:5001
```

**With SQLite (Development Only):**
```bash
# Set up Python virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment for SQLite
echo "DATABASE_URL=sqlite:///data/homelab.db" > .env

# Initialize database
./init_db.sh

# Run the application
python run.py
# Access at http://localhost:5001
```

### 👨‍💼 **First-Time Admin Setup**

After starting the application:

1. **Register First User**: Navigate to `/auth/register`
   - This user automatically becomes the administrator
   - You'll see a message: "As the first user, you have been granted administrator privileges"

2. **Access Admin Panel**: Click "Admin" in the navigation menu
   - Manage all users in the system
   - Reset passwords for other users
   - Grant/revoke admin privileges
   - Delete users (with device cleanup)

3. **Password Recovery**: If any user forgets their password:
   - Admin can reset it via the Admin panel
   - System generates a 12-character temporary password
   - User logs in with temporary password and changes it

### 🔐 Corporate Networks (Zscaler/Proxy)
```bash
# For corporate networks with SSL inspection
./start-zscaler.sh
# Uses docker-compose.zscaler.yml with PostgreSQL
```

### 💾 Database Migration from SQLite to PostgreSQL

If you're upgrading from v2.x with existing SQLite data:

```bash
# 1. Backup your existing SQLite database
cp data/homelab.db data/homelab.db.backup

# 2. Start PostgreSQL container
docker-compose up -d db

# 3. Wait for PostgreSQL to be ready
python3 check_postgresql.py

# 4. Run migration script
python3 migrate_to_postgresql.py \
  --source sqlite:///data/homelab.db \
  --target postgresql://homelab_user:homelab_password@localhost:5432/homelab_db

# 5. Verify migration
python3 check_postgresql.py --verify-data

# 6. Update .env to use PostgreSQL
# DATABASE_URL=postgresql://homelab_user:homelab_password@db:5432/homelab_db

# 7. Start the application
./start.sh
```

### 📋 Quick Reference Commands
```bash
# Daily operations
./start-simple.sh             # Start application
./stop.sh                     # Stop application  
./stop.sh --cleanup          # Stop + cleanup

# Maintenance
docker compose -f docker-compose.dev.yml logs -f    # View logs
docker exec homelab-2-web-1 bash -c "flask db upgrade"  # Manual migrations

# Emergency
docker stop $(docker ps -q)   # Stop all containers
```

## 📁 Project Structure

```
homelab-2/
├── app/
│   ├── __init__.py          # Flask app factory with CSRF protection
│   ├── models.py            # Database models (User, Device, Category)
│   ├── routes.py            # Application routes and business logic
│   ├── forms.py             # WTForms for validation
│   ├── api.py               # REST API endpoints
│   ├── network_discovery.py # Network discovery and scanning module
│   └── templates/           # Jinja2 templates
│       ├── base.html        # Base template with theme support
│       ├── auth/            # Authentication templates
│       └── devices/         # Device management templates
│           ├── dashboard.html      # Main dashboard
│           └── network_discovery.html # Network discovery interface
├── static/
│   ├── css/main.css         # Enhanced CSS with theme variables
│   └── js/main.js           # JavaScript with theme toggle
├── data/                    # SQLite database storage
├── instance/                # Flask instance folder
├── uploads/                 # File upload storage
├── run.py                   # Application entry point (renamed from app.py)
├── migrate_db.py           # Database migration script
├── simple_app.py           # Lightweight standalone version
├── Dockerfile              # Multi-arch container definition
├── docker-compose.yml      # Production deployment
├── docker-compose.dev.yml  # Development deployment
├── requirements.txt        # Python dependencies
└── Documentation/
    ├── README.md           # This file
    ├── Setup.md            # Detailed setup instructions
    ├── Advancements.md     # Development progress log
    └── TODO.md             # Task tracking and roadmap
```

## 🎯 Key Features in Detail

### Device Management
- **Professional Dashboard**: Sortable table interface with all columns clickable
- **Real-time Search**: Instant search across hostname, IP, and network fields
- **Column Sorting**: Click any header to sort - Status, Hostname, Short Name, IP Address, Category, Network, Last Seen
- **Bulk Operations**: Select multiple devices for bulk delete, category change, status update, export
- **Smart Filtering**: Category-based filtering with visual indicators
- **Network Organization**: Group devices by network with expandable sections

### Analytics Dashboard
- **Interactive Charts**: Device distribution by category, network, and hypervisor
- **Export Capabilities**: CSV export with all device metadata
- **Usage Statistics**: Track device counts and network utilization
- **Real-time Stats**: Live device status monitoring and categorization

### Network Discovery & Monitoring
- **Automatic Network Detection**: Discover and scan local network ranges
- **Custom Range Scanning**: Configure specific IP ranges for targeted discovery
- **Device Auto-Import**: Bulk import discovered devices with smart categorization
- **Progress Tracking**: Real-time scanning progress with detailed results
- **Multiple Detection Methods**: NMAP + ping fallback for comprehensive coverage

### API Integration
- **RESTful Endpoints**: `/api/devices`, `/api/categories`, `/api/statistics`
- **Authentication**: Session-based API security
- **Documentation**: Built-in API docs at `/devices/api-docs`

## 🛠️ Development

### Project Scripts
```bash
./start-simple.sh             # Start application (recommended)
./stop.sh                     # Stop application
./stop.sh --cleanup           # Stop + cleanup old containers
./init_db.sh                  # Initialize database (local Python only)
```

### Database Migrations
```bash
# Automatic (recommended - handled by startup scripts)
./start.sh  # Automatically runs migrations on startup

# Manual migration commands (PostgreSQL)
docker exec homelab-2-web-1 bash -c "flask db upgrade"     # Apply migrations
docker exec homelab-2-web-1 bash -c "flask db migrate -m 'description'"     # Create new migration

# Check migration status
docker exec homelab-2-web-1 bash -c "flask db current"
docker exec homelab-2-web-1 bash -c "flask db history"
```

### Database Backups

**PostgreSQL Native Backup (Recommended):**
```bash
# Create PostgreSQL backup
python3 backup_restore.py backup --format postgresql

# Restore PostgreSQL backup
python3 backup_restore.py restore --file backup_postgresql_20241205_120000.dump --format postgresql
```

**JSON Backup (Database-Agnostic):**
```bash
# Create JSON backup (works with both SQLite and PostgreSQL)
python3 backup_restore.py backup --format json

# Restore JSON backup
python3 backup_restore.py restore --file backup_homelab_20241205_120000.json
```

**SQLite File Backup:**
```bash
# Direct SQLite database file backup
python3 backup_restore.py backup --format sqlite-file
```

### Environment Configuration
```bash
# Copy and edit environment file
cp .env.example .env
# Set SECRET_KEY, DATABASE_URL, etc. (optional for development)
```

## 🔄 Updating Your Docker Deployment

### Standard Update Process

When updating to new code versions, follow this workflow to rebuild containers while preserving your data:

```bash
# 1. Pull latest code from Git
git pull

# 2. Stop running containers
docker-compose down
# OR use the convenience script
./stop.sh

# 3. Rebuild containers with latest code (no cache ensures fresh build)
docker-compose build --no-cache

# 4. Start updated containers
docker-compose up -d

# 5. Verify the application is running
docker-compose logs -f web
```

### Quick Update Script
```bash
# All-in-one update command
git pull && docker-compose down && docker-compose build --no-cache && docker-compose up -d
```

### Using Included Scripts
```bash
# For development deployments
git pull
./stop.sh
./start-simple.sh  # Automatically rebuilds if needed

# For Zscaler/corporate environments
git pull
./stop.sh
./start-zscaler.sh
```

### What Gets Updated vs Preserved

**✅ Preserved During Updates** (Your data is safe):
- **PostgreSQL Database**: All data persists in the `postgres_data` Docker volume
- **SQLite Database**: All devices and data in `./data/homelab.db` (if using SQLite)
- User accounts and authentication
- Category configurations
- Operating system definitions
- Device monitoring history
- Uploaded CSV files (`./uploads/`)

**🔄 Updated During Rebuild**:
- Application code and bug fixes
- Python dependencies
- Docker container configuration
- Database schema (via automatic migrations)

### Data Backup Best Practices

While your data persists through updates, it's good practice to backup before major version updates:

```bash
# Backup PostgreSQL database (recommended)
python3 backup_restore.py backup --format postgresql
# Creates: backup_postgresql_YYYYMMDD_HHMMSS.dump

# Backup as JSON (portable between databases)
python3 backup_restore.py backup --format json
# Creates: backup_homelab_YYYYMMDD_HHMMSS.json

# Backup SQLite database (if using SQLite)
cp data/homelab.db data/homelab.db.backup-$(date +%Y%m%d)

# Backup uploads folder
tar -czf uploads-backup-$(date +%Y%m%d).tar.gz uploads/

# Backup PostgreSQL Docker volume (complete backup)
docker run --rm -v homelab-2_postgres_data:/data -v $(pwd):/backup \
  alpine tar czf /backup/postgres_data_backup_$(date +%Y%m%d).tar.gz /data
```

### Rollback Procedure

If an update causes issues, you can rollback:

```bash
# 1. Stop the new version
docker-compose down

# 2. Restore previous database (if backed up)
cp data/homelab.db.backup-YYYYMMDD data/homelab.db

# 3. Checkout previous Git version
git log --oneline  # Find the commit hash
git checkout <previous-commit-hash>

# 4. Rebuild and start
docker-compose build --no-cache
docker-compose up -d
```

### Troubleshooting Updates

**Issue: "Port 5000 already in use"**
```bash
# Check what's using the port
sudo lsof -i :5000

# Force stop and restart
docker-compose down
docker-compose up -d
```

**Issue: "Database migration failed"**
```bash
# Manual migration
docker exec homelab-2-web-1 bash -c "cd /app && flask db upgrade"

# If that fails, check migration status
docker exec homelab-2-web-1 bash -c "cd /app && flask db current"
```

**Issue: "Container won't start after update"**
```bash
# Check logs for errors
docker-compose logs web

# Remove all containers and volumes (WARNING: This deletes data unless backed up)
docker-compose down -v  # Only use if you have backups!

# Rebuild from scratch
docker-compose build --no-cache
docker-compose up -d
```

### Version-Specific Migration Notes

**v2.x → v3.0.0**: PostgreSQL migration (see "Database Migration from SQLite to PostgreSQL" section above)
  - Backup your SQLite database before upgrading
  - Use migrate_to_postgresql.py for automatic data migration
  - PostgreSQL becomes the default database
  - SQLite still supported for development

**v2.3.0 → v2.4.0**: OS Management System added, automatic schema migration
**v2.2.0 → v2.3.0**: Bulk operations UI added, no data migration needed
**v2.1.0 → v2.2.0**: Monitoring system added, automatic schema migration
**v2.0.0 → v2.1.0**: Admin system added, first user becomes admin automatically

## 📚 Documentation

- [Setup Instructions](Setup.md) - Detailed installation and configuration
- [Project Advancements](Advancements.md) - Development progress and decisions  
- [TODO List](TODO.md) - Current roadmap and completed features
- [API Documentation](http://localhost:5000/devices/api-docs) - Interactive API reference

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

MIT License