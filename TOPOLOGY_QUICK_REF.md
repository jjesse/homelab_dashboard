# Network Topology Quick Reference Card

## 🚀 Quick Start (5 Minutes)

### 1. Switch to Feature Branch
```bash
git checkout feature/device-topology-visualization
```

### 2. Apply Database Migration
```bash
export DATABASE_URL="sqlite:///data/homelab.db"
source venv/bin/activate
flask db upgrade
```

### 3. Start Application
```bash
./run-dev.sh
```

### 4. Access Topology
Navigate to: **Topology** in the main menu or `http://localhost:5001/devices/topology`

---

## 📊 What You'll See

### Stats Bar (Top)
- Total Devices | Physical/Virtual Split | Networks | Online/Offline

### Main Graph Area
- **Circles** = Devices (physical or virtual)
- **Boxes** = Networks
- **Red solid lines** = VM runs on hypervisor
- **Blue dashed lines** = Device in network

### Filters
- Toggle: Physical | Virtual | Networks

---

## 🎯 Key Features

| Feature | Action |
|---------|--------|
| **Pan** | Click + drag background |
| **Zoom** | Mouse wheel or pinch |
| **Move node** | Click + drag node |
| **View details** | Click any device node |
| **Reset view** | Click "Reset View" button |
| **Stop movement** | Click "Toggle Physics" |
| **Refresh data** | Click "Refresh" button |

---

## ⚙️ Setting Up Devices

### Physical Machine Example
```
Hostname: saturn.jessefamily.local
Device Type: Physical ← NEW FIELD
Hypervisor: (leave blank)
Network: Server Network
```

### Virtual Machine Example
```
Hostname: mars.jessefamily.local
Device Type: Virtual ← NEW FIELD
Hypervisor: saturn.jessefamily.local
Network: Client Network
```

**Result**: Red line from mars → saturn, both connected to their networks

---

## 🔍 Color Guide

### Node Border Colors
- 🟢 **Green** = Online
- 🔴 **Red** = Offline  
- 🟡 **Yellow** = Unknown

### Node Types
- **Gray/Category Color** = Physical device
- **Cyan** = Virtual machine
- **Light Gray Box** = Network

### Connection Lines
- **Red Solid** = "runs on" (hypervisor)
- **Blue Dashed** = "member of" (network)

---

## 📁 Documentation Files

| File | Purpose |
|------|---------|
| [Map_README.md](Map_README.md) | Full documentation (500+ lines) |
| [Map_TODO.md](Map_TODO.md) | Implementation checklist |
| [TOPOLOGY_IMPLEMENTATION_SUMMARY.md](TOPOLOGY_IMPLEMENTATION_SUMMARY.md) | Testing guide |
| [TOPOLOGY_VISUAL_GUIDE.md](TOPOLOGY_VISUAL_GUIDE.md) | Visual examples |

---

## 🐛 Troubleshooting

### Graph not loading?
1. Check browser console (F12)
2. Visit `/api/topology` directly
3. Verify migration applied: `flask db current`

### No relationship lines?
- Hypervisor hostname must **exactly match** a device's hostname
- Check device_type is set to 'virtual' for VMs

### Performance slow?
- Click "Toggle Physics" to disable movement
- Use filters to show fewer nodes

---

## 🔧 Technical Details

### New Files
- `app/templates/devices/topology.html` - Visualization UI
- `migrations/versions/add_device_type_field.py` - DB migration
- `app/api.py` - Added `/api/topology` endpoint

### Modified Files
- `app/models.py` - Added `device_type` field
- `app/forms.py` - Added device_type to form
- `app/routes_legacy.py` - Added topology route
- `app/templates/base.html` - Added nav menu item
- `app/templates/devices/add_edit.html` - Added device_type field

### API Response Structure
```json
{
  "nodes": [...],    // Device and network nodes
  "edges": [...],    // Relationships
  "stats": {...}     // Aggregate statistics
}
```

---

## ✅ Testing Checklist

- [ ] Migration applied successfully
- [ ] Can add new device with device_type
- [ ] Can edit device to set hypervisor
- [ ] Topology page loads without errors
- [ ] See devices as nodes
- [ ] See hypervisor connections (red lines)
- [ ] See network groupings (boxes)
- [ ] Filters work correctly
- [ ] Click node shows device info
- [ ] Zoom/pan works smoothly

---

## 🎨 Example Topology Layout

```
     Server Network
     ┌─────────────┐
     │             │
   ┌─┴──┐      ┌──┴─┐
   │saturn│    │jupiter│
   │(phys)│    │(phys) │
   └──┬──┘    └──┬───┘
      │          │
   ┌──┴─┬──┐  ┌─┴──┐
   │mars│venus││uranus│
   │(vm)│(vm) ││(vm) │
   └────┴─────┘└────┘
```

---

## 🚢 Ready to Ship?

### Merge to Main
```bash
git checkout main
git merge feature/device-topology-visualization
git push origin main
```

### Or Create Pull Request
```bash
git push origin feature/device-topology-visualization
# Then create PR on GitLab
```

---

**Questions? See [Map_README.md](Map_README.md) for comprehensive documentation!**
