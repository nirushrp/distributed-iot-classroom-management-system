import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from database_utils import DatabaseUtils
from datetime import datetime, timedelta
import os


class ReportGenerator:
    """Generates visual usage reports from booking and room data.
    Saves charts as .png files for admin review."""

    REPORTS_DIR = os.path.join(os.path.dirname(__file__), 'reports')

    def __init__(self):
        if not os.path.exists(self.REPORTS_DIR):
            os.makedirs(self.REPORTS_DIR)

    def generate_all_reports(self):
        """Generate all reports and return file paths."""
        paths = []
        paths.append(self.booking_frequency_chart())
        paths.append(self.room_usage_chart())
        paths.append(self.room_status_chart())
        paths.append(self.user_activity_chart())
        return paths

    def booking_frequency_chart(self):
        """Bar chart showing number of bookings per room."""
        with DatabaseUtils() as db:
            cursor = db.connection.cursor()
            cursor.execute("""
                SELECT r.room_name, COUNT(b.booking_id) as total
                FROM rooms r
                LEFT JOIN bookings b ON r.room_id = b.room_id
                GROUP BY r.room_name
                ORDER BY r.room_name
            """)
            data = cursor.fetchall()
            cursor.close()

        rooms = [row[0] for row in data]
        counts = [row[1] for row in data]

        fig, ax = plt.subplots(figsize=(10, 6))
        colors = ['#e94560', '#0f3460', '#16213e', '#533483', '#e94560']
        bars = ax.bar(rooms, counts, color=colors[:len(rooms)], edgecolor='white')
        ax.set_xlabel('Room', fontsize=12)
        ax.set_ylabel('Number of Bookings', fontsize=12)
        ax.set_title('Booking Frequency by Room', fontsize=14, fontweight='bold')
        ax.set_facecolor('#1a1a2e')
        fig.set_facecolor('#1a1a2e')
        ax.tick_params(colors='white')
        ax.xaxis.label.set_color('white')
        ax.yaxis.label.set_color('white')
        ax.title.set_color('white')
        for bar, count in zip(bars, counts):
            ax.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 0.1,
                    str(count), ha='center', va='bottom', color='white', fontweight='bold')

        filepath = os.path.join(self.REPORTS_DIR, 'booking_frequency.png')
        plt.tight_layout()
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()
        return filepath

    def room_usage_chart(self):
        """Pie chart showing booking status distribution."""
        with DatabaseUtils() as db:
            cursor = db.connection.cursor()
            cursor.execute("""
                SELECT status, COUNT(*) as total
                FROM bookings
                GROUP BY status
            """)
            data = cursor.fetchall()
            cursor.close()

        fig, ax = plt.subplots(figsize=(8, 8))
        fig.set_facecolor('#1a1a2e')
        ax.set_facecolor('#1a1a2e')

        if data:
            labels = [row[0] for row in data]
            sizes = [row[1] for row in data]
            colors_map = {'active': '#44aa44', 'cancelled': '#e94560', 'completed': '#0f3460'}
            colors = [colors_map.get(l, '#533483') for l in labels]
            ax.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
                   startangle=90, textprops={'color': 'white', 'fontsize': 12})
            ax.set_title('Booking Status Distribution', fontsize=14, fontweight='bold', color='white')
        else:
            ax.text(0.5, 0.5, 'No booking data yet', ha='center', va='center',
                    fontsize=16, color='white', transform=ax.transAxes)
            ax.set_title('Booking Status Distribution', fontsize=14, fontweight='bold', color='white')

        filepath = os.path.join(self.REPORTS_DIR, 'booking_status.png')
        plt.tight_layout()
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()
        return filepath

    def room_status_chart(self):
        """Bar chart showing current room statuses."""
        with DatabaseUtils() as db:
            cursor = db.connection.cursor()
            cursor.execute("""
                SELECT status, COUNT(*) as total
                FROM rooms
                GROUP BY status
            """)
            data = cursor.fetchall()
            cursor.close()

        statuses = [row[0] for row in data]
        counts = [row[1] for row in data]
        colors_map = {'Available': '#44aa44', 'In Use': '#ffaa00', 'Maintenance': '#ff8800', 'Fault': '#ff4444'}
        colors = [colors_map.get(s, '#533483') for s in statuses]

        fig, ax = plt.subplots(figsize=(8, 6))
        fig.set_facecolor('#1a1a2e')
        ax.set_facecolor('#1a1a2e')
        bars = ax.bar(statuses, counts, color=colors, edgecolor='white')
        ax.set_xlabel('Status', fontsize=12, color='white')
        ax.set_ylabel('Number of Rooms', fontsize=12, color='white')
        ax.set_title('Current Room Status Overview', fontsize=14, fontweight='bold', color='white')
        ax.tick_params(colors='white')
        for bar, count in zip(bars, counts):
            ax.text(bar.get_x() + bar.get_width()/2., bar.get_height() + 0.1,
                    str(count), ha='center', va='bottom', color='white', fontweight='bold')

        filepath = os.path.join(self.REPORTS_DIR, 'room_status.png')
        plt.tight_layout()
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()
        return filepath

    def user_activity_chart(self):
        """Bar chart showing activity logs per user."""
        with DatabaseUtils() as db:
            cursor = db.connection.cursor()
            cursor.execute("""
                SELECT COALESCE(u.full_name, 'System') as name, COUNT(*) as total
                FROM logs l
                LEFT JOIN users u ON l.user_id = u.user_id
                GROUP BY u.full_name
                ORDER BY total DESC
                LIMIT 10
            """)
            data = cursor.fetchall()
            cursor.close()

        names = [row[0] for row in data]
        counts = [row[1] for row in data]

        fig, ax = plt.subplots(figsize=(10, 6))
        fig.set_facecolor('#1a1a2e')
        ax.set_facecolor('#1a1a2e')
        bars = ax.barh(names, counts, color='#e94560', edgecolor='white')
        ax.set_xlabel('Number of Actions', fontsize=12, color='white')
        ax.set_ylabel('User', fontsize=12, color='white')
        ax.set_title('User Activity Log', fontsize=14, fontweight='bold', color='white')
        ax.tick_params(colors='white')

        filepath = os.path.join(self.REPORTS_DIR, 'user_activity.png')
        plt.tight_layout()
        plt.savefig(filepath, dpi=150, bbox_inches='tight')
        plt.close()
        return filepath


if __name__ == "__main__":
    gen = ReportGenerator()
    paths = gen.generate_all_reports()
    print("Reports generated:")
    for p in paths:
        print(f"  {p}")
