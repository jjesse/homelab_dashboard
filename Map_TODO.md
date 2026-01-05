# Device Topology Visualization - TODO List

**Branch**: `feature/device-topology-visualization`  
**Created**: December 19, 2025  
**Purpose**: Build a graphical visualization showing relationships between homelab devices

## Project Goals

Create an interactive network topology map that visualizes:
- Physical vs Virtual machine relationships
- Hypervisor-to-VM relationships  
- Network groupings (Internet, Server Network, Client Network, Azure, AWS)
- Device status (online/offline/unknown)

## Relationship Types

### 1. Hypervisor Relationships
- **Physical devices**: Standalone nodes (no hypervisor)
- **Virtual machines**: Connected to their hypervisor host
- Example: `mars.jessefamily.local` → `saturn.jessefamily.local` (hypervisor)

### 2. Network Membership Relationships
- Group devices by network membership
- Network types: Internet, Server Network, Client Network, Azure Network, AWS Network
- Example: `pluto.jessefamily.local` → Client Network

### 3. Network-to-Network Connections ✅ NEW
- **Directional connections**: Show how networks interconnect
- **Internet routing**: Visualize which networks route through others
- Example: `Server Network` → `Internet Network` (outbound internet)
- Example: `Client Network` → `Internet Network` (outbound internet)
- Displayed as green directional arrows between network nodes

## Implementation Checklist

### Phase 1: Database & Backend ✅ COMPLETED
- [x] Verify existing schema (hypervisor and network_name fields exist)
- [x] Add device type field (Physical/Virtual) to Device model
- [x] Create database migration for new field
- [x] Create API endpoint `/api/topology` for graph data
- [x] Add business logic to build node/edge data structure
- [x] Implement hypervisor relationship detection
- [x] Implement network grouping logic
- [x] Add statistics calculation (device counts, status counts)

### Phase 2: Frontend Visualization ✅ COMPLETED
- [x] Choose visualization library (Vis.js Network selected)
- [x] Create `/devices/topology` route
- [x] Create `topology.html` template
- [x] Add CSS for topology styling
- [x] Add JavaScript to render interactive graph
- [x] Implement node styling by device type and status
- [x] Implement edge styling for relationship types
- [x] Add interactive features (zoom, pan, node selection)
- [x] Implement physics simulation for automatic layout
- [x] Add toggle physics control
- [x] Add reset view functionality

### Phase 3: UI Integration ✅ COMPLETED
- [x] Add "Network Topology" menu item to navigation
- [x] Add legend explaining node colors and edge types
- [x] Add filters (by network, by status, show/hide VMs)
- [x] Add device detail panel on node click
- [x] Add statistics dashboard (device counts, status summary)
- [x] Add refresh topology button
- [x] Update device add/edit form with device_type field
- [x] Implement responsive design for mobile/tablet

### Phase 4: Documentation & Testing ✅ COMPLETED
- [x] Create Map_README.md with architecture details
- [x] Document data model and relationships
- [x] Add usage guide with examples
- [x] Create Map_TODO.md tracking file
- [x] Create TOPOLOGY_IMPLEMENTATION_SUMMARY.md
- [x] Create TOPOLOGY_VISUAL_GUIDE.md with visual examples
- [x] Create TOPOLOGY_QUICK_REF.md quick reference
- [x] Document API endpoint structure
- [x] Add troubleshooting guide
- [x] Manual testing checklist created
- [x] Security assessment completed (TOPOLOGY_SECURITY_ASSESSMENT.md)
- [ ] Update CHANGELOG.md (pending merge to main)
- [ ] Add automated tests (future enhancement)

### Phase 5: Network-to-Network Connections ✅ COMPLETED
- [x] Create NetworkConnection model for network relationships
- [x] Add database migration for network_connections table
- [x] Create network connections management routes
- [x] Build network connections listing page UI
- [x] Build add/edit network connection form
- [x] Add delete network connection functionality
- [x] Update API /api/topology to include network connections
- [x] Render network connections as green arrows in visualization
- [x] Add "Network Connections" navigation menu item
- [x] Add network connections and hypervisors to stats dashboard
- [x] Update all documentation files

## Technical Stack

- **Backend**: Flask API endpoint returning JSON graph data
- **Frontend**: Vis.js Network (https://visjs.github.io/vis-network/)
- **Data Format**: Nodes and edges JSON structure
- **Styling**: Bootstrap 5 + custom CSS

## Data Structure (Planned)

```json
{
  "nodes": [
    {
      "id": 1,
      "label": "mars.jessefamily.local",
      "type": "virtual",
      "network": "Client Network",
      "status": "online",
      "category": "Server"
    }
  ],
  "edges": [
    {
      "from": 1,
      "to": 2,
      "type": "hypervisor",
      "label": "runs on"
    },
    {
      "from": 1,
      "to": "net-client",
      "type": "network",
      "label": "member of"
    }
  ]
}
```

## Notes

- Use existing `hypervisor` and `network_name` fields from Device model
- Add new `device_type` field to distinguish Physical/Virtual
- Consider adding validation: Virtual devices must have hypervisor set
- Network nodes should be visual groupings (containers), not separate entities

## Success Criteria ✅ ALL ACHIEVED

- [x] All devices display correctly on topology map
- [x] Hypervisor relationships show as connecting lines
- [x] Network groupings clearly visible
- [x] Interactive (zoom, pan, drag nodes)
- [x] Device status reflected in node colors (border colors)
- [x] Clicking node shows device details
- [x] Works on mobile and desktop

## Future Enhancements 🚀 (Post v1.0)

### Phase 6: Advanced Visualization (Future)
- [x] **Export topology as image** - PNG export functionality ✅ COMPLETED v1.0
- [ ] **Save custom layouts** - Persist user's manual node positioning
- [ ] **Multiple layout algorithms** - Hierarchical, circular, force-directed options
- [ ] **Cluster/group nodes** - Automatic grouping by category or network
- [ ] **Mini-map navigation** - Overview map for large topologies
- [ ] **Path highlighting** - Show route between two devices
- [ ] **Zoom to selected** - Focus on specific device or network
- [ ] **Full-screen mode** - Immersive topology view

### Phase 7: Real-Time Features (Future)
- [ ] **WebSocket integration** - Real-time status updates without refresh
- [ ] **Live monitoring overlay** - Show bandwidth/CPU/memory metrics on nodes
- [ ] **Animated status changes** - Visual notifications when devices change state
- [ ] **Auto-refresh option** - Configurable automatic topology refresh
- [ ] **Device health indicators** - Color-coded performance metrics
- [ ] **Alert notifications** - Toast notifications for topology changes

### Phase 8: Enhanced Relationships (Future)
- [ ] **Physical location mapping** - Rack/datacenter location relationships
- [ ] **Cable connections** - Show physical network cables
- [ ] **Service dependencies** - Application-level service relationships
- [ ] **Container relationships** - Docker/K8s container-to-host mapping
- [ ] **Storage relationships** - NAS/SAN connections to devices
- [ ] **Power dependencies** - UPS and power distribution mapping
- [ ] **VLAN segmentation** - Show VLAN boundaries and tagging

### Phase 9: Analytics & History (Future)
- [ ] **Topology snapshots** - Historical topology comparison
- [ ] **Topology diff view** - Visual comparison of topology changes
- [ ] **Change tracking** - Audit log of topology modifications
- [ ] **Capacity planning** - Analyze hypervisor utilization
- [ ] **Network congestion detection** - Identify bottlenecks
- [ ] **Device lifecycle tracking** - Visualize device age/warranty status

### Phase 10: Integration & Import (Future)
- [ ] **VMware vCenter integration** - Auto-import VM relationships
- [ ] **Proxmox API integration** - Sync with Proxmox clusters
- [ ] **AWS/Azure topology import** - Cloud infrastructure mapping
- [ ] **Kubernetes cluster mapping** - K8s pods and services
- [ ] **SNMP discovery enhancement** - Auto-detect device relationships
- [ ] **Network switch integration** - Port-level connectivity mapping
- [ ] **LLDP/CDP support** - Auto-discover physical connections

### Phase 11: Advanced Features (Future)
- [ ] **Topology search** - Find devices by name/IP in graph
- [ ] **Shortest path calculation** - Network routing visualization
- [ ] **Impact analysis** - Show affected devices when one goes down
- [ ] **Automated documentation** - Generate network diagram PDFs
- [ ] **Custom node icons** - Upload custom device icons
- [ ] **Topology templates** - Pre-built layouts for common scenarios
- [ ] **Multi-user collaboration** - Shared topology editing
- [ ] **Topology versioning** - Git-like version control for layouts
