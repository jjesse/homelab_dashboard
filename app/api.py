from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db, limiter
from app.models import User, Device, Category, NetworkConnection
from app.routes_legacy import analyze_ip_ranges
from datetime import datetime, timedelta
from sqlalchemy import func

# Create API blueprint
api_bp = Blueprint('api', __name__)

@api_bp.route('/devices', methods=['GET'])
@login_required
@limiter.limit("60 per minute")  # API rate limiting
def api_devices():
    """Get all devices for the current user"""
    # Optional query parameters
    category_id = request.args.get('category', type=int)
    search = request.args.get('search', '')
    limit = request.args.get('limit', default=100, type=int)
    offset = request.args.get('offset', default=0, type=int)
    
    # Build query
    query = Device.query.filter_by(user_id=current_user.id)
    
    # Apply filters
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    if search:
        query = query.filter(
            Device.hostname.contains(search) |
            Device.short_name.contains(search) |
            Device.ip_address.contains(search) |
            Device.network_name.contains(search)
        )
    
    # Apply pagination
    devices = query.offset(offset).limit(limit).all()
    total = query.count()
    
    # Convert to JSON
    devices_data = []
    for device in devices:
        device_data = {
            'id': device.id,
            'hostname': device.hostname,
            'short_name': device.short_name,
            'ip_address': device.ip_address,
            'network_name': device.network_name,
            'hypervisor': device.hypervisor,
            'notes': device.notes,
            'created_at': device.created_at.isoformat() if device.created_at else None,
            'updated_at': device.updated_at.isoformat() if device.updated_at else None,
            'category': {
                'id': device.category.id,
                'name': device.category.name,
                'color': device.category.color
            } if device.category else None
        }
        devices_data.append(device_data)
    
    return jsonify({
        'devices': devices_data,
        'total': total,
        'offset': offset,
        'limit': limit,
        'count': len(devices_data)
    })

@api_bp.route('/devices/<int:device_id>', methods=['GET'])
@login_required
@limiter.limit("60 per minute")
def api_device_detail(device_id):
    """Get a specific device by ID"""
    device = Device.query.filter_by(id=device_id, user_id=current_user.id).first()
    
    if not device:
        return jsonify({'error': 'Device not found'}), 404
    
    device_data = {
        'id': device.id,
        'hostname': device.hostname,
        'short_name': device.short_name,
        'ip_address': device.ip_address,
        'network_name': device.network_name,
        'hypervisor': device.hypervisor,
        'notes': device.notes,
        'created_at': device.created_at.isoformat() if device.created_at else None,
        'updated_at': device.updated_at.isoformat() if device.updated_at else None,
        'category': {
            'id': device.category.id,
            'name': device.category.name,
            'color': device.category.color,
            'is_default': device.category.is_default
        } if device.category else None
    }
    
    return jsonify(device_data)

@api_bp.route('/categories', methods=['GET'])
@login_required
@limiter.limit("60 per minute")
def api_categories():
    """Get all categories available to the current user"""
    categories = Category.query.filter(
        (Category.user_id == current_user.id) | (Category.is_default == True)
    ).order_by(Category.name).all()
    
    categories_data = []
    for category in categories:
        # Count devices in this category for the current user
        device_count = Device.query.filter_by(
            user_id=current_user.id,
            category_id=category.id
        ).count()
        
        category_data = {
            'id': category.id,
            'name': category.name,
            'color': category.color,
            'is_default': category.is_default,
            'device_count': device_count,
            'created_at': category.created_at.isoformat() if category.created_at else None
        }
        categories_data.append(category_data)
    
    return jsonify({
        'categories': categories_data,
        'total': len(categories_data)
    })

@api_bp.route('/statistics', methods=['GET'])
@login_required
def api_statistics():
    """Get comprehensive statistics for the current user's devices"""
    # Basic counts
    total_devices = Device.query.filter_by(user_id=current_user.id).count()
    
    # Category distribution
    category_stats = db.session.query(
        Category.id,
        Category.name,
        Category.color,
        func.count(Device.id).label('count')
    ).join(Device).filter(Device.user_id == current_user.id).group_by(Category.id).all()
    
    # Network distribution
    network_stats = db.session.query(
        Device.network_name,
        func.count(Device.id).label('count')
    ).filter_by(user_id=current_user.id).group_by(Device.network_name).all()
    
    # Hypervisor distribution
    hypervisor_stats = db.session.query(
        Device.hypervisor,
        func.count(Device.id).label('count')
    ).filter_by(user_id=current_user.id).group_by(Device.hypervisor).all()
    
    # Device growth over time (last 12 months)
    twelve_months_ago = datetime.utcnow() - timedelta(days=365)
    
    # Database-agnostic date formatting
    database_url = current_app.config['SQLALCHEMY_DATABASE_URI']
    if database_url.startswith('postgresql'):
        # PostgreSQL: use to_char()
        month_format = func.to_char(Device.created_at, 'YYYY-MM')
    else:
        # SQLite: use strftime()
        month_format = func.strftime('%Y-%m', Device.created_at)
    
    growth_stats = db.session.query(
        month_format.label('month'),
        func.count(Device.id).label('count')
    ).filter(
        Device.user_id == current_user.id,
        Device.created_at >= twelve_months_ago
    ).group_by(month_format).order_by('month').all()
    
    # IP range analysis
    ip_ranges = analyze_ip_ranges(current_user.id)
    
    # Recent devices (last 10)
    recent_devices = Device.query.filter_by(user_id=current_user.id).order_by(
        Device.created_at.desc()
    ).limit(10).all()
    
    # Format data for JSON response
    statistics_data = {
        'summary': {
            'total_devices': total_devices,
            'total_categories': len(category_stats),
            'total_networks': len([n for n in network_stats if n[0]]),
            'total_hypervisors': len([h for h in hypervisor_stats if h[0]])
        },
        'categories': [
            {
                'id': cat_id,
                'name': name,
                'color': color,
                'device_count': count,
                'percentage': (count / total_devices * 100) if total_devices > 0 else 0
            }
            for cat_id, name, color, count in category_stats
        ],
        'networks': [
            {
                'name': name or 'Unknown',
                'device_count': count,
                'percentage': (count / total_devices * 100) if total_devices > 0 else 0
            }
            for name, count in network_stats
        ],
        'hypervisors': [
            {
                'name': name or 'Bare Metal',
                'device_count': count,
                'percentage': (count / total_devices * 100) if total_devices > 0 else 0
            }
            for name, count in hypervisor_stats
        ],
        'device_growth': [
            {
                'month': month,
                'devices_added': count
            }
            for month, count in growth_stats
        ],
        'ip_ranges': ip_ranges,
        'recent_devices': [
            {
                'id': device.id,
                'hostname': device.hostname,
                'ip_address': device.ip_address,
                'category': device.category.name if device.category else 'Unknown',
                'created_at': device.created_at.isoformat() if device.created_at else None
            }
            for device in recent_devices
        ]
    }
    
    return jsonify(statistics_data)

@api_bp.route('/search', methods=['GET'])
@login_required
def api_search():
    """Search devices with advanced filtering options"""
    # Query parameters
    query_text = request.args.get('q', '')
    category_id = request.args.get('category', type=int)
    network = request.args.get('network', '')
    hypervisor = request.args.get('hypervisor', '')
    limit = request.args.get('limit', default=50, type=int)
    
    # Build query
    query = Device.query.filter_by(user_id=current_user.id)
    
    # Apply filters
    if query_text:
        query = query.filter(
            Device.hostname.contains(query_text) |
            Device.short_name.contains(query_text) |
            Device.ip_address.contains(query_text) |
            Device.notes.contains(query_text)
        )
    
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    if network:
        query = query.filter(Device.network_name.contains(network))
    
    if hypervisor:
        query = query.filter(Device.hypervisor.contains(hypervisor))
    
    # Execute query
    devices = query.limit(limit).all()
    
    # Format results
    results = []
    for device in devices:
        device_data = {
            'id': device.id,
            'hostname': device.hostname,
            'short_name': device.short_name,
            'ip_address': device.ip_address,
            'network_name': device.network_name,
            'hypervisor': device.hypervisor,
            'category': {
                'name': device.category.name,
                'color': device.category.color
            } if device.category else None
        }
        results.append(device_data)
    
    return jsonify({
        'query': query_text,
        'filters': {
            'category_id': category_id,
            'network': network,
            'hypervisor': hypervisor
        },
        'results': results,
        'count': len(results),
        'limit': limit
    })

@api_bp.route('/health', methods=['GET'])
def api_health():
    """API health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'version': '1.0',
        'timestamp': datetime.utcnow().isoformat(),
        'endpoints': {
            'devices': '/api/devices',
            'categories': '/api/categories',
            'statistics': '/api/statistics',
            'search': '/api/search'
        }
    })

@api_bp.route('/topology', methods=['GET'])
@login_required
@limiter.limit("60 per minute")
def api_topology():
    """Get device topology data for network visualization"""
    try:
        devices = Device.query.filter_by(user_id=current_user.id).all()
        
        nodes = []
        edges = []
        networks = {}  # Track unique networks
        hypervisors = {}  # Track hypervisors
        
        # First pass: Create nodes for devices and track networks/hypervisors
        for device in devices:
            # Get device type safely
            device_type = getattr(device, 'device_type', None) or 'physical'
            
            # Create device node
            node = {
                'id': f'device-{device.id}',
                'label': device.short_name or device.hostname.split('.')[0],
                'title': f"{device.hostname}\n{device.ip_address}\nStatus: {device.status}",
                'type': device_type,
                'network': device.network_name,
                'status': device.status,
                'category': device.category.name if device.category else 'Uncategorized',
                'color': device.category.color if device.category else '#6c757d',
                'hypervisor': device.hypervisor
            }
            nodes.append(node)
            
            # Track networks
            if device.network_name:
                if device.network_name not in networks:
                    networks[device.network_name] = {
                        'id': f'network-{len(networks)}',
                        'label': device.network_name,
                        'type': 'network'
                    }
            
            # Track hypervisors
            if device.hypervisor:
                if device.hypervisor not in hypervisors:
                    hypervisors[device.hypervisor] = None  # Will link later
        
        # Second pass: Create edges for relationships
        for device in devices:
            device_id = f'device-{device.id}'
            
            # Link to hypervisor if this is a virtual machine
            if device.hypervisor:
                # Find the hypervisor device
                hypervisor_device = next((d for d in devices if d.hostname == device.hypervisor or 
                                         (d.short_name and d.short_name == device.hypervisor)), None)
                if hypervisor_device:
                    edges.append({
                        'from': device_id,
                        'to': f'device-{hypervisor_device.id}',
                        'label': 'runs on',
                        'type': 'hypervisor',
                        'arrows': 'to',
                        'dashes': False,
                        'color': {'color': '#ff6b6b', 'highlight': '#ff5252'}
                    })
            
            # Link to network
            if device.network_name and device.network_name in networks:
                edges.append({
                    'from': device_id,
                    'to': networks[device.network_name]['id'],
                    'label': 'member',
                    'type': 'network',
                    'arrows': 'to',
                    'dashes': True,
                    'color': {'color': '#4dabf7', 'highlight': '#339af0'}
                })
        
        # Add network nodes
        for network_data in networks.values():
            nodes.append({
                'id': network_data['id'],
                'label': network_data['label'],
                'title': f"Network: {network_data['label']}",
                'type': 'network',
                'shape': 'box',
                'color': {'background': '#e9ecef', 'border': '#adb5bd'},
                'font': {'size': 14, 'color': '#495057'}
            })
        
        # Add network-to-network connections
        network_connections = NetworkConnection.query.filter_by(user_id=current_user.id).all()
        for conn in network_connections:
            # Find network nodes
            source_net = next((n for n in networks.values() if n['label'] == conn.source_network), None)
            target_net = next((n for n in networks.values() if n['label'] == conn.target_network), None)
            
            if source_net and target_net:
                edges.append({
                    'from': source_net['id'],
                    'to': target_net['id'],
                    'label': conn.description or 'connects to',
                    'type': 'network_connection',
                    'arrows': 'to',
                    'dashes': False,
                    'color': {'color': '#51cf66', 'highlight': '#40c057'},
                    'width': 3
                })
        
        return jsonify({
            'nodes': nodes,
            'edges': edges,
            'stats': {
                'total_devices': len(devices),
                'physical_devices': sum(1 for d in devices if (getattr(d, 'device_type', None) or 'physical') == 'physical'),
                'virtual_devices': sum(1 for d in devices if (getattr(d, 'device_type', None) or 'physical') == 'virtual'),
                'networks': len(networks),
                'network_connections': len(network_connections),
                'hypervisors': len(hypervisors),
                'online': sum(1 for d in devices if d.status == 'online'),
                'offline': sum(1 for d in devices if d.status == 'offline'),
                'unknown': sum(1 for d in devices if d.status == 'unknown')
            }
        })
    except Exception as e:
        current_app.logger.error(f"Error in topology API: {str(e)}")
        return jsonify({'error': 'Failed to generate topology data', 'message': str(e)}), 500

# Error handlers for API
@api_bp.errorhandler(404)
def api_not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@api_bp.errorhandler(500)
def api_internal_error(error):
    return jsonify({'error': 'Internal server error'}), 500