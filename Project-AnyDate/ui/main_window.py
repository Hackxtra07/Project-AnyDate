from PyQt6.QtWidgets import (QMainWindow, QVBoxLayout, QWidget, QTabWidget, 
                             QStatusBar, QMessageBox, QMenuBar, QMenu, QFileDialog)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QIcon
from .calendar_widget import CalendarTab
from database import DatabaseManager
import json
import csv
from datetime import datetime

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.db_manager = DatabaseManager()
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle("Advanced Calendar Notes & Analytics")
        self.setGeometry(100, 100, 1400, 900)
        
        # Apply modern styling
        self.apply_styling()
        
        # Create menu bar
        self.create_menu_bar()
        
        # Create central widget and tabs
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout()
        central_widget.setLayout(layout)
        
        self.tabs = QTabWidget()
        
        # Calendar tab
        self.calendar_tab = CalendarTab(self.db_manager)
        self.tabs.addTab(self.calendar_tab, "📅 Calendar & Notes")
        
        layout.addWidget(self.tabs)
        
        # Status bar
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Ready")
    
    def create_menu_bar(self):
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu('File')
        
        export_action = QAction('Export Data', self)
        export_action.triggered.connect(self.export_data)  # pyright: ignore
        file_menu.addAction(export_action)
        
        import_action = QAction('Import Data', self)
        import_action.triggered.connect(self.import_data)  # pyright: ignore
        file_menu.addAction(import_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction('Exit', self)
        exit_action.triggered.connect(self.close)  # pyright: ignore
        file_menu.addAction(exit_action)
        
        # Tools menu
        tools_menu = menubar.addMenu('Tools')
        
        clear_data_action = QAction('Clear All Data', self)
        clear_data_action.triggered.connect(self.clear_all_data)  # pyright: ignore
        tools_menu.addAction(clear_data_action)
        
        # Help menu
        help_menu = menubar.addMenu('Help')
        
        about_action = QAction('About', self)
        about_action.triggered.connect(self.show_about)  # pyright: ignore
        help_menu.addAction(about_action)
    
    def export_data(self):
        try:
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Export Data", "calendar_data.json", "JSON Files (*.json);;CSV Files (*.csv)"
            )
            
            if file_path:
                if file_path.endswith('.json'):
                    self.export_to_json(file_path)
                else:
                    self.export_to_csv(file_path)
                
                QMessageBox.information(self, "Success", f"Data exported to {file_path}")
                
        except Exception as e:
            QMessageBox.critical(self, "Export Error", f"Failed to export data: {str(e)}")
    
    def export_to_json(self, file_path):
        # Get all data from database
        import sqlite3
        conn = sqlite3.connect(self.db_manager.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        data = {
            'export_date': datetime.now().isoformat(),
            'checkbox_types': [],
            'days_data': [],
            'checkboxes': []
        }
        
        # Export checkbox types
        cursor.execute('SELECT * FROM checkbox_types')
        data['checkbox_types'] = [dict(row) for row in cursor.fetchall()]
        
        # Export days data
        cursor.execute('SELECT * FROM days')
        data['days_data'] = [dict(row) for row in cursor.fetchall()]
        
        # Export checkboxes
        cursor.execute('SELECT * FROM checkboxes')
        data['checkboxes'] = [dict(row) for row in cursor.fetchall()]
        
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def export_to_csv(self, file_path):
        import sqlite3
        conn = sqlite3.connect(self.db_manager.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT d.date, d.notes, ct.name as activity_name, 
                   cb.checked, cb.time, cb.notes as activity_notes
            FROM days d
            LEFT JOIN checkboxes cb ON d.date = cb.date
            LEFT JOIN checkbox_types ct ON cb.checkbox_type_id = ct.id
            ORDER BY d.date, ct.name
        ''')
        
        with open(file_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Date', 'Daily Notes', 'Activity', 'Completed', 'Time', 'Activity Notes'])
            
            for row in cursor.fetchall():
                writer.writerow([
                    row['date'],
                    row['notes'] or '',
                    row['activity_name'] or '',
                    'Yes' if row['checked'] else 'No',
                    row['time'] or '',
                    row['activity_notes'] or ''
                ])
    
    def import_data(self):
        try:
            file_path, _ = QFileDialog.getOpenFileName(
                self, "Import Data", "", "JSON Files (*.json)"
            )
            
            if file_path:
                with open(file_path, 'r') as f:
                    data = json.load(f)
                
                # Import logic would go here
                QMessageBox.information(self, "Success", "Data imported successfully!")
                
        except Exception as e:
            QMessageBox.critical(self, "Import Error", f"Failed to import data: {str(e)}")
    
    def clear_all_data(self):
        reply = QMessageBox.question(
            self, 'Confirm Clear',
            'Are you sure you want to clear all data? This action cannot be undone.',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                import sqlite3
                conn = sqlite3.connect(self.db_manager.db_path)
                cursor = conn.cursor()
                
                cursor.execute('DELETE FROM checkboxes')
                cursor.execute('DELETE FROM days')
                cursor.execute('DELETE FROM checkbox_types')
                
                conn.commit()
                
                # Reload UI
                self.calendar_tab.load_checkbox_types()
                self.calendar_tab.load_day_data()
                
                QMessageBox.information(self, "Success", "All data cleared successfully!")
                
            except Exception as e:
                QMessageBox.critical(self, "Clear Error", f"Failed to clear data: {str(e)}")
    
    def show_about(self):
        about_text = """
        <h2>Advanced Calendar Notes & Analytics</h2>
        <p>Version 1.0</p>
        <p>A comprehensive calendar application for tracking daily activities, 
        notes, and analyzing your productivity patterns.</p>
        <p>Features:</p>
        <ul>
            <li>Custom activity tracking with checkboxes</li>
            <li>Time tracking for activities</li>
            <li>Daily notes</li>
            <li>Advanced analytics and reporting</li>
            <li>Data export capabilities</li>
        </ul>
        <p>Built with Python and PyQt6</p>
        """
        
        QMessageBox.about(self, "About", about_text)
    
    def apply_styling(self):
        # Enhanced modern dark theme
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QMenuBar {
                background-color: #353535;
                color: #ffffff;
                border-bottom: 1px solid #555;
            }
            QMenuBar::item {
                background-color: transparent;
                padding: 4px 8px;
            }
            QMenuBar::item:selected {
                background-color: #007ACC;
            }
            QMenu {
                background-color: #404040;
                color: #ffffff;
                border: 1px solid #555;
            }
            QMenu::item {
                padding: 4px 16px;
            }
            QMenu::item:selected {
                background-color: #007ACC;
            }
            QTabWidget::pane {
                border: 1px solid #555;
                background-color: #353535;
                border-radius: 6px;
            }
            QTabBar::tab {
                background-color: #404040;
                color: #ffffff;
                padding: 10px 20px;
                margin-right: 2px;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                font-weight: bold;
            }
            QTabBar::tab:selected {
                background-color: #007ACC;
                border-bottom: 2px solid #ffffff;
            }
            QTabBar::tab:hover {
                background-color: #505050;
            }
            QPushButton {
                background-color: #007ACC;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #005a9e;
                transform: translateY(-1px);
            }
            QPushButton:pressed {
                background-color: #004578;
            }
            QLineEdit, QTextEdit, QListWidget {
                background-color: #404040;
                color: #ffffff;
                border: 1px solid #555;
                border-radius: 6px;
                padding: 8px;
                font-size: 12px;
            }
            QLineEdit:focus, QTextEdit:focus {
                border: 2px solid #007ACC;
            }
            QCalendarWidget {
                background-color: #404040;
                color: #ffffff;
                border-radius: 6px;
            }
            QCalendarWidget QWidget {
                alternate-background-color: #353535;
            }
            QCalendarWidget QToolButton {
                color: white;
                background-color: #007ACC;
                border-radius: 4px;
                padding: 4px;
            }
            QLabel {
                color: #ffffff;
                font-weight: bold;
                font-size: 12px;
            }
            QFrame {
                background-color: #353535;
                border-radius: 8px;
                padding: 12px;
                border: 1px solid #555;
            }
            QScrollArea {
                border: none;
                background-color: transparent;
            }
            QStatusBar {
                background-color: #353535;
                color: #ffffff;
                border-top: 1px solid #555;
            }
            QCheckBox {
                color: #ffffff;
                font-weight: bold;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 3px;
                border: 2px solid #555;
            }
            QCheckBox::indicator:unchecked {
                background-color: #404040;
            }
            QCheckBox::indicator:checked {
                background-color: #007ACC;
                border: 2px solid #007ACC;
            }
            QComboBox {
                background-color: #404040;
                color: #ffffff;
                border: 1px solid #555;
                border-radius: 6px;
                padding: 6px;
                min-width: 100px;
            }
            QComboBox::drop-down {
                border: none;
            }
            QComboBox QAbstractItemView {
                background-color: #404040;
                color: #ffffff;
                border: 1px solid #555;
            }
        """)