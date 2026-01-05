# Manual Testing Checklist - v3.0.0 PostgreSQL

**Date**: December 5, 2025  
**Version**: v3.0.0  
**Database**: PostgreSQL 13  
**Tester**: _____________

## Prerequisites

- ✅ PostgreSQL container running
- ✅ Web application accessible at http://localhost:5000
- ✅ Admin user exists: `kate` (is_admin: true)

## Test Environment Status

```bash
# Check container status
docker-compose ps

# Check database connection
docker-compose exec -T web python check_postgresql.py

# View logs if needed
docker-compose logs --tail=50 web
```

---

## 1. User Authentication Testing

### 1.1 Login
- [ ] Navigate to http://localhost:5000
- [ ] Should redirect to login page
- [ ] Enter username: `kate`
- [ ] Enter your password
- [ ] Click "Login"
- [ ] Should redirect to dashboard
- [ ] Verify username displayed in navbar

**Expected**: Successful login with redirect to dashboard  
**Actual**: _______________________________________________

### 1.2 Session Management
- [ ] Navigate to different pages (dashboard, categories, etc.)
- [ ] Session should persist across pages
- [ ] Close browser and reopen
- [ ] Session should still be active (within 30 minutes)

**Expected**: Session persists correctly  
**Actual**: _______________________________________________

### 1.3 Logout
- [ ] Click "Logout" in navbar
- [ ] Should redirect to login page
- [ ] Try accessing http://localhost:5000/devices/dashboard
- [ ] Should redirect to login (not accessible)

**Expected**: Logout successful, protected pages redirect to login  
**Actual**: _______________________________________________

---

## 2. Device CRUD Operations

### 2.1 Create Device
- [ ] Click "Add Device" or navigate to /devices/add
- [ ] Fill in required fields:
  - Hostname: `test-server-001`
  - Short Name: `test001`
  - IP Address: `192.168.1.100`
  - Category: Select any category
  - Operating System: Select any OS
  - Network Name: `home-network`
- [ ] Fill optional fields (hypervisor, notes, etc.)
- [ ] Click "Save Device"
- [ ] Should redirect to dashboard with success message
- [ ] Verify device appears in device list

**Expected**: Device created successfully  
**Actual**: _______________________________________________

### 2.2 Read/View Devices
- [ ] Navigate to dashboard
- [ ] Verify newly created device appears
- [ ] Click on device to view details
- [ ] Verify all fields display correctly
- [ ] Check device status indicator
- [ ] Verify last seen timestamp

**Expected**: Device details displayed correctly  
**Actual**: _______________________________________________

### 2.3 Update Device
- [ ] Click "Edit" on a device
- [ ] Modify some fields:
  - Change hostname to `test-server-001-updated`
  - Change status to "offline"
  - Add/modify notes
- [ ] Click "Save Device"
- [ ] Should redirect with success message
- [ ] Verify changes reflected in device list
- [ ] View device details to confirm all changes saved

**Expected**: Device updated successfully  
**Actual**: _______________________________________________

### 2.4 Delete Device
- [ ] Create a test device for deletion
- [ ] Click "Delete" on the device
- [ ] Should see confirmation dialog/page
- [ ] Confirm deletion
- [ ] Should redirect with success message
- [ ] Verify device removed from list
- [ ] Try to access deleted device URL directly
- [ ] Should show 404 or redirect

**Expected**: Device deleted successfully  
**Actual**: _______________________________________________

---

## 3. Category Management

### 3.1 View Categories
- [ ] Navigate to /devices/categories
- [ ] Verify 7 default categories appear
- [ ] Check color indicators display correctly
- [ ] Verify device counts show correctly

**Expected**: All categories displayed with accurate counts  
**Actual**: _______________________________________________

### 3.2 Create Custom Category
- [ ] Click "Add Category"
- [ ] Enter name: `Test Category`
- [ ] Choose a color (e.g., #FF5733)
- [ ] Click "Save"
- [ ] Should redirect with success message
- [ ] Verify new category appears in list
- [ ] Check color displays correctly

**Expected**: Custom category created successfully  
**Actual**: _______________________________________________

### 3.3 Edit Category
- [ ] Click "Edit" on custom category
- [ ] Change name to `Test Category Updated`
- [ ] Change color
- [ ] Click "Save"
- [ ] Verify changes reflected in list
- [ ] Create a device with this category
- [ ] Verify category name appears correctly on device

**Expected**: Category updated successfully  
**Actual**: _______________________________________________

### 3.4 Delete Category
- [ ] Try to delete a category with devices assigned
- [ ] Should show warning/error (safety check)
- [ ] Remove devices from category (reassign to another)
- [ ] Try deleting again
- [ ] Should succeed if no devices assigned
- [ ] Verify category removed from list

**Expected**: Safety checks work, deletion succeeds when safe  
**Actual**: _______________________________________________

### 3.5 Default Category Protection
- [ ] Try to delete a default category (e.g., "Server")
- [ ] Should be prevented or show warning
- [ ] Default categories should not be deletable

**Expected**: Default categories protected from deletion  
**Actual**: _______________________________________________

---

## 4. Operating System Management

### 4.1 View Operating Systems
- [ ] Navigate to /devices/operating-systems
- [ ] Verify 32 default OS options appear
- [ ] Check proper grouping (Windows, Linux, etc.)
- [ ] Verify device counts show correctly

**Expected**: All 32 default OS options displayed  
**Actual**: _______________________________________________

### 4.2 Create Custom OS
- [ ] Click "Add Operating System"
- [ ] Enter name: `Custom Linux 1.0`
- [ ] Click "Save"
- [ ] Should redirect with success message
- [ ] Verify new OS appears in list (not in defaults section)

**Expected**: Custom OS created successfully  
**Actual**: _______________________________________________

### 4.3 Edit Operating System
- [ ] Click "Edit" on custom OS
- [ ] Change name to `Custom Linux 2.0`
- [ ] Click "Save"
- [ ] Verify changes reflected
- [ ] Assign this OS to a device
- [ ] Verify OS name appears correctly on device

**Expected**: OS updated successfully  
**Actual**: _______________________________________________

### 4.4 Delete Operating System
- [ ] Try to delete an OS with devices assigned
- [ ] Should show warning/error (safety check)
- [ ] Remove devices from this OS (reassign to another)
- [ ] Try deleting again
- [ ] Should succeed if no devices assigned
- [ ] Verify OS removed from list

**Expected**: Safety checks work, deletion succeeds when safe  
**Actual**: _______________________________________________

### 4.5 Default OS Protection
- [ ] Try to delete a default OS (e.g., "Ubuntu 22.04 LTS")
- [ ] Should be prevented or show warning
- [ ] Default OS options should not be deletable

**Expected**: Default OS options protected from deletion  
**Actual**: _______________________________________________

---

## 5. Bulk Operations

### 5.1 Bulk Delete
- [ ] Create 3-5 test devices
- [ ] Select multiple devices using checkboxes
- [ ] Click "Bulk Delete" or similar
- [ ] Confirm deletion
- [ ] Verify all selected devices deleted
- [ ] Check database: `SELECT COUNT(*) FROM device;`

**Expected**: All selected devices deleted  
**Actual**: _______________________________________________

### 5.2 Bulk Category Change
- [ ] Create 3-5 test devices in different categories
- [ ] Select multiple devices
- [ ] Choose "Change Category" action
- [ ] Select a new category
- [ ] Apply changes
- [ ] Verify all devices moved to new category

**Expected**: Category changed for all selected devices  
**Actual**: _______________________________________________

### 5.3 Bulk Status Change
- [ ] Select multiple devices
- [ ] Choose "Change Status" action
- [ ] Select a new status (e.g., "offline")
- [ ] Apply changes
- [ ] Verify all devices have new status

**Expected**: Status changed for all selected devices  
**Actual**: _______________________________________________

### 5.4 Bulk Export
- [ ] Select multiple devices (or select all)
- [ ] Click "Export" or "Export CSV"
- [ ] CSV file should download
- [ ] Open CSV and verify:
  - All selected devices included
  - All fields present
  - Proper CSV formatting

**Expected**: CSV export contains all selected devices  
**Actual**: _______________________________________________

---

## 6. CSV Import/Export

### 6.1 Export Devices to CSV
- [ ] Navigate to device list
- [ ] Click "Export to CSV" (or similar button)
- [ ] CSV file should download
- [ ] Open CSV file and verify:
  - All devices included
  - All columns present (hostname, IP, category, OS, etc.)
  - Data properly formatted

**Expected**: Complete device data exported to CSV  
**Actual**: _______________________________________________

### 6.2 Import Valid CSV
- [ ] Prepare a valid CSV file with 2-3 devices
- [ ] Navigate to import page (/devices/import)
- [ ] Upload CSV file
- [ ] Click "Import"
- [ ] Should show preview or success message
- [ ] Verify devices appear in device list
- [ ] Check device details match CSV data

**Expected**: Devices imported successfully  
**Actual**: _______________________________________________

### 6.3 Import Invalid CSV
- [ ] Prepare CSV with validation errors:
  - Invalid IP address
  - Missing required fields
  - Non-existent category
- [ ] Upload and attempt import
- [ ] Should show validation errors
- [ ] Errors should be specific and helpful
- [ ] Invalid devices should not be imported

**Expected**: Validation errors displayed, import blocked  
**Actual**: _______________________________________________

---

## 7. Monitoring Configuration

### 7.1 View Monitoring Config
- [ ] Navigate to /monitoring/config
- [ ] Should display current monitoring settings
- [ ] Verify default values if first access

**Expected**: Monitoring configuration page accessible  
**Actual**: _______________________________________________

### 7.2 Configure Monitoring Settings
- [ ] Enable monitoring (if disabled)
- [ ] Set ping interval: `60` seconds
- [ ] Set health check interval: `300` seconds
- [ ] Set offline threshold: `3` checks
- [ ] Enable alerts (checkbox)
- [ ] Click "Save"
- [ ] Should show success message
- [ ] Reload page to verify settings persisted

**Expected**: Monitoring settings saved successfully  
**Actual**: _______________________________________________

### 7.3 Disable Monitoring
- [ ] Uncheck "Enable Monitoring"
- [ ] Click "Save"
- [ ] Should show success message
- [ ] Verify monitoring service stops (check logs)

**Expected**: Monitoring disabled successfully  
**Actual**: _______________________________________________

---

## 8. Background Monitoring Service

### 8.1 Enable and Verify Service
- [ ] Enable monitoring in config
- [ ] Wait 2-3 minutes
- [ ] Check database for health checks:
  ```sql
  SELECT COUNT(*) FROM device_health_check;
  SELECT * FROM device_health_check ORDER BY checked_at DESC LIMIT 5;
  ```
- [ ] Should see health check records created
- [ ] Check device status updates

**Expected**: Health checks recorded automatically  
**Actual**: _______________________________________________

### 8.2 Status History Tracking
- [ ] Monitor a device that changes status
- [ ] Check status history:
  ```sql
  SELECT * FROM device_status_history ORDER BY changed_at DESC LIMIT 10;
  ```
- [ ] Verify status changes recorded
- [ ] Check old_status and new_status fields

**Expected**: Status changes tracked in history  
**Actual**: _______________________________________________

### 8.3 No Database Locking (PostgreSQL Benefit)
- [ ] Enable monitoring
- [ ] While monitoring is running, perform web operations:
  - Add device
  - Edit device
  - Delete device
  - Run bulk operations
- [ ] All operations should complete without "database locked" errors
- [ ] Check logs for any errors

**Expected**: No database locking errors with concurrent access  
**Actual**: _______________________________________________

### 8.4 Uptime Statistics
- [ ] Let monitoring run for 10-15 minutes
- [ ] Check uptime stats:
  ```sql
  SELECT * FROM device_uptime_stats;
  ```
- [ ] Verify uptime percentages calculated
- [ ] Check last_calculated timestamp

**Expected**: Uptime statistics generated  
**Actual**: _______________________________________________

---

## 9. API Endpoints

### 9.1 Test API Authentication
- [ ] Try accessing API without auth:
  ```bash
  curl http://localhost:5000/api/devices
  ```
- [ ] Should return 401 or redirect
- [ ] Try with authentication (if implemented)

**Expected**: API requires authentication  
**Actual**: _______________________________________________

### 9.2 GET Devices
- [ ] Access API documentation: /devices/api-docs (if exists)
- [ ] Test GET /api/devices endpoint
- [ ] Verify JSON response contains device list
- [ ] Check response structure

**Expected**: Devices returned as JSON  
**Actual**: _______________________________________________

### 9.3 POST/PUT/DELETE Operations
- [ ] Test creating device via API
- [ ] Test updating device via API
- [ ] Test deleting device via API
- [ ] Verify rate limiting works (if implemented)

**Expected**: API CRUD operations work correctly  
**Actual**: _______________________________________________

---

## 10. WebSocket Connections

### 10.1 Real-time Updates
- [ ] Open browser developer tools (F12)
- [ ] Check Console for WebSocket connection
- [ ] Navigate to dashboard
- [ ] Look for Socket.IO connection messages
- [ ] In another browser/tab, update a device status
- [ ] First browser should update without refresh

**Expected**: Real-time updates via WebSocket  
**Actual**: _______________________________________________

### 10.2 Connection Stability
- [ ] Let browser stay on dashboard for 5-10 minutes
- [ ] WebSocket should remain connected
- [ ] Check for reconnection if connection drops
- [ ] Verify updates still work after idle time

**Expected**: Stable WebSocket connection  
**Actual**: _______________________________________________

---

## 11. Admin Features (Admin User Only)

### 11.1 Access Admin Panel
- [ ] Navigate to /admin/users (or similar)
- [ ] Should display user management interface
- [ ] Verify only visible to admin users

**Expected**: Admin panel accessible to admin  
**Actual**: _______________________________________________

### 11.2 User Management
- [ ] View list of all users
- [ ] Create a test user (non-admin)
- [ ] Verify new user appears in list
- [ ] Try to modify user privileges
- [ ] Try to reset user password

**Expected**: User management functions work  
**Actual**: _______________________________________________

### 11.3 Admin Protection
- [ ] Try to remove admin privilege from yourself
- [ ] Should be prevented (cannot modify own account)
- [ ] Try to remove last admin
- [ ] Should be prevented (maintains at least one admin)

**Expected**: Admin safety restrictions work  
**Actual**: _______________________________________________

---

## 12. Performance & Stability

### 12.1 Response Times
- [ ] Note response times for common operations:
  - Dashboard load: _____ ms
  - Device list (50+ devices): _____ ms
  - Category page: _____ ms
  - Device create: _____ ms
  - Device update: _____ ms

**Expected**: Reasonable response times (< 500ms for most ops)  
**Actual**: _______________________________________________

### 12.2 Concurrent Users
- [ ] Open 2-3 browser windows/tabs
- [ ] Log in as different users (or same user)
- [ ] Perform operations simultaneously
- [ ] No errors or conflicts should occur

**Expected**: Handles concurrent access without errors  
**Actual**: _______________________________________________

### 12.3 Error Handling
- [ ] Try invalid inputs (SQL injection attempts, XSS)
- [ ] Try accessing non-existent resources
- [ ] Verify proper error messages (not stack traces)
- [ ] Check that errors are logged

**Expected**: Graceful error handling, no crashes  
**Actual**: _______________________________________________

---

## Summary

### Tests Passed: _____ / _____

### Critical Issues Found:
1. _______________________________________________
2. _______________________________________________
3. _______________________________________________

### Minor Issues Found:
1. _______________________________________________
2. _______________________________________________
3. _______________________________________________

### Notes:
_______________________________________________
_______________________________________________
_______________________________________________

### PostgreSQL-Specific Verification:
- [ ] No "database is locked" errors encountered
- [ ] Concurrent monitoring + web access works
- [ ] Performance acceptable with PostgreSQL
- [ ] All data persists correctly
- [ ] Foreign key constraints enforced

### Overall Assessment:
☐ Ready for Production  
☐ Needs Minor Fixes  
☐ Needs Major Fixes  

**Tester Signature**: _____________ **Date**: _____________

---

## Quick Database Queries for Testing

```bash
# Check users
docker-compose exec -T db psql -U homelab_user -d homelab_db -c "SELECT id, username, is_admin FROM \"user\";"

# Check devices
docker-compose exec -T db psql -U homelab_user -d homelab_db -c "SELECT COUNT(*), status FROM device GROUP BY status;"

# Check categories
docker-compose exec -T db psql -U homelab_user -d homelab_db -c "SELECT id, name, is_default FROM category;"

# Check operating systems
docker-compose exec -T db psql -U homelab_user -d homelab_db -c "SELECT COUNT(*), is_default FROM operating_system GROUP BY is_default;"

# Check monitoring activity
docker-compose exec -T db psql -U homelab_user -d homelab_db -c "SELECT COUNT(*) as health_checks FROM device_health_check;"
docker-compose exec -T db psql -U homelab_user -d homelab_db -c "SELECT COUNT(*) as status_changes FROM device_status_history;"

# Check application logs
docker-compose logs --tail=100 web
```
