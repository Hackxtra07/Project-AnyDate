import sys
import os
from typing import TYPE_CHECKING

# Set up Qt environment variables before importing Qt
os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = ''
os.environ['QT_DEBUG_PLUGINS'] = '0'

from PyQt6.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, QHBoxLayout,
                             QWidget, QTabWidget, QCalendarWidget, QTextEdit,
                             QPushButton, QListWidget, QLineEdit, QComboBox,
                             QColorDialog, QLabel, QFrame, QCheckBox, QTimeEdit,
                             QMessageBox, QSplitter, QScrollArea, QStatusBar)
from PyQt6.QtCore import Qt, QDate, QTime, QTimer, pyqtSignal
from PyQt6.QtGui import QFont, QPalette, QColor
from hybrid_db import HybridDatabaseManager
from datetime import datetime

# Type checking only
if TYPE_CHECKING:
    pass

class CustomCheckboxWidget(QWidget):
    stateChanged = pyqtSignal(int, bool)  # type_id, checked
    
    def __init__(self, checkbox_data, parent=None):
        super().__init__(parent)
        self.checkbox_data = checkbox_data
        self.init_ui()
    
    def init_ui(self):
        layout = QHBoxLayout()
        layout.setContentsMargins(5, 2, 5, 2)
        
        self.checkbox = QCheckBox(self.checkbox_data['name'])
        self.checkbox.setChecked(bool(self.checkbox_data.get('checked', False)))
        # Use 'toggled' (bool) instead of 'stateChanged' to avoid static-analysis/type issues
        self.checkbox.toggled.connect(self.on_state_changed)  # pyright: ignore
        
        # Set color
        color = self.checkbox_data.get('color', '#007ACC')
        self.checkbox.setStyleSheet(f"QCheckBox {{ color: {color}; }}")
        
        self.time_edit = QTimeEdit()
        if self.checkbox_data.get('time'):
            time = QTime.fromString(self.checkbox_data['time'], 'hh:mm')
            self.time_edit.setTime(time)
        else:
            self.time_edit.setTime(QTime.currentTime())
        
        self.notes_edit = QLineEdit()
        self.notes_edit.setPlaceholderText("Additional notes...")
        if self.checkbox_data.get('notes'):
            self.notes_edit.setText(self.checkbox_data['notes'])
        
        layout.addWidget(self.checkbox)
        layout.addWidget(QLabel("Time:"))
        layout.addWidget(self.time_edit)
        layout.addWidget(QLabel("Notes:"))
        layout.addWidget(self.notes_edit)
        layout.addStretch()
        
        self.setLayout(layout)
    
    def on_state_changed(self, state):
        self.stateChanged.emit(self.checkbox_data['id'], bool(state))
    
    def get_data(self):
        return {
            'checkbox_type_id': self.checkbox_data['id'],
            'checked': self.checkbox.isChecked(),
            'time': self.time_edit.time().toString('hh:mm'),
            'notes': self.notes_edit.text()
        }

class CalendarTab(QWidget):
    dateSelected = pyqtSignal(str)
    
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.current_date = QDate.currentDate().toString("yyyy-MM-dd")
        self.init_ui()
    
    def init_ui(self):
        main_layout = QHBoxLayout()
        
        # Left side - Calendar and checkbox management
        left_widget = QWidget()
        left_layout = QVBoxLayout()
        
        # Calendar
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.clicked.connect(self.on_date_selected)  # pyright: ignore
        left_layout.addWidget(self.calendar)
        
        # Checkbox management
        checkbox_management_group = QFrame()
        checkbox_management_group.setFrameStyle(QFrame.Shape.StyledPanel)
        checkbox_layout = QVBoxLayout()
        
        checkbox_layout.addWidget(QLabel("Manage Checkbox Types"))
        
        # Add new checkbox type
        add_checkbox_layout = QHBoxLayout()
        self.new_checkbox_name = QLineEdit()
        self.new_checkbox_name.setPlaceholderText("New checkbox name")
        self.new_checkbox_color = QPushButton("Color")
        self.new_checkbox_color.clicked.connect(self.choose_color)  # pyright: ignore
        self.current_color = "#007ACC"
        self.add_checkbox_btn = QPushButton("Add")
        self.add_checkbox_btn.clicked.connect(self.add_checkbox_type)  # pyright: ignore
        
        add_checkbox_layout.addWidget(self.new_checkbox_name)
        add_checkbox_layout.addWidget(self.new_checkbox_color)
        add_checkbox_layout.addWidget(self.add_checkbox_btn)
        checkbox_layout.addLayout(add_checkbox_layout)
        
        # Checkbox types list
        self.checkbox_types_list = QListWidget()
        checkbox_layout.addWidget(QLabel("Available Checkbox Types:"))
        checkbox_layout.addWidget(self.checkbox_types_list)
        
        checkbox_management_group.setLayout(checkbox_layout)
        left_layout.addWidget(checkbox_management_group)
        
        left_widget.setLayout(left_layout)
        
        # Right side - Notes and checkboxes for selected date
        right_widget = QWidget()
        right_layout = QVBoxLayout()
        
        # Date header
        self.date_label = QLabel()
        self.update_date_label()
        right_layout.addWidget(self.date_label)
        
        # Notes area
        right_layout.addWidget(QLabel("Notes:"))
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Enter your notes for this day...")
        right_layout.addWidget(self.notes_edit)
        
        # Checkboxes area
        right_layout.addWidget(QLabel("Activities:"))
        
        scroll_area = QScrollArea()
        self.checkboxes_widget = QWidget()
        self.checkboxes_layout = QVBoxLayout()
        self.checkboxes_widget.setLayout(self.checkboxes_layout)
        scroll_area.setWidget(self.checkboxes_widget)
        scroll_area.setWidgetResizable(True)
        right_layout.addWidget(scroll_area)
        
        # Save button
        self.save_btn = QPushButton("Save Day")
        self.save_btn.clicked.connect(self.save_day_data)  # pyright: ignore
        right_layout.addWidget(self.save_btn)
        
        right_widget.setLayout(right_layout)
        
        # Splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([300, 500])
        
        main_layout.addWidget(splitter)
        self.setLayout(main_layout)
        
        self.load_checkbox_types()
        self.load_day_data()
    
    def choose_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.current_color = color.name()
    
    def add_checkbox_type(self):
        name = self.new_checkbox_name.text().strip()
        if name:
            self.db_manager.add_checkbox_type(name, self.current_color)
            self.load_checkbox_types()
            self.new_checkbox_name.clear()
            QMessageBox.information(self, "Success", f"Checkbox type '{name}' added!")
    
    def load_checkbox_types(self):
        self.checkbox_types_list.clear()
        types = self.db_manager.get_checkbox_types()
        for type_data in types:
            self.checkbox_types_list.addItem(f"{type_data['name']} ({type_data['category']})")
    
    def on_date_selected(self, date):
        self.current_date = date.toString("yyyy-MM-dd")
        self.update_date_label()
        self.load_day_data()
        self.dateSelected.emit(self.current_date)
    
    def update_date_label(self):
        display_date = QDate.fromString(self.current_date, "yyyy-MM-dd").toString("MMMM d, yyyy")
        self.date_label.setText(f"Selected Date: {display_date}")
    
    def load_day_data(self):
        data = self.db_manager.get_day_data(self.current_date)
        
        # Clear existing checkboxes
        for i in reversed(range(self.checkboxes_layout.count())):
            widget = self.checkboxes_layout.itemAt(i).widget()
            if widget:
                widget.deleteLater()
        
        # Load notes
        if data['day_data']:
            self.notes_edit.setText(data['day_data']['notes'])
        else:
            self.notes_edit.clear()
        
        # Load or create checkboxes
        existing_checkboxes = {cb['checkbox_type_id']: cb for cb in data['checkboxes']}
        all_types = self.db_manager.get_checkbox_types()
        
        for type_data in all_types:
            checkbox_data = existing_checkboxes.get(type_data['id'], {
                'id': type_data['id'],
                'name': type_data['name'],
                'color': type_data['color'],
                'checked': False,
                'time': '',
                'notes': ''
            })
            
            checkbox_widget = CustomCheckboxWidget(checkbox_data)
            checkbox_widget.stateChanged.connect(self.on_checkbox_state_changed)
            self.checkboxes_layout.addWidget(checkbox_widget)
        
        self.checkboxes_layout.addStretch()
    
    def on_checkbox_state_changed(self, type_id, checked):
        # Optional: Auto-save or just update UI
        pass
    
    def save_day_data(self):
        # Collect checkbox data
        checkboxes_data = []
        for i in range(self.checkboxes_layout.count()):
            widget = self.checkboxes_layout.itemAt(i).widget()
            if isinstance(widget, CustomCheckboxWidget):
                checkboxes_data.append(widget.get_data())
        
        # Save to database
        self.db_manager.save_day_data(
            self.current_date,
            self.notes_edit.toPlainText(),
            checkboxes_data
        )
        
        QMessageBox.information(self, "Success", "Day data saved successfully!")

class AnalyticsTab(QWidget):
    def __init__(self, db_manager):
        super().__init__()
        self.db_manager = db_manager
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout()
        
        # Date range selection
        date_range_layout = QHBoxLayout()
        date_range_layout.addWidget(QLabel("From:"))
        self.start_date = QLineEdit()
        self.start_date.setPlaceholderText("YYYY-MM-DD")
        date_range_layout.addWidget(self.start_date)
        
        date_range_layout.addWidget(QLabel("To:"))
        self.end_date = QLineEdit()
        self.end_date.setPlaceholderText("YYYY-MM-DD")
        date_range_layout.addWidget(self.end_date)
        
        self.analyze_btn = QPushButton("Analyze")
        self.analyze_btn.clicked.connect(self.analyze_data)  # pyright: ignore
        date_range_layout.addWidget(self.analyze_btn)
        
        layout.addLayout(date_range_layout)
        
        # Results area
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        layout.addWidget(QLabel("Analysis Results:"))
        layout.addWidget(self.results_text)
        
        self.setLayout(layout)
    
    def analyze_data(self):
        start_date = self.start_date.text().strip()
        end_date = self.end_date.text().strip()
        
        if not start_date or not end_date:
            QMessageBox.warning(self, "Error", "Please enter both start and end dates")
            return
        
        try:
            data = self.db_manager.get_analytics_data(start_date, end_date)
            self.display_results(data)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Analysis failed: {str(e)}")
    
    def display_results(self, data):
        results = "=== ACTIVITY ANALYSIS ===\n\n"
        
        # Most checked items
        results += "MOST FREQUENT ACTIVITIES:\n"
        results += "-" * 30 + "\n"
        for item in data['most_checked'][:10]:
            results += f"✓ {item['name']}: {item['count']} times\n"
        
        results += "\nLEAST DONE ACTIVITIES:\n"
        results += "-" * 30 + "\n"
        for item in data['least_checked'][:10]:
            results += f"✗ {item['name']}: {item['count']} missed times\n"
        
        results += "\nDAILY COMPLETION RATES:\n"
        results += "-" * 30 + "\n"
        for day in data['daily_completion'][-7:]:  # Last 7 days
            rate = day['completion_rate'] * 100
            results += f"{day['date']}: {rate:.1f}% ({day['completed']}/{day['total']})\n"
        
        self.results_text.setText(results)

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # Create hybrid DB; the callback is called from a worker thread
        # so we forward it via a QTimer to the GUI thread.
        self.db_manager = HybridDatabaseManager(
            on_status_change=self._on_db_status_change
        )
        self._pending_status: tuple = (self.db_manager.is_online, 0)
        self.init_ui()
        # Poll the pending-status flag on GUI thread (safe)
        self._status_timer = QTimer(self)
        self._status_timer.timeout.connect(self._apply_pending_status)
        self._status_timer.start(500)
        # Apply initial status
        self._apply_pending_status()

    def _on_db_status_change(self, is_online: bool, pending: int):
        """Called from background thread — just stash the values."""
        self._pending_status = (is_online, pending)

    def _apply_pending_status(self):
        """Apply the most recent status on the GUI thread."""
        is_online, pending = self._pending_status
        if is_online:
            dot = "🟢"
            mode = "Online — MongoDB Atlas"
            color = "#27ae60"
        else:
            dot = "🔴"
            mode = "Offline — SQLite (local)"
            color = "#e74c3c"

        self._status_label.setText(f"{dot}  {mode}")
        self._status_label.setStyleSheet(
            f"color: {color}; font-weight: bold; padding: 0 8px;"
        )
        if pending > 0:
            self._pending_label.setText(f"⏳ {pending} record(s) pending sync")
            self._pending_label.show()
        else:
            self._pending_label.hide()

    def _manual_sync(self):
        msg = self.db_manager.manual_sync()
        QMessageBox.information(self, "Sync Result", msg)

    def closeEvent(self, event):
        self.db_manager.shutdown()
        super().closeEvent(event)

    def init_ui(self):
        self.setWindowTitle("Advanced Calendar Notes & Analytics")
        self.setGeometry(100, 100, 1200, 800)

        # Apply modern styling
        self.apply_styling()

        # ── Status bar ──────────────────────────────────────────────
        status_bar = QStatusBar()
        self.setStatusBar(status_bar)

        self._status_label = QLabel("⏳  Connecting…")
        self._status_label.setStyleSheet(
            "color: #f39c12; font-weight: bold; padding: 0 8px;"
        )
        status_bar.addWidget(self._status_label)

        self._pending_label = QLabel()
        self._pending_label.setStyleSheet(
            "color: #f39c12; padding: 0 8px;"
        )
        self._pending_label.hide()
        status_bar.addWidget(self._pending_label)

        sync_btn = QPushButton("🔄  Sync Now")
        sync_btn.setFixedHeight(24)
        sync_btn.setStyleSheet(
            "QPushButton { background:#007ACC; color:white; border:none;"
            " padding:2px 10px; border-radius:4px; font-size:11px; }"
            "QPushButton:hover { background:#005a9e; }"
        )
        sync_btn.clicked.connect(self._manual_sync)  # pyright: ignore
        status_bar.addPermanentWidget(sync_btn)
        # ────────────────────────────────────────────────────────────

        # Create central widget and tabs
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout()
        central_widget.setLayout(layout)

        self.tabs = QTabWidget()

        # Calendar tab
        self.calendar_tab = CalendarTab(self.db_manager)
        self.tabs.addTab(self.calendar_tab, "Calendar & Notes")

        # Analytics tab
        self.analytics_tab = AnalyticsTab(self.db_manager)
        self.tabs.addTab(self.analytics_tab, "Analytics")

        layout.addWidget(self.tabs)
    
    def apply_styling(self):
        # Modern dark theme
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QTabWidget::pane {
                border: 1px solid #555;
                background-color: #353535;
            }
            QTabBar::tab {
                background-color: #404040;
                color: #ffffff;
                padding: 8px 16px;
                margin-right: 2px;
                border-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #007ACC;
            }
            QPushButton {
                background-color: #007ACC;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #005a9e;
            }
            QLineEdit, QTextEdit, QListWidget {
                background-color: #404040;
                color: #ffffff;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 4px;
            }
            QCalendarWidget {
                background-color: #404040;
                color: #ffffff;
            }
            QLabel {
                color: #ffffff;
                font-weight: bold;
            }
            QFrame {
                background-color: #353535;
                border-radius: 6px;
                padding: 10px;
            }
        """)

def main():
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName("Calendar Notes & Analytics")
    app.setApplicationVersion("1.0")
    app.setStyle('Fusion')  # Modern style
    
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())

if __name__ == "__main__":
    main()