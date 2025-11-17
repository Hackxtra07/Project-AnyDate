"""Data models for Calendar Notes & Analytics"""

from dataclasses import dataclass, field
from datetime import datetime, date, time, timedelta
from typing import List, Dict, Any, Optional, Union
from enum import Enum
import json
import re
from collections import defaultdict

class ActivityCategory(Enum):
    """Enum for activity categories"""
    GENERAL = "General"
    SPORTS = "Sports"
    WORK = "Work"
    HEALTH = "Health"
    PERSONAL = "Personal"
    OTHER = "Other"

class TimePeriod(Enum):
    """Enum for time periods in analytics"""
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    QUARTERLY = "quarterly"
    YEARLY = "yearly"

class CompletionStatus(Enum):
    """Enum for completion status"""
    COMPLETED = "completed"
    MISSED = "missed"
    PARTIAL = "partial"
    NOT_SET = "not_set"

@dataclass
class ActivityType:
    """Model for activity type definition"""
    id: Optional[int] = None
    name: str = ""
    color: str = "#007ACC"
    category: ActivityCategory = ActivityCategory.GENERAL
    description: str = ""
    target_duration: Optional[int] = None  # in minutes
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database storage"""
        return {
            'id': self.id,
            'name': self.name,
            'color': self.color,
            'category': self.category.value,
            'description': self.description,
            'target_duration': self.target_duration,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ActivityType':
        """Create from dictionary"""
        return cls(
            id=data.get('id'),
            name=data.get('name', ''),
            color=data.get('color', '#007ACC'),
            category=ActivityCategory(data.get('category', 'General')),
            description=data.get('description', ''),
            target_duration=data.get('target_duration'),
            created_at=datetime.fromisoformat(data['created_at']) if 'created_at' in data else None,
            updated_at=datetime.fromisoformat(data['updated_at']) if 'updated_at' in data else None
        )

@dataclass
class DailyActivity:
    """Model for daily activity entry"""
    id: Optional[int] = None
    date_str: str = field(default_factory=lambda: date.today().isoformat())
    activity_type_id: int = 0
    checked: bool = False
    notes: str = ""
    activity_time: Optional[time] = None
    duration: Optional[int] = None  # in minutes
    completion_status: CompletionStatus = CompletionStatus.NOT_SET
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database storage"""
        return {
            'id': self.id,
            'date': self.date_str,
            'activity_type_id': self.activity_type_id,
            'checked': self.checked,
            'notes': self.notes,
            'activity_time': self.activity_time.isoformat() if self.activity_time else None,
            'duration': self.duration,
            'completion_status': self.completion_status.value,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DailyActivity':
        """Create from dictionary"""
        activity_time = None
        if data.get('activity_time'):
            try:
                activity_time = time.fromisoformat(data['activity_time'])
            except ValueError:
                pass
        
        return cls(
            id=data.get('id'),
            date_str=data.get('date', ''),
            activity_type_id=data.get('activity_type_id', 0),
            checked=data.get('checked', False),
            notes=data.get('notes', ''),
            activity_time=activity_time,
            duration=data.get('duration'),
            completion_status=CompletionStatus(data.get('completion_status', 'not_set')),
            created_at=datetime.fromisoformat(data['created_at']) if 'created_at' in data else None,
            updated_at=datetime.fromisoformat(data['updated_at']) if 'updated_at' in data else None
        )

@dataclass
class DayEntry:
    """Model for complete day entry with activities and notes"""
    date_str: str = field(default_factory=lambda: date.today().isoformat())
    notes: str = ""
    activities: List[DailyActivity] = field(default_factory=list)
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for database storage"""
        return {
            'date': self.date_str,
            'notes': self.notes,
            'activities': [activity.to_dict() for activity in self.activities],
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DayEntry':
        """Create from dictionary"""
        return cls(
            date_str=data.get('date', ''),
            notes=data.get('notes', ''),
            activities=[DailyActivity.from_dict(act) for act in data.get('activities', [])],
            created_at=datetime.fromisoformat(data['created_at']) if 'created_at' in data else None,
            updated_at=datetime.fromisoformat(data['updated_at']) if 'updated_at' in data else None
        )
    
    def get_completion_rate(self) -> float:
        """Calculate completion rate for the day"""
        if not self.activities:
            return 0.0
        
        completed = sum(1 for activity in self.activities if activity.checked)
        return completed / len(self.activities)
    
    def get_total_duration(self) -> int:
        """Calculate total activity duration for the day"""
        return sum(activity.duration or 0 for activity in self.activities if activity.checked)
    
    def get_activities_by_category(self, category: ActivityCategory) -> List[DailyActivity]:
        """Get activities filtered by category"""
        # Note: This would need activity type information to be fully functional
        return [activity for activity in self.activities if activity.checked]

@dataclass
class AnalyticsTimeRange:
    """Model for analytics time range"""
    start_date: date
    end_date: date
    period: TimePeriod = TimePeriod.DAILY
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat(),
            'period': self.period.value
        }

@dataclass
class ActivityStats:
    """Model for activity statistics"""
    activity_type: ActivityType
    total_occurrences: int = 0
    completed_count: int = 0
    missed_count: int = 0
    completion_rate: float = 0.0
    average_duration: float = 0.0
    total_duration: int = 0
    best_streak: int = 0
    current_streak: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'activity_type': self.activity_type.to_dict(),
            'total_occurrences': self.total_occurrences,
            'completed_count': self.completed_count,
            'missed_count': self.missed_count,
            'completion_rate': self.completion_rate,
            'average_duration': self.average_duration,
            'total_duration': self.total_duration,
            'best_streak': self.best_streak,
            'current_streak': self.current_streak
        }

@dataclass
class DailyStats:
    """Model for daily statistics"""
    date: date
    total_activities: int = 0
    completed_activities: int = 0
    completion_rate: float = 0.0
    total_duration: int = 0
    notes_length: int = 0
    productivity_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'date': self.date.isoformat(),
            'total_activities': self.total_activities,
            'completed_activities': self.completed_activities,
            'completion_rate': self.completion_rate,
            'total_duration': self.total_duration,
            'notes_length': self.notes_length,
            'productivity_score': self.productivity_score
        }

@dataclass
class WeeklyStats:
    """Model for weekly statistics"""
    week_number: int
    year: int
    start_date: date
    end_date: date
    total_activities: int = 0
    completed_activities: int = 0
    average_completion_rate: float = 0.0
    total_duration: int = 0
    most_productive_day: Optional[date] = None
    least_productive_day: Optional[date] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'week_number': self.week_number,
            'year': self.year,
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat(),
            'total_activities': self.total_activities,
            'completed_activities': self.completed_activities,
            'average_completion_rate': self.average_completion_rate,
            'total_duration': self.total_duration,
            'most_productive_day': self.most_productive_day.isoformat() if self.most_productive_day else None,
            'least_productive_day': self.least_productive_day.isoformat() if self.least_productive_day else None
        }

@dataclass
class MonthlyStats:
    """Model for monthly statistics"""
    month: int
    year: int
    total_activities: int = 0
    completed_activities: int = 0
    average_completion_rate: float = 0.0
    total_duration: int = 0
    best_week: Optional[int] = None
    worst_week: Optional[int] = None
    streak_days: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'month': self.month,
            'year': self.year,
            'total_activities': self.total_activities,
            'completed_activities': self.completed_activities,
            'average_completion_rate': self.average_completion_rate,
            'total_duration': self.total_duration,
            'best_week': self.best_week,
            'worst_week': self.worst_week,
            'streak_days': self.streak_days
        }

@dataclass
class AnalyticsResult:
    """Model for comprehensive analytics results"""
    time_range: AnalyticsTimeRange
    activity_stats: List[ActivityStats]
    daily_stats: List[DailyStats]
    weekly_stats: List[WeeklyStats]
    monthly_stats: List[MonthlyStats]
    overall_completion_rate: float = 0.0
    total_tracked_days: int = 0
    current_streak: int = 0
    best_streak: int = 0
    most_productive_day: Optional[date] = None
    least_productive_day: Optional[date] = None
    most_frequent_activity: Optional[ActivityType] = None
    least_frequent_activity: Optional[ActivityType] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'time_range': self.time_range.to_dict(),
            'activity_stats': [stat.to_dict() for stat in self.activity_stats],
            'daily_stats': [stat.to_dict() for stat in self.daily_stats],
            'weekly_stats': [stat.to_dict() for stat in self.weekly_stats],
            'monthly_stats': [stat.to_dict() for stat in self.monthly_stats],
            'overall_completion_rate': self.overall_completion_rate,
            'total_tracked_days': self.total_tracked_days,
            'current_streak': self.current_streak,
            'best_streak': self.best_streak,
            'most_productive_day': self.most_productive_day.isoformat() if self.most_productive_day else None,
            'least_productive_day': self.least_productive_day.isoformat() if self.least_productive_day else None,
            'most_frequent_activity': self.most_frequent_activity.to_dict() if self.most_frequent_activity else None,
            'least_frequent_activity': self.least_frequent_activity.to_dict() if self.least_frequent_activity else None
        }

@dataclass
class ChartData:
    """Model for chart data"""
    labels: List[str]
    values: List[float]
    colors: List[str] = field(default_factory=list)
    categories: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'labels': self.labels,
            'values': self.values,
            'colors': self.colors,
            'categories': self.categories
        }

@dataclass
class ExportConfig:
    """Model for export configuration"""
    format: str = "csv"  # csv, json, excel
    include_daily_data: bool = True
    include_activity_data: bool = True
    include_analytics: bool = True
    date_range: Optional[AnalyticsTimeRange] = None
    file_path: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'format': self.format,
            'include_daily_data': self.include_daily_data,
            'include_activity_data': self.include_activity_data,
            'include_analytics': self.include_analytics,
            'date_range': self.date_range.to_dict() if self.date_range else None,
            'file_path': self.file_path
        }

@dataclass
class AppSettings:
    """Model for application settings"""
    theme: str = "dark"
    default_view: str = "calendar"
    auto_save: bool = True
    reminder_enabled: bool = False
    reminder_time: str = "20:00"
    week_start: str = "monday"  # monday or sunday
    time_format: str = "24h"  # 24h or 12h
    default_activity_color: str = "#007ACC"
    backup_enabled: bool = False
    backup_path: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'theme': self.theme,
            'default_view': self.default_view,
            'auto_save': self.auto_save,
            'reminder_enabled': self.reminder_enabled,
            'reminder_time': self.reminder_time,
            'week_start': self.week_start,
            'time_format': self.time_format,
            'default_activity_color': self.default_activity_color,
            'backup_enabled': self.backup_enabled,
            'backup_path': self.backup_path
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AppSettings':
        """Create from dictionary"""
        return cls(
            theme=data.get('theme', 'dark'),
            default_view=data.get('default_view', 'calendar'),
            auto_save=data.get('auto_save', True),
            reminder_enabled=data.get('reminder_enabled', False),
            reminder_time=data.get('reminder_time', '20:00'),
            week_start=data.get('week_start', 'monday'),
            time_format=data.get('time_format', '24h'),
            default_activity_color=data.get('default_activity_color', '#007ACC'),
            backup_enabled=data.get('backup_enabled', False),
            backup_path=data.get('backup_path', '')
        )

@dataclass
class Notification:
    """Model for application notifications"""
    id: str
    title: str
    message: str
    type: str = "info"  # info, warning, error, success
    timestamp: datetime = field(default_factory=datetime.now)
    read: bool = False
    action: Optional[str] = None
    data: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'title': self.title,
            'message': self.message,
            'type': self.type,
            'timestamp': self.timestamp.isoformat(),
            'read': self.read,
            'action': self.action,
            'data': self.data
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Notification':
        """Create from dictionary"""
        return cls(
            id=data.get('id', ''),
            title=data.get('title', ''),
            message=data.get('message', ''),
            type=data.get('type', 'info'),
            timestamp=datetime.fromisoformat(data['timestamp']) if 'timestamp' in data else datetime.now(),
            read=data.get('read', False),
            action=data.get('action'),
            data=data.get('data')
        )

class DataValidator:
    """Utility class for data validation"""
    
    @staticmethod
    def validate_activity_type(data: Dict[str, Any]) -> List[str]:
        """Validate activity type data"""
        errors = []
        
        if not data.get('name') or not data['name'].strip():
            errors.append("Activity name is required")
        
        if len(data.get('name', '').strip()) > 50:
            errors.append("Activity name must be less than 50 characters")
        
        if not DataValidator.is_valid_color(data.get('color', '')):
            errors.append("Invalid color format")
        
        return errors
    
    @staticmethod
    def validate_daily_activity(data: Dict[str, Any]) -> List[str]:
        """Validate daily activity data"""
        errors = []
        
        if not data.get('date'):
            errors.append("Date is required")
        
        if not data.get('activity_type_id'):
            errors.append("Activity type ID is required")
        
        if data.get('activity_time'):
            if not DataValidator.is_valid_time(data['activity_time']):
                errors.append("Invalid time format")
        
        if data.get('duration') is not None:
            if data['duration'] < 0 or data['duration'] > 1440:  # 24 hours in minutes
                errors.append("Duration must be between 0 and 1440 minutes")
        
        return errors
    
    @staticmethod
    def is_valid_color(color: str) -> bool:
        """Check if color is valid hex format"""
        import re
        pattern = r'^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$'
        return bool(re.match(pattern, color))
    
    @staticmethod
    def is_valid_time(time_str: str) -> bool:
        """Check if time string is valid"""
        import re
        pattern = r'^([0-1]?[0-9]|2[0-3]):[0-5][0-9]$'
        return bool(re.match(pattern, time_str))
    
    @staticmethod
    def is_valid_date(date_str: str) -> bool:
        """Check if date string is valid ISO format"""
        try:
            date.fromisoformat(date_str)
            return True
        except ValueError:
            return False

class DataTransformer:
    """Utility class for data transformation"""
    
    @staticmethod
    def prepare_chart_data(activity_stats: List[ActivityStats], chart_type: str) -> ChartData:
        """Prepare chart data from activity statistics"""
        if chart_type == "activity_frequency":
            return DataTransformer._prepare_activity_frequency_data(activity_stats)
        elif chart_type == "completion_rates":
            return DataTransformer._prepare_completion_rates_data(activity_stats)
        elif chart_type == "category_distribution":
            return DataTransformer._prepare_category_distribution_data(activity_stats)
        else:
            return ChartData(labels=[], values=[])
    
    @staticmethod
    def _prepare_activity_frequency_data(activity_stats: List[ActivityStats]) -> ChartData:
        """Prepare activity frequency chart data"""
        sorted_stats = sorted(activity_stats, key=lambda x: x.completed_count, reverse=True)[:10]
        
        labels = [stat.activity_type.name for stat in sorted_stats]
        values = [float(stat.completed_count) for stat in sorted_stats]
        colors = [stat.activity_type.color for stat in sorted_stats]
        
        return ChartData(labels=labels, values=values, colors=colors)
    
    @staticmethod
    def _prepare_completion_rates_data(activity_stats: List[ActivityStats]) -> ChartData:
        """Prepare completion rates chart data"""
        filtered_stats = [stat for stat in activity_stats if stat.total_occurrences > 0]
        sorted_stats = sorted(filtered_stats, key=lambda x: x.completion_rate, reverse=True)[:8]
        
        labels = [stat.activity_type.name for stat in sorted_stats]
        values = [stat.completion_rate * 100 for stat in sorted_stats]  # Convert to percentage
        colors = [stat.activity_type.color for stat in sorted_stats]
        
        return ChartData(labels=labels, values=values, colors=colors)
    
    @staticmethod
    def _prepare_category_distribution_data(activity_stats: List[ActivityStats]) -> ChartData:
        """Prepare category distribution chart data"""
        category_data = defaultdict(int)
        
        for stat in activity_stats:
            category = stat.activity_type.category.value
            category_data[category] += stat.completed_count
        
        labels = list(category_data.keys())
        values = [float(v) for v in category_data.values()]
        
        return ChartData(labels=labels, values=values)
    
    @staticmethod
    def calculate_productivity_score(daily_stats: DailyStats) -> float:
        """Calculate productivity score based on daily stats"""
        score = (daily_stats.completion_rate * 0.7) + (min(daily_stats.total_duration / 480, 1) * 0.3) * 100
        return min(100, max(0, score))
        """Calculate productivity score for a day"""
        base_score = daily_stats.completion_rate * 0.7  # 70% weight for completion
        
        # Add duration bonus (up to 20% of score)
        duration_bonus = min(daily_stats.total_duration / 480, 0.2)  # 8 hours = 480 minutes
        
        # Add notes bonus (up to 10% of score)
        notes_bonus = min(daily_stats.notes_length / 500, 0.1)  # 500 characters max
        
        return (base_score + duration_bonus + notes_bonus) * 100

class ModelFactory:
    """Factory class for creating model instances"""
    
    @staticmethod
    def create_activity_type(name: str, category: ActivityCategory = ActivityCategory.GENERAL, 
                           color: str = "#007ACC") -> ActivityType:
        """Create a new activity type"""
        return ActivityType(
            name=name,
            color=color,
            category=category,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    
    @staticmethod
    def create_daily_activity(date_str: str, activity_type_id: int, checked: bool = False,
                            notes: str = "", activity_time: Optional[time] = None) -> DailyActivity:
        """Create a new daily activity"""
        return DailyActivity(
            date_str=date_str,
            activity_type_id=activity_type_id,
            checked=checked,
            notes=notes,
            activity_time=activity_time,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    
    @staticmethod
    def create_day_entry(date_str: str, notes: str = "") -> DayEntry:
        """Create a new day entry"""
        return DayEntry(
            date_str=date_str,
            notes=notes,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    
    @staticmethod
    def create_analytics_time_range(days: int = 30) -> AnalyticsTimeRange:
        """Create analytics time range for last N days"""
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        return AnalyticsTimeRange(start_date=start_date, end_date=end_date)

# Export all models for easy import
__all__ = [
    'ActivityCategory',
    'TimePeriod',
    'CompletionStatus',
    'ActivityType',
    'DailyActivity',
    'DayEntry',
    'AnalyticsTimeRange',
    'ActivityStats',
    'DailyStats',
    'WeeklyStats',
    'MonthlyStats',
    'AnalyticsResult',
    'ChartData',
    'ExportConfig',
    'AppSettings',
    'Notification',
    'DataValidator',
    'DataTransformer',
    'ModelFactory'
]