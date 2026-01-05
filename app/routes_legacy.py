from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app, jsonify, make_response
from flask_login import login_required, current_user
from app import db, limiter
from app.models import User, Device, Category, OperatingSystem
from app.forms import DeviceForm, CategoryForm, SearchForm, CSVImportForm, OperatingSystemForm
from app.security import require_valid_referrer, sanitize_form_data
from app.utils import create_default_categories
import csv
import io
import ipaddress
from datetime import datetime, timedelta
from sqlalchemy import func, extract
from collections import defaultdict

# Create device blueprint only (other blueprints now in separate modules)
device_bp = Blueprint('device', __name__)

# ============================================================================
# Device Routes (Legacy file - to be further refactored)
# NOTE: Main, Auth, and Admin routes have been moved to separate modules
# ============================================================================
@device_bp.route('/dashboard')
@login_required
def dashboard():
    """Device dashboard with search, filtering, and sorting"""
    page = request.args.get('page', 1, type=int)
    search_form = SearchForm(user_id=current_user.id)
    
    # Get sorting parameters
    sort_by = request.args.get('sort_by', 'hostname')
    sort_dir = request.args.get('sort_dir', 'asc')
    
    # Base query for user's devices
    query = Device.query.filter_by(user_id=current_user.id)
    
    # Apply search filter if provided
    search_term = request.args.get('search_term', '')
    if search_term:
        query = query.filter(
            Device.hostname.contains(search_term) |
            Device.short_name.contains(search_term) |
            Device.ip_address.contains(search_term) |
            Device.network_name.contains(search_term)
        )
        search_form.search_term.data = search_term
    
    # Apply category filter if provided
    category_filter = request.args.get('category_filter', 0, type=int)
    if category_filter > 0:
        query = query.filter_by(category_id=category_filter)
        search_form.category_filter.data = category_filter
    
    # Apply sorting
    sort_column = None
    if sort_by == 'hostname':
        sort_column = Device.hostname
    elif sort_by == 'short_name':
        sort_column = Device.short_name
    elif sort_by == 'ip_address':
        # For IP addresses, we'll convert to a sortable format
        sort_column = Device.ip_address
    elif sort_by == 'status':
        sort_column = Device.status
    elif sort_by == 'network_name':
        sort_column = Device.network_name
    elif sort_by == 'operating_system':
        sort_column = Device.operating_system
    elif sort_by == 'last_seen':
        sort_column = Device.last_seen
    elif sort_by == 'category':
        # Join with category table for sorting
        query = query.join(Category, Device.category_id == Category.id, isouter=True)
        sort_column = Category.name
    else:
        # Default to hostname
        sort_column = Device.hostname
        sort_by = 'hostname'
    
    # Apply sort direction
    if sort_dir == 'desc':
        if sort_by == 'last_seen':
            # For last_seen, handle NULL values by putting them last in desc order
            sort_column = sort_column.desc().nullslast()
        else:
            sort_column = sort_column.desc()
    else:
        if sort_by == 'last_seen':
            # For last_seen, handle NULL values by putting them last in asc order
            sort_column = sort_column.asc().nullslast()
        else:
            sort_column = sort_column.asc()
    
    # Order by sort column and paginate
    devices = query.order_by(sort_column).paginate(
        page=page, per_page=20, error_out=False
    )
    
    # Get device count by category for stats
    category_stats = db.session.query(
        Category.name, Category.color, db.func.count(Device.id)
    ).outerjoin(Device, (Device.category_id == Category.id) & (Device.user_id == current_user.id)).filter(
        (Category.user_id == current_user.id) | (Category.is_default == True)
    ).group_by(Category.id).all()
    
    # Get all available categories for bulk operations
    available_categories = Category.query.filter(
        (Category.user_id == current_user.id) | (Category.is_default == True)
    ).order_by(Category.name).all()
    
    return render_template('devices/dashboard.html',
                         title='Dashboard',
                         devices=devices,
                         search_form=search_form,
                         category_stats=category_stats,
                         available_categories=available_categories,
                         current_sort_by=sort_by,
                         current_sort_dir=sort_dir)

@device_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_device():
    """Add a new device"""
    form = DeviceForm(user_id=current_user.id)
    
    if form.validate_on_submit():
        from datetime import datetime
        device = Device(
            hostname=form.hostname.data,
            short_name=form.short_name.data,
            ip_address=form.ip_address.data,
            category_id=form.category_id.data,
            network_name=form.network_name.data,
            device_type=form.device_type.data,
            hypervisor=form.hypervisor.data,
            os_id=form.os_id.data if form.os_id.data != 0 else None,
            status=form.status.data,
            last_seen=datetime.utcnow() if form.status.data == 'online' else None,
            notes=form.notes.data,
            user_id=current_user.id
        )
        db.session.add(device)
        db.session.commit()
        flash(f'Device "{device.hostname}" added successfully!', 'success')
        return redirect(url_for('device.dashboard'))
    
    return render_template('devices/add_edit.html', title='Add Device', form=form)

@device_bp.route('/edit/<int:device_id>', methods=['GET', 'POST'])
@login_required
def edit_device(device_id):
    """Edit an existing device"""
    device = Device.query.filter_by(id=device_id, user_id=current_user.id).first_or_404()
    form = DeviceForm(user_id=current_user.id, obj=device)
    
    if form.validate_on_submit():
        from datetime import datetime
        old_status = device.status
        form.populate_obj(device)
        
        # Update last_seen if status changed to online
        if old_status != 'online' and device.status == 'online':
            device.last_seen = datetime.utcnow()
        
        db.session.commit()
        flash(f'Device "{device.hostname}" updated successfully!', 'success')
        return redirect(url_for('device.dashboard'))
    
    return render_template('devices/add_edit.html', title='Edit Device', form=form, device=device)

@device_bp.route('/delete/<int:device_id>', methods=['POST'])
@login_required
def delete_device(device_id):
    """Delete a device"""
    device = Device.query.filter_by(id=device_id, user_id=current_user.id).first_or_404()
    hostname = device.hostname
    db.session.delete(device)
    db.session.commit()
    flash(f'Device "{hostname}" deleted successfully!', 'success')
    return redirect(url_for('device.dashboard'))

@device_bp.route('/bulk-operations', methods=['POST'])
@login_required
@require_valid_referrer
def bulk_operations():
    """Handle bulk operations on devices"""
    device_ids = request.form.getlist('device_ids[]')
    operation = request.form.get('operation')
    
    if not device_ids:
        flash('No devices selected.', 'warning')
        return redirect(url_for('device.dashboard'))
    
    # Convert to integers and validate ownership
    try:
        device_ids = [int(id) for id in device_ids]
    except ValueError:
        flash('Invalid device selection.', 'error')
        return redirect(url_for('device.dashboard'))
    
    # Get devices owned by current user
    devices = Device.query.filter(
        Device.id.in_(device_ids),
        Device.user_id == current_user.id
    ).all()
    
    if not devices:
        flash('No valid devices found.', 'warning')
        return redirect(url_for('device.dashboard'))
    
    if operation == 'delete':
        return _bulk_delete_devices(devices)
    elif operation == 'change_category':
        return _bulk_change_category(devices)
    elif operation == 'change_status':
        return _bulk_change_status(devices)
    elif operation == 'export':
        return _bulk_export_devices(devices)
    else:
        flash('Invalid operation.', 'error')
        return redirect(url_for('device.dashboard'))

def _bulk_delete_devices(devices):
    """Bulk delete devices"""
    count = len(devices)
    hostnames = [device.hostname for device in devices]
    
    for device in devices:
        db.session.delete(device)
    
    db.session.commit()
    
    if count == 1:
        flash(f'Device "{hostnames[0]}" deleted successfully!', 'success')
    else:
        flash(f'{count} devices deleted successfully: {", ".join(hostnames[:3])}{"..." if count > 3 else ""}', 'success')
    
    return redirect(url_for('device.dashboard'))

def _bulk_change_category(devices):
    """Bulk change device category"""
    new_category_id = request.form.get('bulk_category')
    
    if not new_category_id:
        flash('No category selected.', 'warning')
        return redirect(url_for('device.dashboard'))
    
    try:
        new_category_id = int(new_category_id)
    except ValueError:
        flash('Invalid category selection.', 'error')
        return redirect(url_for('device.dashboard'))
    
    # Verify category exists and user has access
    category = Category.query.filter(
        Category.id == new_category_id,
        (Category.user_id == current_user.id) | (Category.is_default == True)
    ).first()
    
    if not category:
        flash('Invalid category selected.', 'error')
        return redirect(url_for('device.dashboard'))
    
    count = len(devices)
    for device in devices:
        device.category_id = new_category_id
        device.updated_at = datetime.utcnow()
    
    db.session.commit()
    
    flash(f'{count} device{"s" if count != 1 else ""} updated to category "{category.name}".', 'success')
    return redirect(url_for('device.dashboard'))

def _bulk_change_status(devices):
    """Bulk change device status"""
    new_status = request.form.get('bulk_status')
    
    if not new_status or new_status not in ['online', 'offline', 'unknown', 'maintenance']:
        flash('Invalid status selected.', 'error')
        return redirect(url_for('device.dashboard'))
    
    count = len(devices)
    for device in devices:
        device.status = new_status
        device.updated_at = datetime.utcnow()
        if new_status == 'online':
            device.last_seen = datetime.utcnow()
    
    db.session.commit()
    
    flash(f'{count} device{"s" if count != 1 else ""} status updated to "{new_status}".', 'success')
    return redirect(url_for('device.dashboard'))

def _bulk_export_devices(devices):
    """Export selected devices to CSV"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'Hostname', 'Short Name', 'IP Address', 'Category', 'Network Name', 
        'Hypervisor', 'Operating System', 'Status', 'Last Seen', 'Notes', 'Created At', 'Updated At'
    ])
    
    # Write device data
    for device in devices:
        writer.writerow([
            device.hostname,
            device.short_name or '',
            device.ip_address,
            device.category.name if device.category else '',
            device.network_name or '',
            device.hypervisor or '',
            device.operating_system or '',
            device.status or 'unknown',
            device.last_seen.isoformat() if device.last_seen else '',
            device.notes or '',
            device.created_at.isoformat() if device.created_at else '',
            device.updated_at.isoformat() if device.updated_at else ''
        ])
    
    # Create response
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename=selected_devices_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
    
    flash(f'{len(devices)} device{"s" if len(devices) != 1 else ""} exported successfully.', 'success')
    return response

@device_bp.route('/categories')
@login_required
def categories():
    """Manage categories"""
    user_categories = Category.query.filter_by(user_id=current_user.id).all()
    default_categories = Category.query.filter_by(is_default=True).all()
    return render_template('devices/categories.html',
                         title='Manage Categories',
                         user_categories=user_categories,
                         default_categories=default_categories)

@device_bp.route('/categories/add', methods=['GET', 'POST'])
@login_required
def add_category():
    """Add a new category"""
    form = CategoryForm()
    
    if form.validate_on_submit():
        category = Category(
            name=form.name.data,
            color=form.color.data,
            user_id=current_user.id
        )
        db.session.add(category)
        db.session.commit()
        flash(f'Category "{category.name}" added successfully!', 'success')
        return redirect(url_for('device.categories'))
    
    return render_template('devices/add_edit_category.html', title='Add Category', form=form)

@device_bp.route('/categories/edit/<int:category_id>', methods=['GET', 'POST'])
@login_required
def edit_category(category_id):
    """Edit an existing category"""
    category = Category.query.filter_by(id=category_id, user_id=current_user.id).first_or_404()
    form = CategoryForm(obj=category)
    
    if form.validate_on_submit():
        category.name = form.name.data
        category.color = form.color.data
        db.session.commit()
        flash(f'Category "{category.name}" updated successfully!', 'success')
        return redirect(url_for('device.categories'))
    
    return render_template('devices/add_edit_category.html', title='Edit Category', form=form, category=category)

@device_bp.route('/categories/delete/<int:category_id>', methods=['POST'])
@login_required
def delete_category(category_id):
    """Delete a category"""
    category = Category.query.filter_by(id=category_id, user_id=current_user.id).first_or_404()
    
    # Check if any devices are using this category
    device_count = Device.query.filter_by(category_id=category_id, user_id=current_user.id).count()
    
    if device_count > 0:
        flash(f'Cannot delete "{category.name}" because {device_count} device(s) are using it. Please reassign those devices first.', 'danger')
    else:
        name = category.name
        db.session.delete(category)
        db.session.commit()
        flash(f'Category "{name}" deleted successfully!', 'success')
    
    return redirect(url_for('device.categories'))

@device_bp.route('/operating-systems')
@login_required
def operating_systems():
    """Manage operating systems"""
    user_os = OperatingSystem.query.filter_by(user_id=current_user.id).order_by(OperatingSystem.name).all()
    default_os = OperatingSystem.query.filter_by(is_default=True).order_by(OperatingSystem.name).all()
    return render_template('devices/operating_systems.html',
                         title='Manage Operating Systems',
                         user_os=user_os,
                         default_os=default_os)

@device_bp.route('/operating-systems/add', methods=['GET', 'POST'])
@login_required
def add_operating_system():
    """Add a new operating system"""
    form = OperatingSystemForm()
    
    if form.validate_on_submit():
        # Check if OS already exists for this user
        existing = OperatingSystem.query.filter_by(
            name=form.name.data,
            user_id=current_user.id
        ).first()
        
        if existing:
            flash(f'Operating system "{form.name.data}" already exists!', 'warning')
        else:
            os_entry = OperatingSystem(
                name=form.name.data,
                user_id=current_user.id,
                is_default=False
            )
            db.session.add(os_entry)
            db.session.commit()
            flash(f'Operating system "{os_entry.name}" added successfully!', 'success')
        
        return redirect(url_for('device.operating_systems'))
    
    return render_template('devices/add_edit_os.html', title='Add Operating System', form=form)

@device_bp.route('/operating-systems/edit/<int:os_id>', methods=['GET', 'POST'])
@login_required
def edit_operating_system(os_id):
    """Edit an existing operating system"""
    os_entry = OperatingSystem.query.filter_by(id=os_id, user_id=current_user.id).first_or_404()
    form = OperatingSystemForm(obj=os_entry)
    
    if form.validate_on_submit():
        os_entry.name = form.name.data
        db.session.commit()
        flash(f'Operating system updated successfully!', 'success')
        return redirect(url_for('device.operating_systems'))
    
    return render_template('devices/add_edit_os.html', title='Edit Operating System', form=form, os=os_entry)

@device_bp.route('/operating-systems/delete/<int:os_id>', methods=['POST'])
@login_required
def delete_operating_system(os_id):
    """Delete an operating system"""
    os_entry = OperatingSystem.query.filter_by(id=os_id, user_id=current_user.id).first_or_404()
    
    # Check if any devices are using this OS
    device_count = Device.query.filter_by(os_id=os_id, user_id=current_user.id).count()
    
    if device_count > 0:
        flash(f'Cannot delete "{os_entry.name}" because {device_count} device(s) are using it. Please reassign those devices first.', 'danger')
    else:
        name = os_entry.name
        db.session.delete(os_entry)
        db.session.commit()
        flash(f'Operating system "{name}" deleted successfully!', 'success')
    
    return redirect(url_for('device.operating_systems'))

@device_bp.route('/statistics')
@login_required
def statistics():
    """Comprehensive device statistics and reporting"""
    # Basic stats
    total_devices = Device.query.filter_by(user_id=current_user.id).count()
    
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
    
    # Category distribution
    category_stats = db.session.query(
        Category.name,
        Category.color,
        func.count(Device.id).label('count')
    ).join(Device).filter(Device.user_id == current_user.id).group_by(Category.id).all()
    
    # Recent devices (last 10)
    recent_devices = Device.query.filter_by(user_id=current_user.id).order_by(
        Device.created_at.desc()
    ).limit(10).all()
    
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
    
    # Calculate percentages for hypervisors
    hypervisor_distribution = []
    for hypervisor, count in hypervisor_stats:
        percentage = (count / total_devices * 100) if total_devices > 0 else 0
        hypervisor_distribution.append({
            'name': hypervisor,
            'count': count,
            'percentage': percentage
        })
    
    # Format data for template
    stats = {
        'total_devices': total_devices,
        'total_networks': len([n for n in network_stats if n[0]]),  # Non-null networks
        'total_hypervisors': len([h for h in hypervisor_stats if h[0]]),  # Non-null hypervisors
        'total_categories': len(category_stats),
        'category_distribution': [
            {'name': name, 'color': color, 'count': count}
            for name, color, count in category_stats
        ],
        'network_distribution': [
            {'name': name, 'count': count}
            for name, count in network_stats
        ],
        'hypervisor_distribution': hypervisor_distribution,
        'recent_devices': recent_devices,
        'device_growth': [
            {'month': month, 'count': count}
            for month, count in growth_stats
        ] if growth_stats else [],
        'ip_ranges': ip_ranges
    }
    
    return render_template('devices/statistics.html', title='Device Statistics', stats=stats)

def analyze_ip_ranges(user_id):
    """Analyze IP address ranges and calculate utilization"""
    devices = Device.query.filter_by(user_id=user_id).all()
    
    # Group IPs by /24 subnet
    subnets = defaultdict(list)
    
    for device in devices:
        try:
            ip = ipaddress.ip_address(device.ip_address)
            if ip.version == 4:  # IPv4 only for now
                # Get /24 subnet
                network = ipaddress.ip_network(f"{ip}/{24}", strict=False)
                subnets[str(network)].append(device.ip_address)
        except ValueError:
            # Skip invalid IP addresses
            continue
    
    # Calculate utilization for each subnet
    ip_ranges = []
    for subnet, ips in subnets.items():
        # For /24 networks, theoretical max is 254 usable IPs
        max_ips = 254
        used_ips = len(set(ips))  # Unique IPs in this subnet
        percentage = (used_ips / max_ips) * 100
        
        ip_ranges.append({
            'range': subnet,
            'count': used_ips,
            'percentage': percentage
        })
    
    # Sort by usage count
    return sorted(ip_ranges, key=lambda x: x['count'], reverse=True)

@device_bp.route('/api-docs')
@login_required
def api_docs():
    """API documentation page"""
    return render_template('devices/api_docs.html', title='API Documentation')

@device_bp.route('/topology')
@login_required
def topology():
    """Network topology visualization page"""
    return render_template('devices/topology.html', title='Network Topology')

@device_bp.route('/network-connections')
@login_required
def network_connections():
    """Network connections management page"""
    from app.models import NetworkConnection
    connections = NetworkConnection.query.filter_by(user_id=current_user.id).all()
    return render_template('devices/network_connections.html', 
                          title='Network Connections',
                          connections=connections)

@device_bp.route('/network-connections/add', methods=['GET', 'POST'])
@login_required
def add_network_connection():
    """Add a new network connection"""
    from app.forms import NetworkConnectionForm
    from app.models import NetworkConnection, Device
    
    form = NetworkConnectionForm()
    
    # Get unique network names from user's devices for autocomplete
    networks = db.session.query(Device.network_name).filter(
        Device.user_id == current_user.id,
        Device.network_name.isnot(None),
        Device.network_name != ''
    ).distinct().all()
    network_list = sorted([n[0] for n in networks])
    
    if form.validate_on_submit():
        connection = NetworkConnection(
            source_network=form.source_network.data,
            target_network=form.target_network.data,
            description=form.description.data,
            user_id=current_user.id
        )
        db.session.add(connection)
        db.session.commit()
        flash(f'Network connection "{form.source_network.data} → {form.target_network.data}" created successfully!', 'success')
        return redirect(url_for('device.network_connections'))
    
    return render_template('devices/add_edit_network_connection.html',
                          title='Add Network Connection',
                          form=form,
                          networks=network_list)

@device_bp.route('/network-connections/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_network_connection(id):
    """Edit an existing network connection"""
    from app.forms import NetworkConnectionForm
    from app.models import NetworkConnection, Device
    
    connection = NetworkConnection.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    form = NetworkConnectionForm(obj=connection)
    
    # Get unique network names
    networks = db.session.query(Device.network_name).filter(
        Device.user_id == current_user.id,
        Device.network_name.isnot(None),
        Device.network_name != ''
    ).distinct().all()
    network_list = sorted([n[0] for n in networks])
    
    if form.validate_on_submit():
        connection.source_network = form.source_network.data
        connection.target_network = form.target_network.data
        connection.description = form.description.data
        connection.updated_at = datetime.utcnow()
        db.session.commit()
        flash(f'Network connection updated successfully!', 'success')
        return redirect(url_for('device.network_connections'))
    
    return render_template('devices/add_edit_network_connection.html',
                          title='Edit Network Connection',
                          form=form,
                          connection=connection,
                          networks=network_list)

@device_bp.route('/network-connections/delete/<int:id>', methods=['POST'])
@login_required
def delete_network_connection(id):
    """Delete a network connection"""
    from app.models import NetworkConnection
    
    connection = NetworkConnection.query.filter_by(id=id, user_id=current_user.id).first_or_404()
    source = connection.source_network
    target = connection.target_network
    db.session.delete(connection)
    db.session.commit()
    flash(f'Network connection "{source} → {target}" deleted successfully!', 'success')
    return redirect(url_for('device.network_connections'))

@device_bp.route('/export/csv')
@login_required
def export_csv():
    """Export user's devices to CSV"""
    devices = Device.query.filter_by(user_id=current_user.id).all()
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow(['Hostname', 'Short Name', 'IP Address', 'Category', 'Network Name', 'Hypervisor', 'Operating System', 'Notes'])
    
    # Write device data
    for device in devices:
        writer.writerow([
            device.hostname,
            device.short_name or '',
            device.ip_address,
            device.category.name if device.category else '',
            device.network_name or '',
            device.hypervisor or '',
            device.operating_system or '',
            device.notes or ''
        ])
    
    # Create response
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = 'attachment; filename=homelab_devices.csv'
    
    return response

@device_bp.route('/import/csv', methods=['GET', 'POST'])
@login_required
def import_csv():
    """Import devices from CSV file"""
    form = CSVImportForm()
    
    if form.validate_on_submit():
        csv_file = form.csv_file.data
        import_results = {'success': 0, 'errors': [], 'skipped': 0}
        
        try:
            # Read CSV content
            csv_content = csv_file.read()
            if isinstance(csv_content, bytes):
                csv_content = csv_content.decode('utf-8')
            
            # Parse CSV
            csv_reader = csv.DictReader(io.StringIO(csv_content))
            
            # Get all categories for lookup
            categories = {cat.name.lower(): cat for cat in Category.query.filter(
                (Category.user_id == current_user.id) | (Category.is_default == True)
            ).all()}
            
            for row_num, row in enumerate(csv_reader, start=2):  # Start at 2 for header
                try:
                    # Clean and validate required fields
                    hostname = row.get('Hostname', '').strip()
                    ip_address = row.get('IP Address', '').strip()
                    
                    if not hostname or not ip_address:
                        import_results['errors'].append(f"Row {row_num}: Missing hostname or IP address")
                        continue
                    
                    # Check for duplicate hostname or IP
                    existing_device = Device.query.filter_by(user_id=current_user.id).filter(
                        (Device.hostname == hostname) | (Device.ip_address == ip_address)
                    ).first()
                    
                    if existing_device:
                        import_results['skipped'] += 1
                        import_results['errors'].append(f"Row {row_num}: Device with hostname '{hostname}' or IP '{ip_address}' already exists")
                        continue
                    
                    # Validate IP address format
                    import ipaddress
                    try:
                        ipaddress.ip_address(ip_address)
                    except ValueError:
                        import_results['errors'].append(f"Row {row_num}: Invalid IP address '{ip_address}'")
                        continue
                    
                    # Find or assign default category
                    category_name = row.get('Category', '').strip().lower()
                    category = categories.get(category_name) or categories.get('other')
                    
                    if not category:
                        # Create default "Other" category if it doesn't exist
                        category = Category(name='Other', color='#6c757d', is_default=True)
                        db.session.add(category)
                        db.session.flush()
                        categories['other'] = category
                    
                    # Create new device
                    device = Device(
                        hostname=hostname,
                        short_name=row.get('Short Name', '').strip() or None,
                        ip_address=ip_address,
                        category_id=category.id,
                        network_name=row.get('Network Name', '').strip() or None,
                        hypervisor=row.get('Hypervisor', '').strip() or None,
                        operating_system=row.get('Operating System', '').strip() or None,
                        notes=row.get('Notes', '').strip() or None,
                        user_id=current_user.id
                    )
                    
                    db.session.add(device)
                    import_results['success'] += 1
                    
                except Exception as e:
                    import_results['errors'].append(f"Row {row_num}: {str(e)}")
                    continue
            
            # Commit all changes
            db.session.commit()
            
            # Show results to user
            if import_results['success'] > 0:
                flash(f"Successfully imported {import_results['success']} devices!", 'success')
            
            if import_results['skipped'] > 0:
                flash(f"Skipped {import_results['skipped']} duplicate devices", 'warning')
            
            if import_results['errors']:
                error_msg = f"Import completed with {len(import_results['errors'])} errors. "
                if len(import_results['errors']) <= 5:
                    error_msg += "Errors: " + "; ".join(import_results['errors'][:5])
                else:
                    error_msg += f"First 5 errors: " + "; ".join(import_results['errors'][:5])
                flash(error_msg, 'warning')
            
            return redirect(url_for('device.dashboard'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error processing CSV file: {str(e)}', 'danger')
    
    return render_template('devices/import_csv.html', title='Import CSV', form=form)

@device_bp.route('/export/csv-template')
@login_required
def export_csv_template():
    """Export a CSV template for importing devices"""
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header row
    writer.writerow(['Hostname', 'Short Name', 'IP Address', 'Category', 'Network Name', 'Hypervisor', 'Notes'])
    
    # Write sample rows
    writer.writerow(['server01', 'srv01', '192.168.1.100', 'Server', 'LAN', 'proxmox', 'Main web server'])
    writer.writerow(['switch01', '', '192.168.1.1', 'Network', 'Management', '', 'Core network switch'])
    writer.writerow(['nas01', 'storage', '192.168.1.200', 'Storage', 'LAN', 'bare-metal', 'Primary storage'])
    
    # Create response
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = 'attachment; filename=homelab_devices_template.csv'
    
    return response

# Network Discovery routes
@device_bp.route('/discover')
@login_required
def network_discovery():
    """Network discovery page - TEMPORARILY DISABLED"""
    # Network discovery functionality has been temporarily disabled due to technical issues
    # Redirecting to dashboard for now
    flash('Network discovery is temporarily unavailable. Please add devices manually.', 'info')
    return redirect(url_for('device.dashboard'))

@device_bp.route('/api/discover', methods=['POST'])
@login_required
@require_valid_referrer  
def api_network_discovery():
    """API endpoint for network discovery - TEMPORARILY DISABLED"""
    return jsonify({'success': False, 'error': 'Network discovery is temporarily unavailable'}), 503

@device_bp.route('/api/ping/<ip_address>')
@login_required
def api_ping_device(ip_address):
    """API endpoint to ping a specific device - TEMPORARILY DISABLED"""
    return jsonify({'success': False, 'error': 'Ping functionality is temporarily unavailable'}), 503

@device_bp.route('/api/auto-detect-network')
@login_required
def api_auto_detect_network():
    """API endpoint to auto-detect local network - TEMPORARILY DISABLED"""
    return jsonify({'success': False, 'error': 'Auto-detect network is temporarily unavailable'}), 503

# ============================================================================
# Helper Functions
# ============================================================================
# NOTE: create_default_categories() moved to app/utils.py
# NOTE: Admin routes moved to app/routes/admin_routes.py