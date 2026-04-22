import pandas as pd
import matplotlib.pyplot as plt
import io

class AnalyticsEngine:
    def __init__(self, session):
        self.session = session

    def get_user_stats(self, user_id, counter_id=None):
        """
        Fetch stats for a specific user.
        """
        # Placeholder for DB query to dataframe
        # query = self.session.query(LogEntry).filter_by(user_id=user_id)
        # df = pd.read_sql(query.statement, self.session.bind)
        pass

    def generate_heatmap(self, data):
        """
        Generates a Day/Hour heatmap.
        Args:
            data (list of dict): List containing 'timestamp' and 'value'.
        """
        if not data:
            return None

        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df['day'] = df['timestamp'].dt.day_name()
        df['hour'] = df['timestamp'].dt.hour
        
        pivot_table = df.pivot_table(index='day', columns='hour', values='value', aggfunc='count', fill_value=0)
        
        fig, ax = plt.subplots(figsize=(10, 6))
        im = ax.imshow(pivot_table, cmap='YlGn')
        
        # Add labels
        ax.set_xticks(range(len(pivot_table.columns)))
        ax.set_xticklabels(pivot_table.columns)
        ax.set_yticks(range(len(pivot_table.index)))
        ax.set_yticklabels(pivot_table.index)
        
        plt.title("Activity Heatmap")
        
        # Save to buffer to display in Kivy
        buf = io.BytesIO()
        plt.savefig(buf, format='png')
        buf.seek(0)
        plt.close(fig)
        return buf

    def correlation_matrix(self, community_id):
        """
        Calculates correlation between different counters in a community.
        """
        # Mocking data fetching
        # counters = self.session.query(Counter).filter_by(community_id=community_id).all()
        # data = [] ... extract data for all counters
        
        # Mock DataFrame
        data = {
            'Counter_A': [10, 20, 30, 40, 50],
            'Counter_B': [5, 10, 15, 20, 25], # Perfect correlation
            'Counter_C': [50, 40, 30, 20, 10] # Inverse correlation
        }
        df = pd.DataFrame(data)
        return df.corr()
