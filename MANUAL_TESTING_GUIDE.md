# Manual Testing Guide - Homelab Device Tracker v3.0.0

## Current State

- **Application**: http://localhost:5000
- **Admin User**: `kate` (already exists)
- **Current Devices**: 1
- **Database**: PostgreSQL (fresh migration)

---

## Test 1: User Authentication ✅

**Goal**: Verify login, logout, and session management

### Steps

1. Open browser: http://localhost:5000
2. You should be redirected to login page
3. Login with username: `kate` (use your password)
4. Verify you land on dashboard
5. Check that "Admin" menu appears in navigation (you're an admin)
6. Click "Logout" 
7. Verify redirect back to login page
8. Try logging in with wrong password → should see error message
9. Log back in successfully

### Expected Results

- ✅ Login works with correct credentials
- ✅ Wrong credentials show error
- ✅ Session persists across page navigation
- ✅ Logout clears session
- ✅ Admin menu visible only for admin users

---

## Test 2: Device CRUD Operations 📱

**Goal**: Create, read, update, delete devices with PostgreSQL

### Steps

#### CREATE

1. Click "Devices" → "Add Device"
2. Fill in form:
   - Hostname: `test-postgres-server-001`
   - Short Name: `pg-test-01`
   - IP Address: `192.168.1.100`
   - Network: `prod-network`
   - Category: Select "Server"
   - Operating System: Select "Ubuntu 22.04 LTS"
   - Hypervisor: `VMware`
   - Status: `online`
   - Notes: `Testing PostgreSQL migration`
3. Click "Save"
4. Verify device appears in device list

#### READ

5. Go to dashboard
6. Verify new device shows up
7. Click device name to view details
8. Verify all fields display correctly

#### UPDATE

9. Click "Edit" on the device
10. Change IP to `192.168.1.101`
11. Change Status to `offline`
12. Add more notes
13. Click "Save"
14. Verify changes persist

#### DELETE

15. Click "Delete" on the device
16. Confirm deletion
17. Verify device removed from list

### Expected Results

- ✅ Device creation works without database errors
- ✅ All fields save correctly
- ✅ Device displays in dashboard
- ✅ Updates persist to PostgreSQL
- ✅ Deletion removes device permanently
- ✅ No "database is locked" errors (PostgreSQL advantage!)

---

## Test 3: Category Management 🏷️

**Goal**: Add custom category, edit colors, delete safely

### Steps

#### CREATE CUSTOM CATEGORY

1. Click "Devices" → "Categories"
2. You should see 7 default categories
3. Click "Add Category"
4. Fill in:
   - Name: `Test Equipment`
   - Color: Pick a unique color (e.g., purple)
5. Click "Save"
6. Verify new category appears

#### EDIT CATEGORY

7. Click "Edit" button (pencil icon) on your new category
8. Change color to a different shade
9. Update name to `Lab Equipment`
10. Click "Save"
11. Verify changes appear

#### DELETE WITH SAFETY

12. Try to delete "Server" category (has devices) → should show warning/prevent deletion
13. Delete your "Lab Equipment" category (no devices) by clicking trash icon → should succeed

### Expected Results

- ✅ Custom category creation works
- ✅ Color picker saves correctly
- ✅ Cannot delete categories with devices (safety check)
- ✅ Can delete empty categories
- ✅ Default categories remain protected

---

## Test 4: Operating System Management 💿

**Goal**: Verify 32 default OS options, add custom OS

### Steps

#### VIEW DEFAULTS

1. Click "Devices" → "Operating Systems"
2. Verify you see 32 default operating systems:
   - Windows (Server 2022, 2019, 2016, 11, 10)
   - Ubuntu (24.04, 22.04, 20.04, 18.04 LTS)
   - RHEL, CentOS, Rocky Linux, AlmaLinux
   - Debian, FreeBSD, macOS, VMware ESXi, Proxmox
   - "Other"

#### ADD CUSTOM OS

3. Click "Add Operating System"
4. Enter name: `Custom Linux Distro`
5. Click "Save"
6. Verify it appears in the list (not marked as default)

#### EDIT CUSTOM OS

7. Edit your custom OS
8. Change name to `Arch Linux`
9. Save and verify

#### DELETE

10. Delete your custom OS
11. Verify you cannot delete default OS options (safety check)

### Expected Results

- ✅ All 32 default OS options visible
- ✅ Can create custom OS entries
- ✅ Default OS protected from deletion
- ✅ Custom OS can be deleted

---

## Test 5: Bulk Operations 🔄

**Goal**: Test bulk actions on multiple devices

### Steps

#### SETUP: Create 5 test devices

1. Create devices named: `bulk-test-01` through `bulk-test-05`
2. Assign different categories
3. Set different statuses (online, offline, unknown)

#### BULK DELETE

4. Select 2 devices using checkboxes
5. Click "Bulk Delete"
6. Confirm deletion
7. Verify only selected devices deleted

#### BULK CATEGORY CHANGE

8. Select remaining devices
9. Click "Change Category"
10. Select "Network"
11. Apply changes
12. Verify all selected devices now in "Network" category

#### BULK STATUS CHANGE

13. Select all test devices
14. Change status to "online"
15. Verify all updated

### Expected Results

- ✅ Can select multiple devices
- ✅ Bulk delete works without errors
- ✅ Bulk category change applies to all selected
- ✅ Bulk status change works
- ✅ No database locking issues with PostgreSQL

---

## Test 6: CSV Import/Export 📊

**Goal**: Export data, import new devices

### Steps

#### EXPORT

1. Go to "Devices" → "Export CSV"
2. Download CSV file
3. Open in text editor/Excel
4. Verify all device fields present
5. Verify CSV format is valid

#### IMPORT

6. Create a test CSV file with 3 new devices:

```csv
hostname,ip_address,short_name,network_name,category,operating_system,hypervisor,status,notes
csv-import-test-01,192.168.1.200,csv01,test-net,Server,Ubuntu 22.04 LTS,VMware,online,Imported from CSV
csv-import-test-02,192.168.1.201,csv02,test-net,Network,Debian 12,KVM,online,Imported from CSV
csv-import-test-03,192.168.1.202,csv03,test-net,Storage,FreeBSD 14,Proxmox,offline,Imported from CSV
```

7. Go to "Devices" → "Import CSV"
8. Upload your CSV file
9. Review preview
10. Click "Import"
11. Verify 3 new devices appear in device list

### Expected Results

- ✅ Export creates valid CSV with all fields
- ✅ Import validates CSV format
- ✅ Import preview shows correct data
- ✅ All devices import successfully
- ✅ Foreign keys resolve correctly (categories, OS)

---

## Test 7: Monitoring Configuration 📡

**Goal**: Configure monitoring settings per user

### Steps

1. Click "Monitoring" → "Configuration"
2. Enable monitoring
3. Configure settings:
   - Ping interval: 60 seconds
   - Health check interval: 300 seconds
   - Offline threshold: 3 failed checks
   - Enable alerts: Yes
   - Ping timeout: 5 seconds
4. Click "Save"
5. Verify settings persist after page reload
6. Try changing settings again
7. Verify updates work

### Expected Results

- ✅ Monitoring configuration saves to PostgreSQL
- ✅ Settings persist across sessions
- ✅ User-specific configurations work
- ✅ Form validation works

---

## Test 8: Background Monitoring Service 🔍

**Goal**: Verify monitoring creates health checks without database locking

### Steps

1. Create 2-3 test devices with real/pingable IP addresses
2. Enable monitoring (from Test 7)
3. Wait 2-3 minutes
4. Check database for health check entries:

```bash
docker-compose exec -T db psql -U homelab_user -d homelab_db -c "SELECT COUNT(*) FROM device_health_check;"
docker-compose exec -T db psql -U homelab_user -d homelab_db -c "SELECT COUNT(*) FROM device_status_history;"
```

5. Go to "Monitoring" → "Status"
6. Verify health check results display
7. Try creating/editing devices while monitoring is running
8. Verify **NO "database is locked" errors** (this was the SQLite problem!)

### Expected Results

- ✅ Monitoring service runs in background
- ✅ Health checks recorded in database
- ✅ Status history tracked
- ✅ **No database locking with PostgreSQL**
- ✅ Can perform CRUD operations during monitoring
- ✅ Monitoring dashboard shows results

---

## Test 9: API Endpoints 🔌

**Goal**: Verify REST API works with authentication

### Steps

1. Open browser developer tools (F12) → Console
2. Try API calls:

```javascript
// Get all devices (should require authentication)
fetch('/api/devices')
  .then(r => r.json())
  .then(d => console.log(d));

// Get categories
fetch('/api/categories')
  .then(r => r.json())
  .then(d => console.log(d));

// Get operating systems
fetch('/api/operating-systems')
  .then(r => r.json())
  .then(d => console.log(d));
```

3. Verify responses are valid JSON
4. Try creating a device via API (POST)
5. Verify rate limiting works (make 100 rapid requests)

### Expected Results

- ✅ API requires authentication
- ✅ Returns valid JSON
- ✅ Rate limiting prevents abuse
- ✅ PostgreSQL handles concurrent API requests

---

## Test 10: Statistics & Dashboard 📈

**Goal**: Verify statistics calculate correctly

### Steps

1. Go to "Devices" → "Statistics"
2. Verify:
   - Total device count matches
   - Devices by category shows correct counts
   - Devices by status accurate
   - Devices by OS displays correctly
3. Check dashboard widgets:
   - Device count cards
   - Recent devices list
   - Quick stats
4. Verify all numbers match database

### Expected Results

- ✅ Statistics calculate correctly
- ✅ Charts/graphs display
- ✅ Dashboard loads quickly
- ✅ No calculation errors

---

## Quick Test Checklist 🎯

Use this for fast verification:

```
[ ] Login works
[ ] Dashboard loads
[ ] Create device
[ ] Edit device  
[ ] Delete device
[ ] Add category
[ ] Add operating system
[ ] Bulk delete (3+ devices)
[ ] CSV export
[ ] CSV import
[ ] Configure monitoring
[ ] Check monitoring status
[ ] Test API endpoint
[ ] View statistics
[ ] Logout
[ ] No database errors in logs
```

---

## What to Watch For 🐛

### PostgreSQL-Specific Issues

- Connection errors
- Password authentication failures
- Slow queries (should be fast with proper indexes)
- Foreign key constraint violations

### Migration Issues

- Missing data
- Incorrect data types
- Default values not applied
- Relationships broken

### Performance

- Page load times (should be < 1 second)
- Query response times
- No "database is locked" errors
- Smooth concurrent access

---

## Testing Report Template 📝

After testing, note:

```
✅ PASSED:
- [List successful tests]

⚠️ ISSUES FOUND:
- [List any bugs or problems]

📊 PERFORMANCE:
- Average page load: X seconds
- Concurrent operations: Success/Fail
- Database errors: None/List

🎯 OVERALL: Ready for Production / Needs Work
```

---

## Getting Started

1. Open http://localhost:5000 in your browser
2. Login as `kate` with your password
3. Work through Tests 1-10 systematically
4. Check off items in the Quick Test Checklist
5. Note any issues in the Testing Report Template
6. Report results for review

**Good luck with testing! 🚀**
