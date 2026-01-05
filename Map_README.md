# Network Topology Visualization

**Version**: 1.0.0  
**Branch**: `feature/device-topology-visualization`  
**Created**: December 19, 2025

## Overview

The Network Topology Visualization feature provides an interactive, graphical representation of your homelab infrastructure, showing the relationships between devices based on:
- **Device Type**: Physical machines vs Virtual machines
- **Hypervisor Relationships**: Which VMs run on which hypervisors
- **Network Groupings**: How devices are organized across different networks

This feature helps you visualize and understand your infrastructure at a glance, making it easier to plan changes, troubleshoot issues, and document your setup.

## Features

### Interactive Graph Visualization
- **Vis.js Network**: Powered by the robust Vis.js library for smooth, interactive network graphs
- **Drag & Drop**: Click and drag nodes to customize your view
- **Zoom & Pan**: Navigate large topologies with ease
- **Physics Simulation**: Nodes automatically arrange themselves in an optimal layout
- **Export as Image**: Download topology as PNG for documentation and presentations ✅ NEW
- **Responsive Design**: Works on desktop and mobile devices

### Visual Relationships
1. **Hypervisor Connections** (solid red lines)
   - Shows which virtual machines run on which hypervisors
   - Arrow points from VM to the hypervisor host
   - Example: `mars.jessefamily.local` → `saturn.jessefamily.local`

2. **Network Membership** (dashed blue lines)
   - Groups devices by network/VLAN
   - All devices connect to their respective network node
   - Helps visualize network segmentation

3. **Network-to-Network Connections** (solid green arrows) ✅ NEW
   - Shows how different networks interconnect
   - Directional arrows indicate routing/gateway relationships
   - Example: `Server Network` → `Internet Network`
   - Managed through dedicated Network Connections interface

### Smart Filtering
- **Show/Hide Physical Devices**: Toggle physical machines on/off
- **Show/Hide Virtual Machines**: Filter VMs independently
- **Show/Hide Networks**: Simplify view by hiding network groupings
- **Real-time Updates**: Filters apply instantly without page reload

### Device Status Indicators
- **Green Border**: Device is online and responding
- **Red Border**: Device is offline
- **Yellow Border**: Status unknown
- **Color Coding**: Node background reflects device category

### Statistics Dashboard
Real-time counters showing:
- Total devices in your homelab
- Physical vs Virtual machine breakdown
- Number of networks
- Number of network connections ✅ NEW
- Number of hypervisors ✅ NEW
- Online/Offline/Unknown status counts

## Architecture

### Data Flow

```
User Browser
    ↓
[GET /devices/topology]
    ↓
Flask Route: device_bp.topology()
    ↓
Render topology.html
    ↓
JavaScript: loadTopology()
    ↓
[AJAX GET /api/topology]
    ↓
Flask API: api_bp.api_topology()
    ↓
Query Database (SQLAlchemy)
    ↓
Build Nodes & Edges JSON
    ↓
Return JSON Response
    ↓
JavaScript: renderTopology()
    ↓
Vis.js Network Rendering
```

### Database Schema

#### Device Model Changes
New field added to the `Device` model:

```python
device_type = db.Column(db.String(20), default='physical')
```

**Allowed Values**:
- `'physical'`: Physical hardware (servers, network equipment, etc.)
- `'virtual'`: Virtual machines running on a hypervisor

**Existing Fields Used**:
- `hypervisor`: Hostname of the hypervisor (populated for VMs)
- `network_name`: Name of the network/VLAN the device belongs to

#### NetworkConnection Model ✅ NEW
New model for network-to-network relationships:

```python
class NetworkConnection(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    source_network = db.Column(db.String(100), nullable=False)
    target_network = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
```

**Purpose**: Define directional connections between networks (e.g., routing paths, gateway relationships)
- `status`: Current device status (online/offline/unknown)
- `category`: Device category (for color coding)

### API Endpoint

**Endpoint**: `GET /api/topology`  
**Authentication**: Required (Flask-Login)  
**Rate Limit**: 60 requests per minute

**Response Format**:
```json
{
  "nodes": [
    {
      "id": "device-1",
      "label": "mars",
      "title": "mars.jessefamily.local\n192.168.1.10\nStatus: online",
      "type": "virtual",
      "network": "Client Network",
      "status": "online",
      "category": "Server",
      "color": "#007bff",
      "hypervisor": "saturn.jessefamily.local"
    },
    {
      "id": "network-0",
      "label": "Client Network",
      "title": "Network: Client Network",
      "type": "network",
      "shape": "box"
    }
  ],
  "edges": [
    {
      "from": "device-1",
      "to": "device-2",
      "label": "runs on",
      "type": "hypervisor",
      "arrows": "to",
      "dashes": false,
      "color": {"color": "#ff6b6b"}
    },
    {
      "from": "device-1",
      "to": "network-0",
      "label": "member",
      "type": "network",
      "arrows": "to",
      "dashes": true,
      "color": {"color": "#4dabf7"}
    }
  ],
  "stats": {
    "total_devices": 15,
    "physical_devices": 5,
    "virtual_devices": 10,
    "networks": 3,
    "online": 12,
    "offline": 2,
    "unknown": 1
  }
}
```

### Frontend Components

#### HTML Template
**File**: `app/templates/devices/topology.html`

Key sections:
1. **Stats Cards**: Display aggregate statistics
2. **Filter Controls**: Checkboxes to show/hide node types
3. **Visualization Container**: `<div id="topology-network">` where graph renders
4. **Legend**: Explains node shapes, colors, and edge types
5. **Device Info Panel**: Popup showing details when clicking a node

#### JavaScript Logic
**Libraries Used**:
- **Vis.js Network**: `https://unpkg.com/vis-network/standalone/umd/vis-network.min.js`
- **jQuery**: Already included in base template
- **Bootstrap 5**: For UI components

**Key Functions**:
- `loadTopology()`: Fetches data from API and triggers render
- `renderTopology(nodes, edges)`: Initializes Vis.js network with data
- `applyFilters()`: Updates displayed nodes based on filter checkboxes
- `showDeviceInfo(node)`: Displays device details panel
- `resetView()`: Resets zoom and centers graph
- `togglePhysics()`: Enables/disables physics simulation

#### Vis.js Configuration
```javascript
const options = {
    nodes: {
        font: { size: 14 }
    },
    edges: {
        arrows: { to: { enabled: true, scaleFactor: 0.5 } },
        smooth: { type: 'continuous' }
    },
    physics: {
        enabled: true,
        stabilization: { iterations: 200 },
        barnesHut: {
            gravitationalConstant: -8000,
            centralGravity: 0.3,
            springLength: 150,
            springConstant: 0.04
        }
    },
    interaction: {
        hover: true,
        tooltipDelay: 100,
        navigationButtons: true,
        keyboard: true
    }
};
```

## Usage Guide

### For End Users

#### Viewing the Topology
1. Navigate to **Topology** from the main navigation menu
2. The graph will load automatically showing all your devices
3. Wait for the physics simulation to stabilize (nodes will stop moving)

#### Interacting with the Graph
- **Pan**: Click and drag the background
- **Zoom**: Use mouse wheel or pinch gesture (mobile)
- **Move Nodes**: Click and drag individual nodes
- **Select Device**: Click a node to see device details
- **Reset View**: Click "Reset View" button to fit all nodes on screen

#### Using Filters
- Toggle **Physical** to show/hide physical machines
- Toggle **Virtual** to show/hide VMs
- Toggle **Networks** to show/hide network grouping nodes
- All three can be combined for custom views

#### Understanding the Visualization
- **Circle Nodes**: Individual devices (physical or virtual)
- **Box Nodes**: Network groups
- **Solid Red Lines**: "Runs on" relationship (VM to hypervisor)
- **Dashed Blue Lines**: Network membership
- **Border Colors**:
  - Green = Online
  - Red = Offline
  - Yellow = Unknown status

### For Administrators

#### Setting Up Devices for Topology
1. When adding/editing a device, set these fields:
   - **Device Type**: Choose "Physical" or "Virtual"
   - **Hypervisor**: For VMs, enter the hostname of the hypervisor
   - **Network Name**: Enter the network/VLAN name

2. **Important**: For hypervisor relationships to work:
   - The hypervisor must exist as a device in the database
   - Use the exact hostname (case-sensitive matching)
   - Example: If VM field says "saturn.jessefamily.local", that hostname must exist

#### Best Practices
1. **Consistent Naming**:
   - Use consistent network names across devices
   - Use FQDN or short names consistently for hypervisors

2. **Device Types**:
   - Mark all physical hosts as "Physical"
   - Mark all VMs/containers as "Virtual"
   - Set hypervisor field only for virtual machines

3. **Network Organization**:
   - Group devices by function using networks
   - Examples: "Server Network", "Client Network", "DMZ", "Azure", "AWS"

## Database Migration

### Migration File
**Location**: `migrations/versions/add_device_type_field.py`  
**Revision ID**: `add_device_type_001`

### Applying the Migration
```bash
# Development (SQLite)
export DATABASE_URL="sqlite:///data/homelab.db"
flask db upgrade

# Production (PostgreSQL via Docker)
docker-compose exec web flask db upgrade
```

### Migration Logic
1. Adds `device_type` column to `device` table
2. Sets default value to `'physical'` for all existing devices
3. Auto-detects VMs: If `hypervisor` field is set, changes type to `'virtual'`
4. Makes column non-nullable with default value

### Rollback
```bash
flask db downgrade -1
```

This removes the `device_type` column completely.

## Troubleshooting

### Graph Not Loading
**Symptom**: Blank graph area or "Failed to load topology data" error

**Solutions**:
1. Check browser console for JavaScript errors
2. Verify API endpoint is accessible: Navigate to `/api/topology`
3. Ensure you're logged in
4. Check database migration was applied: `flask db current`

### Nodes Not Connecting
**Symptom**: Devices shown but no relationship lines

**Possible Causes**:
1. **Hypervisor not found**: VM's hypervisor field doesn't match any device hostname
2. **Network name mismatch**: Devices have different network names (case-sensitive)
3. **Device type not set**: Ensure VMs have `device_type='virtual'`

**Fix**:
- Edit devices to ensure exact hostname matches
- Verify network names are identical
- Check device type is set correctly

### Performance Issues
**Symptom**: Slow rendering with many devices

**Solutions**:
1. Click "Disable Physics" button to stop simulation
2. Use filters to reduce visible nodes
3. Consider grouping similar devices

### Styling Issues
**Symptom**: Colors not showing correctly

**Solutions**:
1. Clear browser cache
2. Check category has a valid hex color code
3. Verify Bootstrap CSS is loading

## Development

### Local Testing

1. **Start Development Server**:
   ```bash
   ./run-dev.sh
   ```

2. **Add Test Devices**:
   ```bash
   # Create some test devices with relationships
   flask shell
   >>> from app.models import Device, db
   >>> # Add your test data
   ```

3. **Access Topology**:
   Navigate to `http://localhost:5001/devices/topology`

### Code Locations

| Component | File Path |
|-----------|-----------|
| Database Model | `app/models.py` (Device class) |
| Form Definition | `app/forms.py` (DeviceForm) |
| API Endpoint | `app/api.py` (api_topology function) |
| Route Handler | `app/routes_legacy.py` (topology function) |
| Template | `app/templates/devices/topology.html` |
| Add/Edit Form | `app/templates/devices/add_edit.html` |
| Navigation Menu | `app/templates/base.html` |
| Migration | `migrations/versions/add_device_type_field.py` |

### Extending the Feature

#### Adding New Relationship Types
1. Modify `app/api.py` to detect new relationships
2. Add new edge type with distinct color
3. Update legend in `topology.html`

#### Custom Node Shapes
Edit `renderTopology()` function in `topology.html`:
```javascript
nodeConfig.shape = 'diamond'; // triangle, square, star, etc.
```

#### Additional Filters
1. Add checkbox to filter controls section
2. Add event listener in JavaScript
3. Modify `applyFilters()` function

## Security Considerations

- **Authentication Required**: All routes and API endpoints require login
- **User Isolation**: Users only see their own devices
- **Rate Limiting**: API endpoint limited to 60 requests/minute
- **Input Validation**: All form inputs sanitized (existing security.py validators)
- **XSS Protection**: Vis.js handles HTML escaping in tooltips

## Future Enhancements

### Planned Features
- [ ] Export topology as PNG/SVG image
- [ ] Save custom layouts
- [ ] Cluster/Group nodes by category or network
- [ ] Show real-time status updates via WebSocket
- [ ] Path highlighting (show route between two devices)
- [ ] Mini-map for large topologies
- [ ] Historical topology snapshots
- [ ] Automated layout algorithms (hierarchical, circular, etc.)

### Community Requests
- Physical location/rack mapping
- Cable/connection labeling
- Performance metrics on edges (bandwidth, latency)
- Integration with monitoring system for live updates

## References

### External Documentation
- [Vis.js Network Documentation](https://visjs.github.io/vis-network/docs/network/)
- [Flask-SQLAlchemy](https://flask-sqlalchemy.palletsprojects.com/)
- [Bootstrap 5](https://getbootstrap.com/docs/5.1/)

### Related Files
- [Map_TODO.md](Map_TODO.md) - Implementation checklist
- [CHANGELOG.md](CHANGELOG.md) - Version history
- [README.md](README.md) - Main project documentation

## Support

For issues or questions:
1. Check this documentation first
2. Review [Map_TODO.md](Map_TODO.md) for known limitations
3. Check GitLab Issues for similar problems
4. Create a new GitLab Issue with:
   - Browser and version
   - Number of devices in your homelab
   - Screenshot of the issue
   - Browser console errors (F12 → Console)

## License

This feature is part of the Homelab Device Tracker project and follows the same license terms as the main application.
