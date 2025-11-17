import tkinter as tk
from tkinter import messagebox
from datetime import datetime, date, timedelta
import re
from typing import Union, List, Dict, Any, Optional

class Helpers:
    """Utility helper functions for the calendar application"""
    
    @staticmethod
    def validate_date(date_string: str) -> bool:
        """
        Validate date string in YYYY-MM-DD format
        
        Args:
            date_string: Date string to validate
            
        Returns:
            bool: True if valid, False otherwise
        """
        try:
            datetime.strptime(date_string, '%Y-%m-%d')
            return True
        except ValueError:
            return False
    
    @staticmethod
    def format_date_display(date_obj: Union[date, datetime, str]) -> str:
        """
        Format date for display
        
        Args:
            date_obj: Date object or string
            
        Returns:
            str: Formatted date string
        """
        if isinstance(date_obj, str):
            try:
                date_obj = datetime.strptime(date_obj, '%Y-%m-%d')
            except ValueError:
                return date_obj
        
        return date_obj.strftime('%A, %B %d, %Y')
    
    @staticmethod
    def format_date_short(date_obj: Union[date, datetime, str]) -> str:
        """
        Format date in short format
        
        Args:
            date_obj: Date object or string
            
        Returns:
            str: Short formatted date string
        """
        if isinstance(date_obj, str):
            try:
                date_obj = datetime.strptime(date_obj, '%Y-%m-%d')
            except ValueError:
                return date_obj
        
        return date_obj.strftime('%b %d, %Y')
    
    @staticmethod
    def get_date_range(days_back: int = 30) -> tuple:
        """
        Get date range for analytics
        
        Args:
            days_back: Number of days to go back from today
            
        Returns:
            tuple: (start_date, end_date) as strings
        """
        end_date = date.today()
        start_date = end_date - timedelta(days=days_back)
        return start_date.strftime('%Y-%m-%d'), end_date.strftime('%Y-%m-%d')
    
    @staticmethod
    def calculate_completion_stats(activities_data: List[Dict]) -> Dict[str, Any]:
        """
        Calculate completion statistics for activities
        
        Args:
            activities_data: List of activity dictionaries
            
        Returns:
            dict: Completion statistics
        """
        if not activities_data:
            return {
                'total': 0,
                'completed': 0,
                'completion_rate': 0,
                'missed': 0
            }
        
        total = len(activities_data)
        completed = sum(1 for activity in activities_data if activity.get('checked', False))
        missed = total - completed
        completion_rate = (completed / total) * 100 if total > 0 else 0
        
        return {
            'total': total,
            'completed': completed,
            'completion_rate': completion_rate,
            'missed': missed
        }
    
    @staticmethod
    def safe_get(data: Dict, key: str, default: Any = None) -> Any:
        """
        Safely get value from dictionary with default
        
        Args:
            data: Dictionary to get value from
            key: Key to retrieve
            default: Default value if key doesn't exist
            
        Returns:
            Any: Value or default
        """
        return data.get(key, default)
    
    @staticmethod
    def validate_time(time_string: str) -> bool:
        """
        Validate time string in HH:MM format
        
        Args:
            time_string: Time string to validate
            
        Returns:
            bool: True if valid, False otherwise
        """
        pattern = r'^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$'
        return bool(re.match(pattern, time_string))
    
    @staticmethod
    def format_time_display(time_string: str) -> str:
        """
        Format time for display (convert to 12-hour format)
        
        Args:
            time_string: Time in HH:MM format
            
        Returns:
            str: Formatted time string
        """
        if not time_string:
            return "Not set"
        
        try:
            time_obj = datetime.strptime(time_string, '%H:%M')
            return time_obj.strftime('%I:%M %p')
        except ValueError:
            return time_string
    
    @staticmethod
    def get_week_dates(target_date: Optional[Union[date, datetime, str]] = None) -> List[date]:
        """
        Get all dates in the week of the target date
        
        Args:
            target_date: Target date (defaults to today)
            
        Returns:
            list: List of dates in the week
        """
        if target_date is None:
            target_date = date.today()
        elif isinstance(target_date, str):
            target_date = datetime.strptime(target_date, '%Y-%m-%d').date()
        
        # Find Monday of the week
        start_date = target_date - timedelta(days=target_date.weekday())
        
        # Generate all dates in the week
        week_dates = [start_date + timedelta(days=i) for i in range(7)]
        return week_dates
    
    @staticmethod
    def get_month_dates(target_date: Optional[Union[date, datetime, str]] = None) -> List[date]:
        """
        Get all dates in the month of the target date
        
        Args:
            target_date: Target date (defaults to today)
            
        Returns:
            list: List of dates in the month
        """
        if target_date is None:
            target_date = date.today()
        elif isinstance(target_date, str):
            target_date = datetime.strptime(target_date, '%Y-%m-%d').date()
        
        year = target_date.year
        month = target_date.month
        
        # Get first and last day of month
        first_day = date(year, month, 1)
        if month == 12:
            last_day = date(year + 1, 1, 1) - timedelta(days=1)
        else:
            last_day = date(year, month + 1, 1) - timedelta(days=1)
        
        # Generate all dates in the month
        current_date = first_day
        month_dates = []
        while current_date <= last_day:
            month_dates.append(current_date)
            current_date += timedelta(days=1)
        
        return month_dates
    
    @staticmethod
    def calculate_streak(completion_data: List[Dict]) -> int:
        """
        Calculate current streak of completed days
        
        Args:
            completion_data: List of daily completion data
            
        Returns:
            int: Current streak in days
        """
        if not completion_data:
            return 0
        
        # Sort by date and check consecutive completed days from today
        sorted_data = sorted(completion_data, key=lambda x: x['date'], reverse=True)
        
        streak = 0
        today = date.today().strftime('%Y-%m-%d')
        
        for day in sorted_data:
            if day['date'] > today:
                continue  # Skip future dates
            
            if day['completion_rate'] >= 0.8:  # 80% completion threshold
                streak += 1
            else:
                break
        
        return streak
    
    @staticmethod
    def export_to_csv(data: List[Dict], filename: str) -> bool:
        """
        Export data to CSV file
        
        Args:
            data: Data to export
            filename: Output filename
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            import csv
            
            if not data:
                return False
            
            with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                fieldnames = data[0].keys()
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                writer.writeheader()
                for row in data:
                    writer.writerow(row)
            
            return True
        except Exception as e:
            print(f"Export error: {e}")
            return False
    
    @staticmethod
    def show_error(message: str, parent: Optional[tk.Tk] = None):
        """
        Show error message dialog
        
        Args:
            message: Error message to display
            parent: Parent window
        """
        if parent:
            messagebox.showerror("Error", message, parent=parent)
        else:
            messagebox.showerror("Error", message)
    
    @staticmethod
    def show_info(message: str, parent: Optional[tk.Tk] = None):
        """
        Show info message dialog
        
        Args:
            message: Info message to display
            parent: Parent window
        """
        if parent:
            messagebox.showinfo("Information", message, parent=parent)
        else:
            messagebox.showinfo("Information", message)
    
    @staticmethod
    def show_warning(message: str, parent: Optional[tk.Tk] = None):
        """
        Show warning message dialog
        
        Args:
            message: Warning message to display
            parent: Parent window
        """
        if parent:
            messagebox.showwarning("Warning", message, parent=parent)
        else:
            messagebox.showwarning("Warning", message)
    
    @staticmethod
    def ask_confirm(message: str, parent: Optional[tk.Tk] = None) -> bool:
        """
        Ask for confirmation
        
        Args:
            message: Confirmation message
            parent: Parent window
            
        Returns:
            bool: True if confirmed, False otherwise
        """
        if parent:
            return messagebox.askyesno("Confirm", message, parent=parent)
        else:
            return messagebox.askyesno("Confirm", message)

class ColorManager:
    """Manage colors for the application"""
    
    # Modern dark theme colors
    COLORS = {
        'bg': '#2b2b2b',
        'fg': '#ffffff',
        'accent': '#007ACC',
        'secondary': '#353535',
        'tertiary': '#404040',
        'success': '#388e3c',
        'danger': '#d32f2f',
        'warning': '#f57c00',
        'info': '#0288d1',
        'grid': '#555555',
        'text_secondary': '#cccccc'
    }
    
    # Activity category colors
    CATEGORY_COLORS = {
        'General': '#007ACC',
        'Sports': '#4CAF50',
        'Work': '#FF9800',
        'Health': '#E91E63',
        'Personal': '#9C27B0',
        'Other': '#607D8B'
    }
    
    @classmethod
    def get_category_color(cls, category: str) -> str:
        """
        Get color for activity category
        
        Args:
            category: Activity category
            
        Returns:
            str: Hex color code
        """
        return cls.CATEGORY_COLORS.get(category, cls.COLORS['accent'])
    
    @classmethod
    def get_completion_color(cls, rate: float) -> str:
        """
        Get color based on completion rate
        
        Args:
            rate: Completion rate (0-1)
            
        Returns:
            str: Hex color code
        """
        if rate >= 0.8:
            return cls.COLORS['success']
        elif rate >= 0.6:
            return '#FFC107'  # Amber
        elif rate >= 0.4:
            return cls.COLORS['warning']
        else:
            return cls.COLORS['danger']
    
    @classmethod
    def lighten_color(cls, color: str, factor: float = 0.2) -> str:
        """
        Lighten a hex color
        
        Args:
            color: Hex color code
            factor: Lightening factor (0-1)
            
        Returns:
            str: Lightened hex color
        """
        try:
            # Remove # if present
            color = color.lstrip('#')
            
            # Convert to RGB
            r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)
            
            # Lighten
            r = min(255, int(r + (255 - r) * factor))
            g = min(255, int(g + (255 - g) * factor))
            b = min(255, int(b + (255 - b) * factor))
            
            return f'#{r:02x}{g:02x}{b:02x}'
        except:
            return color
    
    @classmethod
    def darken_color(cls, color: str, factor: float = 0.2) -> str:
        """
        Darken a hex color
        
        Args:
            color: Hex color code
            factor: Darkening factor (0-1)
            
        Returns:
            str: Darkened hex color
        """
        try:
            # Remove # if present
            color = color.lstrip('#')
            
            # Convert to RGB
            r, g, b = int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)
            
            # Darken
            r = max(0, int(r * (1 - factor)))
            g = max(0, int(g * (1 - factor)))
            b = max(0, int(b * (1 - factor)))
            
            return f'#{r:02x}{g:02x}{b:02x}'
        except:
            return color

class DateUtils:
    """Date utility functions"""
    
    @staticmethod
    def get_week_number(target_date: Optional[Union[date, datetime, str]] = None) -> int:
        """
        Get ISO week number for date
        
        Args:
            target_date: Target date (defaults to today)
            
        Returns:
            int: ISO week number
        """
        if target_date is None:
            target_date = date.today()
        elif isinstance(target_date, str):
            target_date = datetime.strptime(target_date, '%Y-%m-%d').date()
        
        return target_date.isocalendar()[1]
    
    @staticmethod
    def get_quarter(target_date: Optional[Union[date, datetime, str]] = None) -> int:
        """
        Get quarter for date
        
        Args:
            target_date: Target date (defaults to today)
            
        Returns:
            int: Quarter number (1-4)
        """
        if target_date is None:
            target_date = date.today()
        elif isinstance(target_date, str):
            target_date = datetime.strptime(target_date, '%Y-%m-%d').date()
        
        return (target_date.month - 1) // 3 + 1
    
    @staticmethod
    def is_weekend(target_date: Optional[Union[date, datetime, str]] = None) -> bool:
        """
        Check if date is weekend
        
        Args:
            target_date: Target date (defaults to today)
            
        Returns:
            bool: True if weekend, False otherwise
        """
        if target_date is None:
            target_date = date.today()
        elif isinstance(target_date, str):
            target_date = datetime.strptime(target_date, '%Y-%m-%d').date()
        
        return target_date.weekday() >= 5  # 5=Saturday, 6=Sunday
    
    @staticmethod
    def get_month_name(month_number: int) -> str:
        """
        Get month name from month number
        
        Args:
            month_number: Month number (1-12)
            
        Returns:
            str: Month name
        """
        months = [
            'January', 'February', 'March', 'April', 'May', 'June',
            'July', 'August', 'September', 'October', 'November', 'December'
        ]
        return months[month_number - 1] if 1 <= month_number <= 12 else 'Unknown'