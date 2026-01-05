#!/usr/bin/env python3
"""
Simple Standalone Homelab Tracker - SQLite Only
================================================

This is a minimal, zero-dependency version of the Homelab Device Tracker
that uses ONLY Python's built-in libraries.

⚠️  IMPORTANT: SQLite-Only Deployment
   - Uses SQLite database (homelab_simple.db)
   - No PostgreSQL support
   - No external dependencies (Flask, SQLAlchemy, etc.)
   - No connection pooling or advanced concurrency features
   
📋 Use Cases:
   - Quick testing without installing dependencies
   - Emergency access when Docker is unavailable
   - Offline/air-gapped environments
   - Single-user development scenarios
   
🚀 For Production Use:
   - Use the full Flask application (run.py)
   - PostgreSQL recommended for multi-user environments
   - Docker deployment with docker-compose.yml
   
⚡ Quick Start:
   python3 simple_app.py
   Access at: http://localhost:5000
"""

import http.server
import socketserver
import urllib.parse
import json
import sqlite3
import hashlib
import uuid
import os
from datetime import datetime
import html
import cgi

PORT = 5000
DATABASE = 'homelab_simple.db'

# HTML Templates
HTML_HEADER = '''<!DOCTYPE html>
<html>
<head>
    <title>Homelab Tracker</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background-color: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; background: white; padding: 20px; border-radius: 5px; }
        .header { background: #007bff; color: white; padding: 15px; margin: -20px -20px 20px -20px; border-radius: 5px 5px 0 0; }
        .nav { margin-bottom: 20px; }
        .nav a { margin-right: 15px; color: #007bff; text-decoration: none; }
        .nav a:hover { text-decoration: underline; }
        .form-group { margin-bottom: 15px; }
        .form-group label { display: block; margin-bottom: 5px; font-weight: bold; }
        .form-group input, .form-group select, .form-group textarea { 
            width: 100%; padding: 8px; border: 1px solid #ddd; border-radius: 3px; box-sizing: border-box; 
        }
        .btn { 
            background: #007bff; color: white; padding: 10px 20px; border: none; 
            border-radius: 3px; cursor: pointer; text-decoration: none; display: inline-block; 
        }
        .btn:hover { background: #0056b3; }
        .btn-danger { background: #dc3545; }
        .btn-danger:hover { background: #c82333; }
        .device-list { margin-top: 20px; }
        .device-item { 
            background: #f8f9fa; padding: 15px; margin-bottom: 10px; border-radius: 3px; 
            border-left: 4px solid #007bff; 
        }
        .device-hostname { font-weight: bold; font-size: 18px; }
        .device-details { color: #666; margin-top: 5px; }
        .alert { padding: 15px; margin-bottom: 20px; border-radius: 3px; }
        .alert-success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .alert-error { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background-color: #f8f9fa; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🖥️ Homelab Device Tracker</h1>
        </div>
        <div class="nav">
            <a href="/">Home</a>
            <a href="/devices">Devices</a>
            <a href="/add">Add Device</a>
            <a href="/export">Export CSV</a>
        </div>
'''

HTML_FOOTER = '''
    </div>
</body>
</html>
'''

class HomelabDB:
    def __init__(self):
        self.init_db()
    
    def init_db(self):
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        # Create devices table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS devices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                hostname TEXT NOT NULL,
                short_name TEXT,
                ip_address TEXT NOT NULL,
                category TEXT DEFAULT 'Other',
                network_name TEXT,
                hypervisor TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_device(self, hostname, short_name, ip_address, category, network_name, hypervisor, notes):
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO devices (hostname, short_name, ip_address, category, network_name, hypervisor, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (hostname, short_name, ip_address, category, network_name, hypervisor, notes))
        
        conn.commit()
        conn.close()
    
    def get_devices(self):
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM devices ORDER BY hostname')
        devices = cursor.fetchall()
        
        conn.close()
        return devices
    
    def delete_device(self, device_id):
        conn = sqlite3.connect(DATABASE)
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM devices WHERE id = ?', (device_id,))
        
        conn.commit()
        conn.close()

class HomelabHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        self.db = HomelabDB()
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        path = self.path.split('?')[0]
        
        if path == '/' or path == '/devices':
            self.show_devices()
        elif path == '/add':
            self.show_add_form()
        elif path == '/export':
            self.export_csv()
        else:
            self.send_error(404)
    
    def do_POST(self):
        if self.path == '/add':
            self.add_device()
        elif self.path.startswith('/delete/'):
            device_id = self.path.split('/')[-1]
            self.delete_device(device_id)
        else:
            self.send_error(404)
    
    def show_devices(self):
        devices = self.db.get_devices()
        
        content = HTML_HEADER + '''
        <h2>📋 Device List</h2>
        <p>Total devices: {}</p>
        <table>
            <tr>
                <th>Hostname</th>
                <th>Short Name</th>
                <th>IP Address</th>
                <th>Category</th>
                <th>Network</th>
                <th>Actions</th>
            </tr>
        '''.format(len(devices))
        
        for device in devices:
            content += '''
            <tr>
                <td><strong>{}</strong></td>
                <td>{}</td>
                <td><code>{}</code></td>
                <td>{}</td>
                <td>{}</td>
                <td>
                    <form method="post" action="/delete/{}" style="display: inline;">
                        <button type="submit" class="btn btn-danger" onclick="return confirm('Delete this device?')">Delete</button>
                    </form>
                </td>
            </tr>
            '''.format(
                html.escape(device[1] or ''),  # hostname
                html.escape(device[2] or ''),  # short_name
                html.escape(device[3] or ''),  # ip_address
                html.escape(device[4] or ''),  # category
                html.escape(device[5] or ''),  # network_name
                device[0]  # id
            )
        
        content += '</table>' + HTML_FOOTER
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(content.encode())
    
    def show_add_form(self, message=''):
        categories = ['Server', 'Network', 'Storage', 'Security', 'IoT', 'Workstation', 'Other']
        
        content = HTML_HEADER + '''
        {}
        <h2>➕ Add New Device</h2>
        <form method="post" action="/add">
            <div class="form-group">
                <label for="hostname">Hostname *</label>
                <input type="text" id="hostname" name="hostname" required>
            </div>
            <div class="form-group">
                <label for="short_name">Short Name</label>
                <input type="text" id="short_name" name="short_name">
            </div>
            <div class="form-group">
                <label for="ip_address">IP Address *</label>
                <input type="text" id="ip_address" name="ip_address" required>
            </div>
            <div class="form-group">
                <label for="category">Category</label>
                <select id="category" name="category">
        '''.format(message)
        
        for cat in categories:
            content += f'<option value="{cat}">{cat}</option>'
        
        content += '''
                </select>
            </div>
            <div class="form-group">
                <label for="network_name">Network Name</label>
                <input type="text" id="network_name" name="network_name">
            </div>
            <div class="form-group">
                <label for="hypervisor">Hypervisor</label>
                <input type="text" id="hypervisor" name="hypervisor">
            </div>
            <div class="form-group">
                <label for="notes">Notes</label>
                <textarea id="notes" name="notes" rows="3"></textarea>
            </div>
            <button type="submit" class="btn">Add Device</button>
            <a href="/devices" class="btn" style="background: #6c757d;">Cancel</a>
        </form>
        ''' + HTML_FOOTER
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.end_headers()
        self.wfile.write(content.encode())
    
    def add_device(self):
        content_length = int(self.headers['Content-Length'])
        post_data = self.rfile.read(content_length).decode('utf-8')
        fields = urllib.parse.parse_qs(post_data)
        
        try:
            hostname = fields.get('hostname', [''])[0]
            short_name = fields.get('short_name', [''])[0]
            ip_address = fields.get('ip_address', [''])[0]
            category = fields.get('category', ['Other'])[0]
            network_name = fields.get('network_name', [''])[0]
            hypervisor = fields.get('hypervisor', [''])[0]
            notes = fields.get('notes', [''])[0]
            
            if hostname and ip_address:
                self.db.add_device(hostname, short_name, ip_address, category, network_name, hypervisor, notes)
                message = '<div class="alert alert-success">✅ Device added successfully!</div>'
            else:
                message = '<div class="alert alert-error">❌ Hostname and IP address are required!</div>'
        except Exception as e:
            message = f'<div class="alert alert-error">❌ Error: {str(e)}</div>'
        
        self.show_add_form(message)
    
    def delete_device(self, device_id):
        try:
            self.db.delete_device(int(device_id))
        except:
            pass
        
        self.send_response(302)
        self.send_header('Location', '/devices')
        self.end_headers()
    
    def export_csv(self):
        devices = self.db.get_devices()
        
        csv_content = 'Hostname,Short Name,IP Address,Category,Network Name,Hypervisor,Notes,Created At\n'
        
        for device in devices:
            csv_content += f'"{device[1]}","{device[2] or ""}","{device[3]}","{device[4]}","{device[5] or ""}","{device[6] or ""}","{device[7] or ""}","{device[8]}"\n'
        
        self.send_response(200)
        self.send_header('Content-type', 'text/csv')
        self.send_header('Content-Disposition', 'attachment; filename="homelab_devices.csv"')
        self.end_headers()
        self.wfile.write(csv_content.encode())

if __name__ == "__main__":
    print("🚀 Starting Homelab Device Tracker...")
    print(f"🌐 Server running at: http://localhost:{PORT}")
    print("📊 Database: homelab_simple.db")
    print("🛑 Press Ctrl+C to stop")
    print()
    
    with socketserver.TCPServer(("", PORT), HomelabHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n👋 Shutting down server...")
            httpd.shutdown()