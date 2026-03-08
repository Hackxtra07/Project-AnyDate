"""
Database manager for Calendar Notes & Analytics application using MongoDB Atlas
"""

import pymongo
from pymongo import MongoClient
from bson import ObjectId
from typing import Optional, List, Dict, Any
from datetime import datetime
import os

class DatabaseManager:
    """Manage database operations for the application using MongoDB"""
    
    def __init__(self, connection_string: str = "mongodb+srv://manankamboj66_db_user:HeZJf1a7BKEQq3IF@globaldb.jmzxyvp.mongodb.net/?appName=GlobalDB"):
        self.client = MongoClient(connection_string)
        self.db = self.client['calendar_notes']
        self.checkbox_types = self.db['checkbox_types']
        self.days = self.db['days']
        self.init_database()
    
    def init_database(self):
        """Initialize database and indexes"""
        try:
            # Create essential indexes
            self.days.create_index("date", unique=True)
            
            # Seed default checkbox types if none exist
            if self.checkbox_types.count_documents({}) == 0:
                defaults = [
                    {"name": "Exercise", "color": "#4CAF50", "category": "Health"},
                    {"name": "Reading", "color": "#2196F3", "category": "Personal"},
                    {"name": "Coding", "color": "#9C27B0", "category": "Work"},
                    {"name": "Meditation", "color": "#FF9800", "category": "Health"}
                ]
                for d in defaults:
                    self.add_checkbox_type(d['name'], d['color'], d['category'])
        except Exception as e:
            print(f"Database initialization error: {e}")
    
    def add_checkbox_type(self, name: str, color: str = "#007ACC", category: str = "General"):
        """Add a new checkbox type"""
        self.checkbox_types.insert_one({
            "name": name,
            "color": color,
            "category": category,
            "created_at": datetime.now()
        })
    
    def get_checkbox_types(self) -> List[Dict[str, Any]]:
        """Get all checkbox types"""
        results = list(self.checkbox_types.find())
        for r in results:
            r['id'] = str(r['_id'])
        return results
    
    def get_day_data(self, date: str) -> Dict[str, Any]:
        """Get all data for a specific day"""
        day_doc = self.days.find_one({"date": date})
        
        # Get all checkbox types for joining
        types_list = self.get_checkbox_types()
        types_map = {t['id']: t for t in types_list}
        
        day_data = None
        checkboxes = []
        
        if day_doc:
            day_data = {
                'id': str(day_doc['_id']),
                'date': day_doc['date'],
                'notes': day_doc.get('notes', ''),
                'created_at': day_doc.get('created_at'),
                'updated_at': day_doc.get('updated_at')
            }
            
            raw_checkboxes = day_doc.get('checkboxes', [])
            for cb in raw_checkboxes:
                tid = cb.get('checkbox_type_id')
                if tid in types_map:
                    cb['name'] = types_map[tid]['name']
                    cb['color'] = types_map[tid]['color']
                checkboxes.append(cb)
        
        return {'day_data': day_data, 'checkboxes': checkboxes}
    
    def save_day_data(self, date: str, notes: str, checkboxes_data: List[Dict[str, Any]]):
        """Save day data and checkboxes"""
        # checkboxes_data is expected to be a list of dicts with checkbox_type_id
        
        update_doc = {
            "notes": notes,
            "checkboxes": checkboxes_data,
            "updated_at": datetime.now()
        }
        
        self.days.update_one(
            {"date": date},
            {
                "$set": update_doc,
                "$setOnInsert": {"created_at": datetime.now()}
            },
            upsert=True
        )
    
    def get_analytics_data(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """Get analytics data for a date range"""
        query = {"date": {"$gte": start_date, "$lte": end_date}}
        days_in_range = list(self.days.find(query))
        
        # Most checked items
        activity_counts = {}
        missed_counts = {}
        
        for day in days_in_range:
            for cb in day.get('checkboxes', []):
                tid = cb.get('checkbox_type_id')
                name = "Unknown"
                # Find name from type collection or embedded
                # In our save_day_data we don't embed name, but we can look it up
                # Actually, let's look up once for all
                if tid not in activity_counts:
                    type_doc = self.checkbox_types.find_one({"_id": ObjectId(tid)})
                    name = type_doc['name'] if type_doc else "Unknown"
                    activity_counts[tid] = {"name": name, "count": 0}
                    missed_counts[tid] = {"name": name, "count": 0}
                
                if cb.get('checked'):
                    activity_counts[tid]["count"] += 1
                else:
                    missed_counts[tid]["count"] += 1
        
        most_checked = sorted(activity_counts.values(), key=lambda x: x['count'], reverse=True)
        least_checked = sorted(missed_counts.values(), key=lambda x: x['count'], reverse=True)
        
        # Daily completion rates
        daily_data = []
        for day in days_in_range:
            checkboxes = day.get('checkboxes', [])
            total = len(checkboxes)
            completed = sum(1 for cb in checkboxes if cb.get('checked'))
            
            daily_data.append({
                'date': day['date'],
                'total': total if total > 0 else 1,
                'completed': completed,
                'completion_rate': completed / total if total > 0 else 0
            })
        
        # Sort daily data by date
        daily_data.sort(key=lambda x: x['date'])
        
        return {
            'most_checked': most_checked,
            'least_checked': least_checked,
            'daily_completion': daily_data
        }
