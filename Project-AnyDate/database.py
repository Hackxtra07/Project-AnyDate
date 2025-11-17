"""
Database manager for Calendar Notes & Analytics application
"""

import sqlite3
from typing import Optional, List, Dict, Any
from datetime import datetime
import os

class DatabaseManager:
    """Manage database operations for the application"""
    
    def __init__(self, db_path: str = "calendar_notes.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Checkbox types table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS checkbox_types (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT DEFAULT 'General',
                color TEXT DEFAULT '#007ACC',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Days table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS days (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT UNIQUE NOT NULL,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Checkboxes table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS checkboxes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                day_id INTEGER NOT NULL,
                checkbox_type_id INTEGER NOT NULL,
                checked BOOLEAN DEFAULT 0,
                time TEXT,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (day_id) REFERENCES days(id),
                FOREIGN KEY (checkbox_type_id) REFERENCES checkbox_types(id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_checkbox_type(self, name: str, color: str = "#007ACC", category: str = "General"):
        """Add a new checkbox type"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO checkbox_types (name, color, category)
            VALUES (?, ?, ?)
        ''', (name, color, category))
        conn.commit()
        conn.close()
    
    def get_checkbox_types(self) -> List[Dict[str, Any]]:
        """Get all checkbox types"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM checkbox_types')
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        return results
    
    def get_day_data(self, date: str) -> Dict[str, Any]:
        """Get all data for a specific day"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Get day data
        cursor.execute('SELECT * FROM days WHERE date = ?', (date,))
        day_row = cursor.fetchone()
        day_data = dict(day_row) if day_row else None
        
        # Get checkboxes for this day
        if day_data:
            cursor.execute('''
                SELECT c.*, ct.name, ct.color
                FROM checkboxes c
                JOIN checkbox_types ct ON c.checkbox_type_id = ct.id
                WHERE c.day_id = ?
            ''', (day_data['id'],))
            checkboxes = [dict(row) for row in cursor.fetchall()]
        else:
            checkboxes = []
        
        conn.close()
        return {'day_data': day_data, 'checkboxes': checkboxes}
    
    def save_day_data(self, date: str, notes: str, checkboxes_data: List[Dict[str, Any]]):
        """Save day data and checkboxes"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get or create day
        cursor.execute('SELECT id FROM days WHERE date = ?', (date,))
        day_row = cursor.fetchone()
        
        if day_row:
            day_id = day_row[0]
            cursor.execute('UPDATE days SET notes = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?', 
                         (notes, day_id))
        else:
            cursor.execute('INSERT INTO days (date, notes) VALUES (?, ?)', (date, notes))
            day_id = cursor.lastrowid
        
        # Clear existing checkboxes for this day
        cursor.execute('DELETE FROM checkboxes WHERE day_id = ?', (day_id,))
        
        # Insert new checkboxes
        for checkbox in checkboxes_data:
            cursor.execute('''
                INSERT INTO checkboxes (day_id, checkbox_type_id, checked, time, notes)
                VALUES (?, ?, ?, ?, ?)
            ''', (
                day_id,
                checkbox['checkbox_type_id'],
                checkbox['checked'],
                checkbox['time'],
                checkbox['notes']
            ))
        
        conn.commit()
        conn.close()
    
    def get_analytics_data(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """Get analytics data for a date range"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # Most checked items
        cursor.execute('''
            SELECT ct.name, COUNT(*) as count
            FROM checkboxes c
            JOIN checkbox_types ct ON c.checkbox_type_id = ct.id
            JOIN days d ON c.day_id = d.id
            WHERE c.checked = 1 AND d.date BETWEEN ? AND ?
            GROUP BY ct.id
            ORDER BY count DESC
        ''', (start_date, end_date))
        most_checked = [dict(row) for row in cursor.fetchall()]
        
        # Least done items
        cursor.execute('''
            SELECT ct.name, COUNT(*) as count
            FROM checkboxes c
            JOIN checkbox_types ct ON c.checkbox_type_id = ct.id
            JOIN days d ON c.day_id = d.id
            WHERE c.checked = 0 AND d.date BETWEEN ? AND ?
            GROUP BY ct.id
            ORDER BY count DESC
        ''', (start_date, end_date))
        least_checked = [dict(row) for row in cursor.fetchall()]
        
        # Daily completion rates
        cursor.execute('''
            SELECT 
                d.date,
                COUNT(*) as total,
                SUM(CASE WHEN c.checked = 1 THEN 1 ELSE 0 END) as completed
            FROM days d
            LEFT JOIN checkboxes c ON d.id = c.day_id
            WHERE d.date BETWEEN ? AND ?
            GROUP BY d.date
            ORDER BY d.date
        ''', (start_date, end_date))
        
        daily_data = []
        for row in cursor.fetchall():
            total = row['total'] or 1
            completed = row['completed'] or 0
            daily_data.append({
                'date': row['date'],
                'total': total,
                'completed': completed,
                'completion_rate': completed / total if total > 0 else 0
            })
        
        conn.close()
        return {
            'most_checked': most_checked,
            'least_checked': least_checked,
            'daily_completion': daily_data
        }
