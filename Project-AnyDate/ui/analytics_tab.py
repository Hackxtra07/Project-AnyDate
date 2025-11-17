import tkinter as tk
from tkinter import ttk, messagebox
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.dates as mdates
import numpy as np
from datetime import datetime, timedelta
from utils.helpers import Helpers, ColorManager, DateUtils

class AnalyticsTab(ttk.Frame):
    def __init__(self, parent, db_manager):
        super().__init__(parent)
        self.db_manager = db_manager
        self.current_chart = None
        self.setup_ui()
        
    def setup_ui(self):
        """Setup the analytics tab UI"""
        # Main container
        main_container = ttk.Frame(self)
        main_container.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Date range selection
        self.setup_date_range_selector(main_container)
        
        # Analytics controls
        self.setup_analytics_controls(main_container)
        
        # Results notebook
        self.setup_results_notebook(main_container)
        
    def setup_date_range_selector(self, parent):
        """Setup date range selection"""
        range_frame = ttk.LabelFrame(parent, text='📊 Analysis Period')
        range_frame.pack(fill='x', pady=(0, 10))
        
        range_inner = ttk.Frame(range_frame)
        range_inner.pack(fill='x', padx=10, pady=10)
        
        # Start date
        ttk.Label(range_inner, text='From:').pack(side='left')
        self.start_date = ttk.Entry(range_inner, width=12)
        self.start_date.pack(side='left', padx=5)
        
        # End date
        ttk.Label(range_inner, text='To:').pack(side='left', padx=(10, 0))
        self.end_date = ttk.Entry(range_inner, width=12)
        self.end_date.pack(side='left', padx=5)
        
        # Quick date buttons
        quick_dates_frame = ttk.Frame(range_inner)
        quick_dates_frame.pack(side='left', padx=20)
        
        ttk.Button(quick_dates_frame, text='Last 7 Days', 
                  command=lambda: self.set_quick_range(7)).pack(side='left', padx=2)
        ttk.Button(quick_dates_frame, text='Last 30 Days', 
                  command=lambda: self.set_quick_range(30)).pack(side='left', padx=2)
        ttk.Button(quick_dates_frame, text='Last 90 Days', 
                  command=lambda: self.set_quick_range(90)).pack(side='left', padx=2)
        ttk.Button(quick_dates_frame, text='This Month', 
                  command=self.set_this_month).pack(side='left', padx=2)
        
        # Analyze button
        self.analyze_btn = ttk.Button(range_inner, text='Generate Report', 
                                     command=self.generate_analytics)
        self.analyze_btn.pack(side='right')
        
        # Set default date range (last 30 days)
        self.set_quick_range(30)
        
    def setup_analytics_controls(self, parent):
        """Setup analytics controls"""
        controls_frame = ttk.LabelFrame(parent, text='📈 Analysis Options')
        controls_frame.pack(fill='x', pady=(0, 10))
        
        controls_inner = ttk.Frame(controls_frame)
        controls_inner.pack(fill='x', padx=10, pady=10)
        
        # Chart type selection
        ttk.Label(controls_inner, text='Chart Type:').pack(side='left')
        self.chart_type = tk.StringVar(value='Activity Frequency')
        chart_combo = ttk.Combobox(controls_inner, textvariable=self.chart_type,
                                  values=[
                                      'Activity Frequency',
                                      'Completion Rates', 
                                      'Daily Progress',
                                      'Weekly Trends',
                                      'Category Distribution',
                                      'Time Analysis',
                                      'Productivity Heatmap'
                                  ], width=20)
        chart_combo.pack(side='left', padx=5)
        chart_combo.bind('<<ComboboxSelected>>', self.on_chart_type_changed)
        
        # Metric selection
        ttk.Label(controls_inner, text='Metric:').pack(side='left', padx=(20, 0))
        self.metric_type = tk.StringVar(value='Completion Count')
        metric_combo = ttk.Combobox(controls_inner, textvariable=self.metric_type,
                                   values=[
                                       'Completion Count',
                                       'Completion Rate',
                                       'Time Spent',
                                       'Productivity Score'
                                   ], width=15)
        metric_combo.pack(side='left', padx=5)
        
        # Export button
        self.export_btn = ttk.Button(controls_inner, text='Export Data', 
                                    command=self.export_analytics)
        self.export_btn.pack(side='right')
        
    def setup_results_notebook(self, parent):
        """Setup results notebook with multiple tabs"""
        self.results_notebook = ttk.Notebook(parent)
        self.results_notebook.pack(fill='both', expand=True)
        
        # Summary Tab
        self.summary_frame = ttk.Frame(self.results_notebook)
        self.results_notebook.add(self.summary_frame, text='📋 Summary')
        self.setup_summary_tab()
        
        # Charts Tab
        self.charts_frame = ttk.Frame(self.results_notebook)
        self.results_notebook.add(self.charts_frame, text='📊 Charts')
        self.setup_charts_tab()
        
        # Details Tab
        self.details_frame = ttk.Frame(self.results_notebook)
        self.results_notebook.add(self.details_frame, text='📈 Details')
        self.setup_details_tab()
        
        # Trends Tab
        self.trends_frame = ttk.Frame(self.results_notebook)
        self.results_notebook.add(self.trends_frame, text='📅 Trends')
        self.setup_trends_tab()
        
    def setup_summary_tab(self):
        """Setup summary tab"""
        # Summary text
        self.summary_text = tk.Text(self.summary_frame, wrap='word', height=15,
                                   bg=ColorManager.COLORS['tertiary'],
                                   fg=ColorManager.COLORS['fg'],
                                   font=('Arial', 10))
        summary_scroll = ttk.Scrollbar(self.summary_frame, command=self.summary_text.yview)
        self.summary_text.configure(yscrollcommand=summary_scroll.set)
        
        self.summary_text.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        summary_scroll.pack(side='right', fill='y', pady=5)
        
        # Key metrics frame
        self.metrics_frame = ttk.Frame(self.summary_frame)
        self.metrics_frame.pack(side='right', fill='y', padx=5, pady=5)
        
    def setup_charts_tab(self):
        """Setup charts tab"""
        # Chart container
        self.chart_container = ttk.Frame(self.charts_frame)
        self.chart_container.pack(fill='both', expand=True, padx=10, pady=10)
        
    def setup_details_tab(self):
        """Setup details tab"""
        # Treeview for detailed data
        columns = ('Activity', 'Category', 'Completed', 'Missed', 
                  'Completion Rate', 'Avg Time', 'Trend')
        
        self.details_tree = ttk.Treeview(self.details_frame, columns=columns, show='headings')
        
        # Configure columns
        for col in columns:
            self.details_tree.heading(col, text=col)
            self.details_tree.column(col, width=100)
        
        # Scrollbar
        tree_scroll = ttk.Scrollbar(self.details_frame, orient='vertical',
                                   command=self.details_tree.yview)
        self.details_tree.configure(yscrollcommand=tree_scroll.set)
        
        self.details_tree.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        tree_scroll.pack(side='right', fill='y', pady=5)
        
    def setup_trends_tab(self):
        """Setup trends tab"""
        # Trends container
        trends_container = ttk.Frame(self.trends_frame)
        trends_container.pack(fill='both', expand=True, padx=10, pady=10)
        
        # Weekly trends
        weekly_frame = ttk.LabelFrame(trends_container, text='📅 Weekly Trends')
        weekly_frame.pack(fill='both', expand=True, pady=(0, 10))
        
        self.weekly_text = tk.Text(weekly_frame, wrap='word', height=8,
                                  bg=ColorManager.COLORS['tertiary'],
                                  fg=ColorManager.COLORS['fg'])
        weekly_scroll = ttk.Scrollbar(weekly_frame, command=self.weekly_text.yview)
        self.weekly_text.configure(yscrollcommand=weekly_scroll.set)
        
        self.weekly_text.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        weekly_scroll.pack(side='right', fill='y', pady=5)
        
        # Monthly trends
        monthly_frame = ttk.LabelFrame(trends_container, text='📈 Monthly Trends')
        monthly_frame.pack(fill='both', expand=True)
        
        self.monthly_text = tk.Text(monthly_frame, wrap='word', height=8,
                                   bg=ColorManager.COLORS['tertiary'],
                                   fg=ColorManager.COLORS['fg'])
        monthly_scroll = ttk.Scrollbar(monthly_frame, command=self.monthly_text.yview)
        self.monthly_text.configure(yscrollcommand=monthly_scroll.set)
        
        self.monthly_text.pack(side='left', fill='both', expand=True, padx=5, pady=5)
        monthly_scroll.pack(side='right', fill='y', pady=5)
        
    def set_quick_range(self, days):
        """Set quick date range"""
        end_date = datetime.now().date()
        start_date = end_date - timedelta(days=days)
        
        self.start_date.delete(0, tk.END)
        self.start_date.insert(0, start_date.strftime('%Y-%m-%d'))
        
        self.end_date.delete(0, tk.END)
        self.end_date.insert(0, end_date.strftime('%Y-%m-%d'))
        
    def set_this_month(self):
        """Set date range to current month"""
        today = datetime.now().date()
        start_date = today.replace(day=1)
        
        # Get last day of month
        if today.month == 12:
            end_date = today.replace(year=today.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            end_date = today.replace(month=today.month + 1, day=1) - timedelta(days=1)
        
        self.start_date.delete(0, tk.END)
        self.start_date.insert(0, start_date.strftime('%Y-%m-%d'))
        
        self.end_date.delete(0, tk.END)
        self.end_date.insert(0, end_date.strftime('%Y-%m-%d'))
        
    def on_chart_type_changed(self, event=None):
        """Handle chart type change"""
        if hasattr(self, 'analytics_data'):
            self.display_charts(self.analytics_data)
            
    def generate_analytics(self):
        """Generate analytics report"""
        start_date = self.start_date.get().strip()
        end_date = self.end_date.get().strip()
        
        if not start_date or not end_date:
            messagebox.showwarning("Error", "Please enter both start and end dates")
            return
            
        if not Helpers.validate_date(start_date) or not Helpers.validate_date(end_date):
            messagebox.showwarning("Error", "Please enter valid dates in YYYY-MM-DD format")
            return
            
        try:
            # Get analytics data
            self.analytics_data = self.db_manager.get_analytics_data(start_date, end_date)
            
            # Display results
            self.display_summary(self.analytics_data)
            self.display_charts(self.analytics_data)
            self.display_details(self.analytics_data)
            self.display_trends(self.analytics_data)
            
            messagebox.showinfo("Success", "Analytics report generated successfully!")
            
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate analytics: {str(e)}")
            
    def display_summary(self, data):
        """Display summary analysis"""
        # Clear previous content
        self.summary_text.delete('1.0', tk.END)
        
        for widget in self.metrics_frame.winfo_children():
            widget.destroy()
            
        if not data['most_checked']:
            self.summary_text.insert('1.0', "No data available for the selected period.")
            return
            
        # Calculate overall statistics
        total_activities = sum(item['count'] for item in data['most_checked'])
        total_completed = sum(item['count'] for item in data['most_checked'])
        total_missed = sum(item['count'] for item in data['least_checked'])
        total_days = len(data['daily_completion'])
        
        avg_daily_completion = sum(day['completion_rate'] for day in data['daily_completion']) / total_days * 100 if total_days > 0 else 0
        
        # Best and worst days
        if data['daily_completion']:
            best_day = max(data['daily_completion'], key=lambda x: x['completion_rate'])
            worst_day = min(data['daily_completion'], key=lambda x: x['completion_rate'])
        else:
            best_day = worst_day = {'date': 'N/A', 'completion_rate': 0}
            
        # Generate summary text
        summary = "🎯 COMPREHENSIVE ACTIVITY ANALYSIS\n"
        summary += "=" * 60 + "\n\n"
        
        summary += f"Analysis Period: {Helpers.format_date_short(data['daily_completion'][0]['date'])} to {Helpers.format_date_short(data['daily_completion'][-1]['date']) if data['daily_completion'] else 'N/A'}\n"
        summary += f"Total Days: {total_days}\n\n"
        
        summary += "🏆 TOP PERFORMING ACTIVITIES:\n"
        summary += "-" * 40 + "\n"
        for i, item in enumerate(data['most_checked'][:5], 1):
            completion_rate = (item['count'] / (item['count'] + next((x['count'] for x in data['least_checked'] if x['name'] == item['name']), 0))) * 100
            summary += f"{i}. {item['name']}: {item['count']} completions ({completion_rate:.1f}%)\n"
            
        summary += "\n📉 ACTIVITIES NEEDING ATTENTION:\n"
        summary += "-" * 40 + "\n"
        for i, item in enumerate(data['least_checked'][:5], 1):
            total_occurrences = item['count'] + next((x['count'] for x in data['most_checked'] if x['name'] == item['name']), 0)
            missed_rate = (item['count'] / total_occurrences) * 100 if total_occurrences > 0 else 0
            summary += f"{i}. {item['name']}: {item['count']} missed ({missed_rate:.1f}%)\n"
            
        summary += "\n📊 OVERALL PERFORMANCE:\n"
        summary += "-" * 40 + "\n"
        summary += f"Average Daily Completion: {avg_daily_completion:.1f}%\n"
        summary += f"Best Day: {Helpers.format_date_short(best_day['date'])} ({best_day['completion_rate']*100:.1f}%)\n"
        summary += f"Most Challenging Day: {Helpers.format_date_short(worst_day['date'])} ({worst_day['completion_rate']*100:.1f}%)\n"
        summary += f"Total Activities Tracked: {total_activities}\n"
        summary += f"Completion Rate: {(total_completed / (total_completed + total_missed) * 100) if (total_completed + total_missed) > 0 else 0:.1f}%\n"
        
        self.summary_text.insert('1.0', summary)
        
        # Display key metrics
        self.display_key_metrics(data, total_days, avg_daily_completion)
        
    def display_key_metrics(self, data, total_days, avg_completion):
        """Display key metrics in sidebar"""
        metrics = [
            ("Total Days", f"{total_days}"),
            ("Avg Completion", f"{avg_completion:.1f}%"),
            ("Activities Tracked", f"{sum(item['count'] for item in data['most_checked'])}"),
            ("Best Streak", f"{Helpers.calculate_streak(data['daily_completion'])} days"),
            ("Productivity Score", f"{(avg_completion / 100 * 85):.0f}/100")
        ]
        
        for i, (label, value) in enumerate(metrics):
            metric_frame = ttk.Frame(self.metrics_frame, relief='solid', borderwidth=1)
            metric_frame.pack(fill='x', pady=2)
            
            ttk.Label(metric_frame, text=label, font=('Arial', 9, 'bold')).pack(pady=(5, 0))
            ttk.Label(metric_frame, text=value, font=('Arial', 12, 'bold'),
                     foreground=ColorManager.COLORS['accent']).pack(pady=(0, 5))
            
    def display_charts(self, data):
        """Display charts based on selected type"""
        # Clear previous chart
        for widget in self.chart_container.winfo_children():
            widget.destroy()
            
        if not data['most_checked']:
            no_data_label = ttk.Label(self.chart_container, 
                                     text="No data available for chart display",
                                     font=('Arial', 12))
            no_data_label.pack(expand=True)
            return
            
        chart_type = self.chart_type.get()
        
        try:
            if chart_type == 'Activity Frequency':
                self.create_activity_frequency_chart(data)
            elif chart_type == 'Completion Rates':
                self.create_completion_rates_chart(data)
            elif chart_type == 'Daily Progress':
                self.create_daily_progress_chart(data)
            elif chart_type == 'Weekly Trends':
                self.create_weekly_trends_chart(data)
            elif chart_type == 'Category Distribution':
                self.create_category_distribution_chart(data)
            elif chart_type == 'Time Analysis':
                self.create_time_analysis_chart(data)
            elif chart_type == 'Productivity Heatmap':
                self.create_productivity_heatmap(data)
                
        except Exception as e:
            messagebox.showerror("Chart Error", f"Failed to create chart: {str(e)}")
            
    def create_activity_frequency_chart(self, data):
        """Create activity frequency chart"""
        fig, ax = plt.subplots(figsize=(10, 6), facecolor=ColorManager.COLORS['bg'])
        ax.set_facecolor(ColorManager.COLORS['bg'])
        
        activities = [item['name'] for item in data['most_checked'][:10]]
        counts = [item['count'] for item in data['most_checked'][:10]]
        
        colors = [ColorManager.get_category_color('General') for _ in activities]
        bars = ax.barh(activities, counts, color=colors)
        
        # Style the chart
        ax.set_xlabel('Completion Count', color=ColorManager.COLORS['fg'])
        ax.set_title('Top 10 Most Frequent Activities', color=ColorManager.COLORS['fg'], pad=20)
        
        # Customize appearance
        ax.tick_params(colors=ColorManager.COLORS['fg'])
        for spine in ax.spines.values():
            spine.set_color(ColorManager.COLORS['grid'])
            
        # Add value labels
        for bar in bars:
            width = bar.get_width()
            ax.text(width + 0.1, bar.get_y() + bar.get_height()/2, 
                   f'{int(width)}', ha='left', va='center', 
                   color=ColorManager.COLORS['fg'], fontweight='bold')
        
        self.embed_chart(fig)
        
    def create_completion_rates_chart(self, data):
        """Create completion rates comparison chart"""
        fig, ax = plt.subplots(figsize=(10, 6), facecolor=ColorManager.COLORS['bg'])
        ax.set_facecolor(ColorManager.COLORS['bg'])
        
        activities = [item['name'] for item in data['most_checked'][:8]]
        completed = [item['count'] for item in data['most_checked'][:8]]
        missed = [next((x['count'] for x in data['least_checked'] if x['name'] == activity), 0) 
                 for activity in activities]
        
        x = range(len(activities))
        width = 0.35
        
        ax.bar(x, completed, width, label='Completed', color=ColorManager.COLORS['success'])
        ax.bar([i + width for i in x], missed, width, label='Missed', color=ColorManager.COLORS['danger'])
        
        ax.set_xlabel('Activities', color=ColorManager.COLORS['fg'])
        ax.set_ylabel('Count', color=ColorManager.COLORS['fg'])
        ax.set_title('Completion vs Missed Activities', color=ColorManager.COLORS['fg'], pad=20)
        ax.set_xticks([i + width/2 for i in x])
        ax.set_xticklabels(activities, rotation=45, ha='right', color=ColorManager.COLORS['fg'])
        ax.legend(facecolor=ColorManager.COLORS['secondary'], 
                 edgecolor=ColorManager.COLORS['grid'],
                 labelcolor=ColorManager.COLORS['fg'])
        
        # Style spines
        for spine in ax.spines.values():
            spine.set_color(ColorManager.COLORS['grid'])
        ax.tick_params(colors=ColorManager.COLORS['fg'])
        
        self.embed_chart(fig)
        
    def create_daily_progress_chart(self, data):
        """Create daily progress chart"""
        if not data['daily_completion']:
            return
            
        fig, ax = plt.subplots(figsize=(12, 6), facecolor=ColorManager.COLORS['bg'])
        ax.set_facecolor(ColorManager.COLORS['bg'])
        
        dates = [datetime.strptime(day['date'], '%Y-%m-%d') for day in data['daily_completion']]
        rates = [day['completion_rate'] * 100 for day in data['daily_completion']]
        
        # Create line plot with area fill
        ax.plot(dates, rates, color=ColorManager.COLORS['accent'], linewidth=2, marker='o', markersize=4)
        ax.fill_between(dates, rates, alpha=0.3, color=ColorManager.COLORS['accent'])
        
        # Add average line
        avg_rate = sum(rates) / len(rates)
        ax.axhline(y=avg_rate, color=ColorManager.COLORS['warning'], linestyle='--', 
                  label=f'Average: {avg_rate:.1f}%')
        
        ax.set_xlabel('Date', color=ColorManager.COLORS['fg'])
        ax.set_ylabel('Completion Rate (%)', color=ColorManager.COLORS['fg'])
        ax.set_title('Daily Completion Progress', color=ColorManager.COLORS['fg'], pad=20)
        ax.grid(True, alpha=0.3, color=ColorManager.COLORS['grid'])
        ax.legend(facecolor=ColorManager.COLORS['secondary'], 
                 edgecolor=ColorManager.COLORS['grid'],
                 labelcolor=ColorManager.COLORS['fg'])
        
        # Format x-axis
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        ax.xaxis.set_major_locator(mdates.WeekdayLocator())
        
        # Style
        for spine in ax.spines.values():
            spine.set_color(ColorManager.COLORS['grid'])
        ax.tick_params(colors=ColorManager.COLORS['fg'])
        
        self.embed_chart(fig)
        
    def create_weekly_trends_chart(self, data):
        """Create weekly trends chart"""
        if not data['daily_completion']:
            return
            
        # Group by week
        weekly_data = {}
        for day in data['daily_completion']:
            week_num = DateUtils.get_week_number(day['date'])
            year = datetime.strptime(day['date'], '%Y-%m-%d').year
            week_key = f"{year}-W{week_num}"
            
            if week_key not in weekly_data:
                weekly_data[week_key] = []
            weekly_data[week_key].append(day['completion_rate'])
        
        # Calculate weekly averages
        weeks = sorted(weekly_data.keys())
        weekly_avg = [sum(rates) / len(rates) * 100 for rates in weekly_data.values()]
        
        fig, ax = plt.subplots(figsize=(10, 6), facecolor=ColorManager.COLORS['bg'])
        ax.set_facecolor(ColorManager.COLORS['bg'])
        
        bars = ax.bar(weeks, weekly_avg, color=ColorManager.COLORS['accent'])
        
        ax.set_xlabel('Week', color=ColorManager.COLORS['fg'])
        ax.set_ylabel('Average Completion Rate (%)', color=ColorManager.COLORS['fg'])
        ax.set_title('Weekly Completion Trends', color=ColorManager.COLORS['fg'], pad=20)
        
        # Rotate x-axis labels
        plt.setp(ax.get_xticklabels(), rotation=45, ha='right', color=ColorManager.COLORS['fg'])
        ax.tick_params(colors=ColorManager.COLORS['fg'])
        
        for spine in ax.spines.values():
            spine.set_color(ColorManager.COLORS['grid'])
            
        self.embed_chart(fig)
        
    def create_category_distribution_chart(self, data):
        """Create category distribution chart"""
        # This would require additional category data
        # For now, use placeholder data
        categories = ['General', 'Sports', 'Work', 'Health', 'Personal']
        counts = [25, 15, 30, 10, 20]  # Example data
        
        fig, ax = plt.subplots(figsize=(8, 8), facecolor=ColorManager.COLORS['bg'])
        ax.set_facecolor(ColorManager.COLORS['bg'])
        
        colors = [ColorManager.get_category_color(cat) for cat in categories]
        result = ax.pie(counts, labels=categories, colors=colors,
                       autopct='%1.1f%%', startangle=90)
        wedges = result[0]
        texts = result[1]
        autotexts = result[2] if len(result) > 2 else []        # Style the pie chart
        ax.set_title('Activity Category Distribution', color=ColorManager.COLORS['fg'], pad=20)
        
        for text in texts:
            text.set_color(ColorManager.COLORS['fg'])
            text.set_fontweight('bold')
            
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
            
        self.embed_chart(fig)
        
    def create_time_analysis_chart(self, data):
        """Create time analysis chart (placeholder)"""
        fig, ax = plt.subplots(figsize=(10, 6), facecolor=ColorManager.COLORS['bg'])
        ax.set_facecolor(ColorManager.COLORS['bg'])
        
        # Example time distribution
        hours = ['6-9', '9-12', '12-15', '15-18', '18-21', '21-24']
        activities = [15, 25, 20, 18, 12, 10]
        
        bars = ax.bar(hours, activities, color=ColorManager.COLORS['accent'])
        
        ax.set_xlabel('Time of Day', color=ColorManager.COLORS['fg'])
        ax.set_ylabel('Number of Activities', color=ColorManager.COLORS['fg'])
        ax.set_title('Activity Distribution by Time of Day', color=ColorManager.COLORS['fg'], pad=20)
        ax.tick_params(colors=ColorManager.COLORS['fg'])
        
        for spine in ax.spines.values():
            spine.set_color(ColorManager.COLORS['grid'])
            
        self.embed_chart(fig)
        
    def create_productivity_heatmap(self, data):
        """Create productivity heatmap (placeholder)"""
        fig, ax = plt.subplots(figsize=(12, 8), facecolor=ColorManager.COLORS['bg'])
        ax.set_facecolor(ColorManager.COLORS['bg'])
        
        # Example heatmap data
        days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        weeks = ['Week 1', 'Week 2', 'Week 3', 'Week 4']
        productivity = np.random.rand(4, 7) * 100
        
        im = ax.imshow(productivity, cmap='YlGnBu', aspect='auto')
        
        ax.set_xticks(range(len(days)))
        ax.set_xticklabels(days, color=ColorManager.COLORS['fg'])
        ax.set_yticks(range(len(weeks)))
        ax.set_yticklabels(weeks, color=ColorManager.COLORS['fg'])
        ax.set_title('Monthly Productivity Heatmap', color=ColorManager.COLORS['fg'], pad=20)
        
        # Add colorbar
        cbar = plt.colorbar(im, ax=ax)
        cbar.set_label('Productivity Score', color=ColorManager.COLORS['fg'])
        cbar.ax.yaxis.set_tick_params(color=ColorManager.COLORS['fg'])
        cbar.outline.set_edgecolor(ColorManager.COLORS['grid'])  # pyright: ignore
        
        # Set tick colors
        plt.setp(plt.getp(cbar.ax.axes, 'yticklabels'), color=ColorManager.COLORS['fg'])
        
        for spine in ax.spines.values():
            spine.set_color(ColorManager.COLORS['grid'])
            
        self.embed_chart(fig)
        
    def embed_chart(self, fig):
        """Embed matplotlib chart in tkinter"""
        canvas = FigureCanvasTkAgg(fig, self.chart_container)
        canvas.draw()
        canvas.get_tk_widget().pack(fill='both', expand=True)
        
        # Add toolbar (optional)
        # from matplotlib.backends.backend_tkagg import NavigationToolbar2Tk
        # toolbar = NavigationToolbar2Tk(canvas, self.chart_container)
        # toolbar.update()
        
        self.current_chart = canvas
        
    def display_details(self, data):
        """Display detailed analysis"""
        # Clear existing data
        for item in self.details_tree.get_children():
            self.details_tree.delete(item)
            
        if not data['most_checked']:
            return
            
        # Add detailed data
        for item in data['most_checked']:
            activity_name = item['name']
            completed = item['count']
            
            # Find corresponding missed count
            missed_item = next((x for x in data['least_checked'] if x['name'] == activity_name), None)
            missed = missed_item['count'] if missed_item else 0
            
            total = completed + missed
            completion_rate = (completed / total * 100) if total > 0 else 0
            
            # Determine trend and category
            if completion_rate >= 80:
                trend = '📈 Excellent'
            elif completion_rate >= 60:
                trend = '↗️ Good'
            elif completion_rate >= 40:
                trend = '➡️ Average'
            else:
                trend = '📉 Needs Improvement'
                
            # Get category (this would need additional database query)
            category = 'General'  # Placeholder
            
            # Calculate average time (placeholder)
            avg_time = '--:--'
            
            self.details_tree.insert('', tk.END, values=(
                activity_name, category, completed, missed,
                f'{completion_rate:.1f}%', avg_time, trend
            ))
            
    def display_trends(self, data):
        """Display trend analysis"""
        self.weekly_text.delete('1.0', tk.END)
        self.monthly_text.delete('1.0', tk.END)
        
        if not data['daily_completion']:
            self.weekly_text.insert('1.0', "No trend data available.")
            self.monthly_text.insert('1.0', "No trend data available.")
            return
            
        # Weekly trends analysis
        weekly_trends = self.analyze_weekly_trends(data)
        self.weekly_text.insert('1.0', weekly_trends)
        
        # Monthly trends analysis
        monthly_trends = self.analyze_monthly_trends(data)
        self.monthly_text.insert('1.0', monthly_trends)
        
    def analyze_weekly_trends(self, data):
        """Analyze weekly trends"""
        if not data['daily_completion']:
            return "No weekly trend data available."
            
        # Group by day of week
        day_stats = {i: [] for i in range(7)}  # 0=Monday, 6=Sunday
        
        for day in data['daily_completion']:
            date_obj = datetime.strptime(day['date'], '%Y-%m-%d')
            day_of_week = date_obj.weekday()
            day_stats[day_of_week].append(day['completion_rate'])
            
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        
        trend_text = "📅 WEEKLY PERFORMANCE PATTERNS\n"
        trend_text += "=" * 40 + "\n\n"
        
        for i, day in enumerate(days):
            rates = day_stats[i]
            if rates:
                avg_rate = sum(rates) / len(rates) * 100
                trend_text += f"{day}: {avg_rate:.1f}% completion\n"
            else:
                trend_text += f"{day}: No data\n"
                
        # Find best and worst days
        avg_rates = []
        for i in range(7):
            rates = day_stats[i]
            if rates:
                avg_rates.append((days[i], sum(rates) / len(rates) * 100))
                
        if avg_rates:
            best_day = max(avg_rates, key=lambda x: x[1])
            worst_day = min(avg_rates, key=lambda x: x[1])
            
            trend_text += f"\n🎯 Best Day: {best_day[0]} ({best_day[1]:.1f}%)\n"
            trend_text += f"📉 Worst Day: {worst_day[0]} ({worst_day[1]:.1f}%)\n"
            
        return trend_text
        
    def analyze_monthly_trends(self, data):
        """Analyze monthly trends"""
        if not data['daily_completion']:
            return "No monthly trend data available."
            
        # Group by month
        month_stats = {}
        
        for day in data['daily_completion']:
            date_obj = datetime.strptime(day['date'], '%Y-%m-%d')
            month_key = f"{date_obj.year}-{date_obj.month:02d}"
            
            if month_key not in month_stats:
                month_stats[month_key] = []
            month_stats[month_key].append(day['completion_rate'])
            
        trend_text = "📈 MONTHLY PERFORMANCE TRENDS\n"
        trend_text += "=" * 40 + "\n\n"
        
        for month_key in sorted(month_stats.keys()):
            year, month = month_key.split('-')
            month_name = DateUtils.get_month_name(int(month))
            rates = month_stats[month_key]
            avg_rate = sum(rates) / len(rates) * 100
            
            trend_text += f"{month_name} {year}: {avg_rate:.1f}% completion\n"
            
        # Calculate overall trend
        if len(month_stats) >= 2:
            months = sorted(month_stats.keys())
            first_avg = sum(month_stats[months[0]]) / len(month_stats[months[0]]) * 100
            last_avg = sum(month_stats[months[-1]]) / len(month_stats[months[-1]]) * 100
            trend = "improving" if last_avg > first_avg else "declining" if last_avg < first_avg else "stable"
            
            trend_text += f"\n📊 Overall Trend: {trend.upper()}\n"
            trend_text += f"From {first_avg:.1f}% to {last_avg:.1f}%\n"
            
        return trend_text
        
    def export_analytics(self):
        """Export analytics data"""
        if not hasattr(self, 'analytics_data'):
            messagebox.showwarning("Warning", "Please generate analytics first")
            return
            
        try:
            # This would implement actual export functionality
            # For now, show a message
            messagebox.showinfo("Export", "Export functionality would save data to CSV/Excel format")
            
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export data: {str(e)}")