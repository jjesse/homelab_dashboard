# Network Topology Visualization - Visual Examples

## Example Topology Maps

### Example 1: Simple Homelab Setup

```
┌─────────────────────────────────────────────────────────┐
│                   Server Network                         │
│  ┌──────────────┐    ┌──────────────┐                   │
│  │   jupiter    │    │   saturn     │                   │
│  │  (Physical)  │    │  (Physical)  │                   │
│  │  Hypervisor  │    │  Hypervisor  │                   │
│  └──────┬───────┘    └──────┬───────┘                   │
│         │                   │                            │
│    ┌────┴─────┬────────┐    │                            │
│    │          │        │    │                            │
│  ┌─▼──┐    ┌─▼──┐  ┌─▼──┐  │                            │
│  │uranus│  │neptune││mars│ │                            │
│  │(VM) │  │ (VM) ││(VM)│  │                            │
│  └────┘   └─────┘ └────┘   │                            │
└─────────────────────────────┼────────────────────────────┘
                              │
                              │ Network Connection
                              │
┌─────────────────────────────┼────────────────────────────┐
│                   Client Network                         │
│                             │                             │
│                        ┌────▼────┐                        │
│                        │  pluto  │                        │
│                        │(Physical)│                       │
│                        └─────────┘                        │
└─────────────────────────────────────────────────────────┘
```

### Example 2: Multi-Cloud Setup

```
┌────────────────────┐  ┌────────────────────┐  ┌────────────────────┐
│   Server Network   │  │   Azure Network    │  │   AWS Network      │
│                    │  │                    │  │                    │
│  ┌──────────────┐  │  │  ┌──────────────┐  │  │  ┌──────────────┐  │
│  │   jupiter    │  │  │  │  azure-vm-1  │  │  │  │  aws-ec2-1   │  │
│  │  Hypervisor  │  │  │  │   (Virtual)  │  │  │  │   (Virtual)  │  │
│  └──────┬───────┘  │  │  └──────────────┘  │  │  └──────────────┘  │
│         │          │  │                    │  │                    │
│    ┌────┴─────┐    │  │  ┌──────────────┐  │  │  ┌──────────────┐  │
│    │          │    │  │  │  azure-vm-2  │  │  │  │  aws-ec2-2   │  │
│  ┌─▼──┐    ┌─▼──┐  │  │  │   (Virtual)  │  │  │  │   (Virtual)  │  │
│  │vm-1│    │vm-2│  │  │  └──────────────┘  │  │  └──────────────┘  │
│  └────┘    └────┘  │  │                    │  │                    │
└────────────────────┘  └────────────────────┘  └────────────────────┘
```

## Visual Legend

### Node Types in Topology View

#### Physical Device
```
     ┌─────────────┐
     │   saturn    │  ← Gray/Category color
     │  Physical   │  ← Circular node
     │  192.168.1.5│
     └─────────────┘
     Border: Green (online), Red (offline), Yellow (unknown)
```

#### Virtual Machine
```
     ┌─────────────┐
     │    mars     │  ← Cyan/Turquoise color
     │   Virtual   │  ← Circular node
     │192.168.1.10 │
     └─────────────┘
     Border: Green (online), Red (offline), Yellow (unknown)
```

#### Network Node
```
     ┏━━━━━━━━━━━━━━━━━━━┓
     ┃  Server Network   ┃  ← Light gray box
     ┃   (Network)       ┃  ← Rectangular node
     ┗━━━━━━━━━━━━━━━━━━━┛
```

### Edge Types (Connections)

#### Hypervisor Relationship (Solid Red Line)
```
    [VM]  ────────────────>  [Hypervisor]
          Solid red arrow
          Label: "runs on"
```

#### Network Membership (Dashed Blue Line)
```
    [Device]  - - - - - - >  [Network]
              Dashed blue arrow
              Label: "member"
```

## Real-World Example Data

### Device Configuration Table

| Hostname                  | Type     | Hypervisor            | Network        | Status  |
|---------------------------|----------|-----------------------|----------------|---------|
| saturn.jessefamily.local  | Physical | -                     | Server Network | online  |
| jupiter.jessefamily.local | Physical | -                     | Server Network | online  |
| mars.jessefamily.local    | Virtual  | saturn.jessefamily... | Client Network | online  |
| venus.jessefamily.local   | Virtual  | saturn.jessefamily... | Client Network | online  |
| uranus.jessefamily.local  | Virtual  | jupiter.jessefamily...| Server Network | online  |
| neptune.jessefamily.local | Virtual  | jupiter.jessefamily...| Server Network | offline |
| pluto.jessefamily.local   | Physical | -                     | Client Network | online  |

### Resulting Topology Relationships

**Hypervisor Edges (Red Solid)**:
1. mars → saturn (runs on)
2. venus → saturn (runs on)
3. uranus → jupiter (runs on)
4. neptune → jupiter (runs on)

**Network Edges (Blue Dashed)**:
1. saturn → Server Network (member)
2. jupiter → Server Network (member)
3. mars → Client Network (member)
4. venus → Client Network (member)
5. uranus → Server Network (member)
6. neptune → Server Network (member)
7. pluto → Client Network (member)

## Interactive Features Visualization

### Filter States

#### All Enabled (Default View)
```
[✓] Physical  [✓] Virtual  [✓] Networks

Shows: All nodes and all connections
```

#### Virtual Machines Only
```
[✗] Physical  [✓] Virtual  [✓] Networks

Shows: Only VMs and their network connections
Hidden: Physical hosts and hypervisor relationships
```

#### Physical Machines Only
```
[✓] Physical  [✗] Virtual  [✓] Networks

Shows: Only physical machines and network connections
Hidden: VMs and hypervisor relationships
```

#### Devices Only (No Networks)
```
[✓] Physical  [✓] Virtual  [✗] Networks

Shows: All devices and hypervisor relationships
Hidden: Network grouping nodes and network edges
```

## Status Indicators

### Node Border Colors

```
┌───────────┐
│           │  Green border (3px)
│  Online   │  ═══════════════════
│           │
└───────────┘

┌───────────┐
│           │  Red border (3px)
│  Offline  │  ═══════════════════
│           │
└───────────┘

┌───────────┐
│           │  Yellow border (2px)
│  Unknown  │  ═══════════════════
│           │
└───────────┘
```

## Layout Examples

### Automatic Physics Layout
```
Before stabilization:
   ●     ●
      ●        ●
●          ●
    ●   ●

After stabilization (automatic):
      ●───●───●
      │   │   │
      ●───●───●
      │
      ●
```

The physics engine automatically:
- Separates overlapping nodes
- Minimizes edge crossings
- Creates balanced spacing
- Groups related nodes

### Manual Layout (Physics Disabled)
```
User can drag nodes to custom positions:

    Hypervisors
    ●        ●
    │        │
    ├──┬──┐  └──┐
    │  │  │     │
    ●  ●  ●     ●
    
    VMs arranged by function
```

## Click Interaction Flow

```
1. User clicks on node "mars"
   ↓
2. JavaScript captures click event
   ↓
3. showDeviceInfo() function called
   ↓
4. Device info panel slides up from bottom
   ↓
5. Panel shows:
   ┌──────────────────────────────┐
   │ Device Details          [X]  │
   ├──────────────────────────────┤
   │ Hostname: mars.jessefamily...│
   │ IP: 192.168.1.10             │
   │ Type: Virtual                │
   │ Status: Online               │
   │ Category: Server             │
   │ Network: Client Network      │
   │ Hypervisor: saturn.jess...   │
   └──────────────────────────────┘
```

## Zoom and Pan Controls

```
Zoom In:  Mouse wheel up    →  Nodes appear larger
Zoom Out: Mouse wheel down  →  Nodes appear smaller
Pan:      Click + drag bg   →  Move entire graph
Reset:    Click button      →  Fit all nodes on screen
```

## Stats Dashboard Example

```
┌─────────────┬─────────────┬─────────────┬─────────────┐
│ Total       │ Physical/   │ Networks    │ Online/     │
│ Devices     │ Virtual     │             │ Offline     │
├─────────────┼─────────────┼─────────────┼─────────────┤
│     15      │   5 / 10    │      3      │  12 / 2     │
└─────────────┴─────────────┴─────────────┴─────────────┘
```

Updates in real-time as you filter or refresh the topology.

## Mobile View Adjustments

### Desktop (Wide Screen)
```
┌────────────────────────────────────────────────┐
│ Navbar                                         │
├────────────────────────────────────────────────┤
│ Stats: [Total] [Phys/Virt] [Networks] [Status]│
├────────────────────────────────────────────────┤
│                                                │
│            Topology Visualization              │
│                 (600px height)                 │
│                                                │
├────────────────────────────────────────────────┤
│ Legend: Node Types | Connection Types         │
└────────────────────────────────────────────────┘
```

### Mobile (Narrow Screen)
```
┌──────────────────┐
│ Navbar (burger)  │
├──────────────────┤
│ [Total]          │
│ [Phys/Virt]      │
│ [Networks]       │
│ [Status]         │
├──────────────────┤
│                  │
│   Topology       │
│   (pinch zoom)   │
│                  │
├──────────────────┤
│ Legend (compact) │
└──────────────────┘
```

## Performance Considerations

### Small Topology (< 20 devices)
- ✅ Physics enabled by default
- ✅ Smooth animations
- ✅ Real-time updates

### Medium Topology (20-50 devices)
- ⚠️  Consider disabling physics after layout
- ✅ Use filters to focus on subsets
- ✅ Manual node positioning

### Large Topology (> 50 devices)
- ⚠️  Disable physics immediately
- ⚠️  Use filters extensively
- ⚠️  Consider network clustering
- 💡 Future: Implement hierarchical layout

## Color Palette Reference

### Device Categories (Customizable)
- Server: `#007bff` (Blue)
- Network Equipment: `#28a745` (Green)
- Storage: `#ffc107` (Yellow)
- Desktop: `#6c757d` (Gray)

### Status Indicators (Fixed)
- Online: `#28a745` (Green)
- Offline: `#dc3545` (Red)
- Unknown: `#ffc107` (Yellow)

### Relationship Types (Fixed)
- Hypervisor edge: `#ff6b6b` (Light red)
- Network edge: `#4dabf7` (Light blue)

### Network Nodes (Fixed)
- Background: `#e9ecef` (Light gray)
- Border: `#adb5bd` (Medium gray)

---

**This visualization makes complex infrastructure relationships instantly understandable!**
