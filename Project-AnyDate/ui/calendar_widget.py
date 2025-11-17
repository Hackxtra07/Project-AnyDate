from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QCalendarWidget, 
                             QTextEdit, QPushButton, QListWidget, QLineEdit, 
                             QLabel, QFrame, QScrollArea, QMessageBox, QSplitter,
                             QComboBox, QColorDialog, QCheckBox, QTimeEdit)
from PyQt6.QtCore import Qt, QDate, QTime, pyqtSignal
from PyQt6.QtGui import QFont
from datetime import datetime

class CustomCheckboxWidget(QWidget):
    stateChanged = pyqtSignal(int, bool)  # type_id, checked
    
    def __init__(self, checkbox_data, parent=None):
        super().__init__(parent)
        self.checkbox_data = checkbox_data
        self.init_ui()
    
    def init_ui(self):
        layout = QHBoxLayout()
        layout.setContentsMargins(8, 6, 8, 6)
        
        # Checkbox with custom styling
        self.checkbox = QCheckBox(self.checkbox_data['name'])
        self.checkbox.setChecked(bool(self.checkbox_data.get('checked', False)))
        self.checkbox.stateChanged.connect(self.on_state_changed)  # pyright: ignore
        
        # Set custom color
        color = self.checkbox_data.get('color', '#007ACC')
        self.checkbox.setStyleSheet(f"""
            QCheckBox {{
                color: {color};
                font-weight: bold;
                font-size: 12px;
            }}
            QCheckBox::indicator:checked {{
                background-color: {color};
                border: 2px solid {color};
            }}
        """)
        
        # Time editor
        time_layout = QVBoxLayout()
        time_layout.addWidget(QLabel("Time"))
        self.time_edit = QTimeEdit()
        if self.checkbox_data.get('time'):
            time = QTime.fromString(self.checkbox_data['time'], 'hh:mm')
            self.time_edit.setTime(time)
        else:
            self.time_edit.setTime(QTime.currentTime())
        self.time_edit.setDisplayFormat("hh:mm")
        time_layout.addWidget(self.time_edit)
        
        # Notes editor
        notes_layout = QVBoxLayout()
        notes_layout.addWidget(QLabel("Notes"))
        self.notes_edit = QLineEdit()
        self.notes_edit.setPlaceholderText("Additional notes...")
        if self.checkbox_data.get('notes'):
            self.notes_edit.setText(self.checkbox_data['notes'])
        notes_layout.addWidget(self.notes_edit)
        
        layout.addWidget(self.checkbox, 2)
        layout.addLayout(time_layout, 1)
        layout.addLayout(notes_layout, 3)
        
        self.setLayout(layout)
        self.setStyleSheet("""
            QWidget {
                background-color: #404040;
                border-radius: 6px;
                padding: 4px;
            }
        """)
    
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
        main_layout.setContentsMargins(10, 10, 10, 10)
        
        # Left side - Calendar and checkbox management
        left_widget = QWidget()
        left_layout = QVBoxLayout()
        left_layout.setSpacing(15)
        
        # Calendar with enhanced styling
        calendar_frame = QFrame()
        calendar_frame.setStyleSheet("""
            QFrame {
                background-color: #353535;
                border-radius: 8px;
                padding: 10px;
            }
        """)
        calendar_layout = QVBoxLayout()
        calendar_layout.addWidget(QLabel("📅 Calendar"))
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.calendar.clicked.connect(self.on_date_selected)  # pyright: ignore
        
        # Mark dates with data
        self.highlight_dates_with_data()
        
        calendar_layout.addWidget(self.calendar)
        calendar_frame.setLayout(calendar_layout)
        left_layout.addWidget(calendar_frame)
        
        # Checkbox management
        checkbox_frame = QFrame()
        checkbox_layout = QVBoxLayout()
        checkbox_layout.setSpacing(10)
        
        checkbox_layout.addWidget(QLabel("🎯 Manage Activity Types"))
        
        # Add new checkbox type
        add_checkbox_layout = QHBoxLayout()
        self.new_checkbox_name = QLineEdit()
        self.new_checkbox_name.setPlaceholderText("Enter activity name...")
        
        self.new_checkbox_category = QComboBox()
        self.new_checkbox_category.addItems(["General", "Sports", "Work", "Health", "Personal", "Other"])
        self.new_checkbox_category.setCurrentText("General")
        
        self.new_checkbox_color = QPushButton("🎨")
        self.new_checkbox_color.setFixedSize(40, 35)
        self.new_checkbox_color.clicked.connect(self.choose_color)  # pyright: ignore
        self.current_color = "#007ACC"
        self.new_checkbox_color.setStyleSheet(f"background-color: {self.current_color}; border-radius: 4px;")
        
        self.add_checkbox_btn = QPushButton("Add Activity")
        self.add_checkbox_btn.clicked.connect(self.add_checkbox_type)  # pyright: ignore
        
        add_checkbox_layout.addWidget(self.new_checkbox_name, 3)
        add_checkbox_layout.addWidget(self.new_checkbox_category, 2)
        add_checkbox_layout.addWidget(self.new_checkbox_color)
        add_checkbox_layout.addWidget(self.add_checkbox_btn, 2)
        checkbox_layout.addLayout(add_checkbox_layout)
        
        # Checkbox types list
        checkbox_layout.addWidget(QLabel("Available Activities:"))
        self.checkbox_types_list = QListWidget()
        self.checkbox_types_list.setMaximumHeight(150)
        checkbox_layout.addWidget(self.checkbox_types_list)
        
        # Delete checkbox type button
        self.delete_checkbox_btn = QPushButton("Delete Selected Activity")
        self.delete_checkbox_btn.clicked.connect(self.delete_checkbox_type)  # pyright: ignore
        self.delete_checkbox_btn.setStyleSheet("background-color: #d32f2f;")
        checkbox_layout.addWidget(self.delete_checkbox_btn)
        
        checkbox_frame.setLayout(checkbox_layout)
        left_layout.addWidget(checkbox_frame)
        
        left_widget.setLayout(left_layout)
        
        # Right side - Notes and checkboxes for selected date
        right_widget = QWidget()
        right_layout = QVBoxLayout()
        right_layout.setSpacing(15)
        
        # Date header
        date_header = QFrame()
        date_layout = QHBoxLayout()
        self.date_label = QLabel()
        self.date_label.setStyleSheet("font-size: 16px; font-weight: bold; color: #007ACC;")
        self.update_date_label()
        
        # Quick navigation buttons
        today_btn = QPushButton("Today")
        today_btn.clicked.connect(self.go_to_today)  # pyright: ignore
        
        date_layout.addWidget(self.date_label)
        date_layout.addStretch()
        date_layout.addWidget(today_btn)
        date_header.setLayout(date_layout)
        right_layout.addWidget(date_header)
        
        # Notes area
        notes_frame = QFrame()
        notes_layout = QVBoxLayout()
        notes_layout.addWidget(QLabel("📝 Daily Notes:"))
        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText("Record your thoughts, observations, or detailed notes for this day...\n\nExample: Football practice went well today. Improved passing accuracy.")
        self.notes_edit.setMaximumHeight(150)
        notes_layout.addWidget(self.notes_edit)
        notes_frame.setLayout(notes_layout)
        right_layout.addWidget(notes_frame)
        
        # Checkboxes area
        activities_frame = QFrame()
        activities_layout = QVBoxLayout()
        activities_layout.addWidget(QLabel("✅ Today's Activities:"))
        
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        self.checkboxes_widget = QWidget()
        self.checkboxes_layout = QVBoxLayout()
        self.checkboxes_layout.setSpacing(8)
        self.checkboxes_widget.setLayout(self.checkboxes_layout)
        scroll_area.setWidget(self.checkboxes_widget)
        activities_layout.addWidget(scroll_area)
        
        activities_frame.setLayout(activities_layout)
        right_layout.addWidget(activities_frame)
        
        # Save button
        self.save_btn = QPushButton("Save Day")
        self.save_btn.clicked.connect(self.save_day_data)  # pyright: ignore
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #388e3c;
                font-size: 14px;
                padding: 12px;
            }
            QPushButton:hover {
                background-color: #2c6b2f;
            }
        """)
        right_layout.addWidget(self.save_btn)
        
        right_widget.setLayout(right_layout)
        
        # Splitter for resizable panels
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([400, 700])
        
        main_layout.addWidget(splitter)
        self.setLayout(main_layout)
        
        self.load_checkbox_types()
        self.load_day_data()
    
    def choose_color(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.current_color = color.name()
            self.new_checkbox_color.setStyleSheet(f"background-color: {self.current_color}; border-radius: 4px;")
    
    def add_checkbox_type(self):
        name = self.new_checkbox_name.text().strip()
        category = self.new_checkbox_category.currentText()
        
        if name:
            self.db_manager.add_checkbox_type(name, self.current_color, category)
            self.load_checkbox_types()
            self.new_checkbox_name.clear()
            self.highlight_dates_with_data()
            QMessageBox.information(self, "Success", f"Activity '{name}' added successfully!")
        else:
            QMessageBox.warning(self, "Error", "Please enter an activity name!")
    
    def delete_checkbox_type(self):
        current_item = self.checkbox_types_list.currentItem()
        if current_item:
            reply = QMessageBox.question(
                self, 'Confirm Delete',
                f'Are you sure you want to delete this activity? This will remove it from all days.',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if reply == QMessageBox.StandardButton.Yes:
                activity_name = current_item.text().split(' (')[0]
                
                # Delete from database
                conn = self.db_manager.conn
                cursor = conn.cursor()
                cursor.execute('DELETE FROM checkbox_types WHERE name = ?', (activity_name,))
                cursor.execute('DELETE FROM checkboxes WHERE checkbox_type_id NOT IN (SELECT id FROM checkbox_types)')
                conn.commit()
                
                self.load_checkbox_types()
                self.load_day_data()
                self.highlight_dates_with_data()
                QMessageBox.information(self, "Success", "Activity deleted successfully!")
        else:
            QMessageBox.warning(self, "Error", "Please select an activity to delete!")
    
    def load_checkbox_types(self):
        self.checkbox_types_list.clear()
        types = self.db_manager.get_checkbox_types()
        for type_data in types:
            item_text = f"{type_data['name']} ({type_data['category']})"
            self.checkbox_types_list.addItem(item_text)
    
    def highlight_dates_with_data(self):
        # This would highlight dates that have data
        # For now, we'll just mark today
        pass
    
    def on_date_selected(self, date):
        self.current_date = date.toString("yyyy-MM-dd")
        self.update_date_label()
        self.load_day_data()
        self.dateSelected.emit(self.current_date)
    
    def go_to_today(self):
        today = QDate.currentDate()
        self.calendar.setSelectedDate(today)
        self.current_date = today.toString("yyyy-MM-dd")
        self.update_date_label()
        self.load_day_data()
    
    def update_date_label(self):
        display_date = QDate.fromString(self.current_date, "yyyy-MM-dd").toString("dddd, MMMM d, yyyy")
        self.date_label.setText(f"📅 {display_date}")
    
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
        
        if not all_types:
            no_activities_label = QLabel("No activities defined. Add some activities in the left panel to start tracking!")
            no_activities_label.setStyleSheet("color: #888; font-style: italic; padding: 20px;")
            no_activities_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.checkboxes_layout.addWidget(no_activities_label)
        else:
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
                checkbox_widget.stateChanged.connect(self.on_checkbox_state_changed)  # pyright: ignore
                self.checkboxes_layout.addWidget(checkbox_widget)
        
        self.checkboxes_layout.addStretch()
    
    def on_checkbox_state_changed(self, type_id, checked):
        # Optional: Auto-save or provide visual feedback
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
        
        self.highlight_dates_with_data()
        QMessageBox.information(self, "Success", "Day data saved successfully!")