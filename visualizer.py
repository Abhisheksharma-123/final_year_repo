import matplotlib.pyplot as plt # pyre-ignore[21]
import matplotlib.dates as mdates # pyre-ignore[21]
import seaborn as sns # pyre-ignore[21]
from mpl_toolkits.mplot3d import Axes3D # pyre-ignore[21]
import numpy as np # pyre-ignore[21]
try:
    import mplcursors # pyre-ignore[21]
except ImportError:
    mplcursors = None

class StockVisualizer:
    def __init__(self):
        # Use Seaborn for advanced visualization
        sns.set_theme(style='whitegrid') 
        
        # Colors from the "Inventory" Dashboard Reference
        self.colors = {
            'teal_dark': '#00695C',  # Strong Teal for primary lines
            'teal_light': '#4DB6AC', # Lighter Teal for fills/bars
            'teal_accent': '#004D40', # Very dark teal for text/emphasis
            'orange_accent': '#FF7043', # Orange for contrast/alerts (like the gauge in ref)
            'gray_text': '#455A64',   # Blue-Gray for axis text
            'grid': '#ECEFF1'        # Very light gray grid
        }

    def create_chart(self, df, ticker_name="Stock"):
        """
        Generates a Matplotlib figure with subplots for Price, Volume, RSI, and MACD.
        """
        # Create figure and grid spec
        fig = plt.Figure(figsize=(12, 10), dpi=100, facecolor='#FFFFFF')
        gs = fig.add_gridspec(4, 1, height_ratios=[3, 1, 1, 1], hspace=0.35)

        # 1. Price Chart (with SMA/EMA)
        ax1 = fig.add_subplot(gs[0])
        ax1.set_title(f"{ticker_name} Price Trend", fontsize=14, color=self.colors['teal_accent'], fontweight='bold')
        
        # Main Line - Dark Teal
        ax1.plot(df.index, df['close'], label='Close Price', color=self.colors['teal_dark'], linewidth=2.5)
        
        if 'sma_20' in df.columns:
            ax1.plot(df.index, df['sma_20'], label='SMA 20', color='#FFB74D', linestyle='--', linewidth=1.5) # Pastel Orange
        if 'sma_50' in df.columns:
            ax1.plot(df.index, df['sma_50'], label='SMA 50', color='#BA68C8', linestyle='--', linewidth=1.5) # Pastel Purple
            
        # Add Buy/Sell Signals
        if 'buy_signal' in df.columns:
            ax1.scatter(df.index, df['buy_signal'], marker='^', color='#388E3C', s=100, label='Buy Signal', zorder=5)
        if 'sell_signal' in df.columns:
            ax1.scatter(df.index, df['sell_signal'], marker='v', color='#D32F2F', s=100, label='Sell Signal', zorder=5)
            
        ax1.set_ylabel("Price", color=self.colors['gray_text'])
        ax1.tick_params(axis='both', colors=self.colors['gray_text'])
        ax1.legend(loc='upper left', frameon=True, framealpha=0.9)
        ax1.grid(True, color=self.colors['grid'], linestyle='-', linewidth=0.5)
        
        # Remove top and right spines for cleaner look
        ax1.spines['top'].set_visible(False)
        ax1.spines['right'].set_visible(False)
        ax1.spines['left'].set_color(self.colors['grid'])
        ax1.spines['bottom'].set_color(self.colors['grid'])

        # 2. Volume Chart
        ax2 = fig.add_subplot(gs[1], sharex=ax1)
        ax2.bar(df.index, df['volume'], color=self.colors['teal_light'], alpha=0.7, label='Volume')
        ax2.set_ylabel("Volume", color=self.colors['gray_text'])
        ax2.tick_params(axis='both', colors=self.colors['gray_text'])
        ax2.legend(loc='upper left')
        ax2.grid(True, color=self.colors['grid'])
        ax2.spines['top'].set_visible(False)
        ax2.spines['right'].set_visible(False)

        # 3. RSI Chart
        ax3 = fig.add_subplot(gs[2], sharex=ax1)
        ax3.plot(df.index, df['rsi'], color='#7E57C2', label='RSI', linewidth=1.5) # Deep Purple
        ax3.axhline(70, color=self.colors['orange_accent'], linestyle='--', alpha=0.5)
        ax3.axhline(30, color='#66BB6A', linestyle='--', alpha=0.5) # Green
        ax3.set_ylabel("RSI", color=self.colors['gray_text'])
        ax3.set_ylim(0, 100)
        ax3.legend(loc='upper left')
        ax3.grid(True, color=self.colors['grid'])
        ax3.spines['top'].set_visible(False)
        ax3.spines['right'].set_visible(False)

        # 4. MACD Chart
        ax4 = fig.add_subplot(gs[3], sharex=ax1)
        ax4.plot(df.index, df['macd'], label='MACD', color=self.colors['teal_dark'])
        ax4.plot(df.index, df['macd_signal'], label='Signal', color=self.colors['orange_accent'])
        
        # Color histogram bars 
        colors = ['#66BB6A' if val >= 0 else '#EF5350' for val in df['macd_hist']] # Pastel Green/Red
        ax4.bar(df.index, df['macd_hist'], color=colors, alpha=0.6, label='Histogram')
        
        ax4.set_ylabel("MACD", color=self.colors['gray_text'])
        ax4.legend(loc='upper left')
        ax4.grid(True, color=self.colors['grid'])
        ax4.spines['top'].set_visible(False)
        ax4.spines['right'].set_visible(False)

        # Format x-axis dates
        fig.autofmt_xdate()
        fig.tight_layout(pad=2.0)
        
        # Add Tooltips if available
        if mplcursors:
            lines = [line for line in ax1.lines]
            mplcursors.cursor(lines, hover=True).connect(
                "add", lambda sel: sel.annotation.set_text(f"{mdates.num2date(sel.target[0]).strftime('%Y-%m-%d')}\nValue: {sel.target[1]:.2f}")
            )
            
        return fig

    def create_prediction_chart(self, history_df, prediction_df, growth_pct, accuracy_pct):
        """
        Generates a chart showing historical prices and predicted future trend via Linear Regression.
        """
        fig = plt.Figure(figsize=(10, 5), dpi=100, facecolor='#FFFFFF')
        ax = fig.add_subplot(111)
        
        # Plot last year of historical data for context
        history_subset = history_df.tail(252) # Last ~1 year
        ax.plot(history_subset.index, history_subset['close'], label='Historical Price', color='#90A4AE', alpha=0.5) # Blue Gray
        
        # Plot prediction - Use the vibrant Teal
        ax.plot(prediction_df.index, prediction_df['predicted_price'], label='Predicted Trend', color=self.colors['teal_dark'], linewidth=2.5, linestyle='-')
        
        # Plot Confidence Interval
        if 'upper_bound' in prediction_df.columns and 'lower_bound' in prediction_df.columns:
            ax.fill_between(prediction_df.index, prediction_df['lower_bound'], prediction_df['upper_bound'], 
                            color=self.colors['teal_light'], alpha=0.3, label='95% Confidence Interval')
        
        # Add text for growth
        title_color = self.colors['teal_dark'] if growth_pct >= 0 else self.colors['orange_accent']
        ax.set_title(f"Forecast: {growth_pct:.2f}% Growth (Est. Accuracy: {accuracy_pct:.1f}%)", fontsize=14, color=title_color, fontweight='bold')
        
        ax.set_ylabel("Price")
        ax.set_xlabel("Date")
        ax.legend()
        ax.grid(True, color=self.colors['grid'])
        
        # Clean spines
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        
        fig.autofmt_xdate()
        fig.tight_layout(pad=2.0)
        return fig

    def create_distribution_chart(self, df, ticker_name="Stock"):
        """
        Generates a Seaborn distribution plot for daily returns.
        """
        fig = plt.Figure(figsize=(10, 5), dpi=100, facecolor='#FFFFFF')
        ax = fig.add_subplot(111)
        
        if 'daily_return' not in df.columns:
            df['daily_return'] = df['close'].pct_change() * 100
            
        sns.histplot(df['daily_return'].dropna(), kde=True, ax=ax, color=self.colors['teal_dark'], bins=50)
        
        ax.set_title(f"{ticker_name} Daily Return Distribution", fontsize=14, color=self.colors['teal_accent'], fontweight='bold')
        ax.set_xlabel("Daily Return (%)", color=self.colors['gray_text'])
        ax.set_ylabel("Frequency", color=self.colors['gray_text'])
        
        # Clean spines
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, color=self.colors['grid'], linestyle='-', linewidth=0.5)
        
        fig.tight_layout(pad=2.0)
        return fig

    def create_correlation_heatmap(self, df, ticker_name="Stock"):
        """
        Generates a Seaborn correlation heatmap between technical indicators.
        """
        fig = plt.Figure(figsize=(10, 8), dpi=100, facecolor='#FFFFFF')
        ax = fig.add_subplot(111)
        
        cols_to_correlate = ['close', 'volume', 'rsi', 'macd', 'macd_signal', 'sma_20', 'sma_50']
        existing_cols = [c for c in cols_to_correlate if c in df.columns]
        
        corr = df[existing_cols].corr()
        
        sns.heatmap(corr, annot=True, cmap="mako", fmt=".2f", ax=ax, 
                    cbar_kws={'label': 'Correlation Coefficient'}, vmin=-1, vmax=1)
        
        ax.set_title(f"{ticker_name} Indicator Correlation Heatmap", fontsize=14, color=self.colors['teal_accent'], fontweight='bold')
        
        fig.tight_layout(pad=2.0)
        return fig

    def create_3d_chart(self, df, ticker_name="Stock"):
        """
        Generates a 3D visualization (Date vs Price vs Volume) for deeper insight.
        """
        fig = plt.Figure(figsize=(10, 8), dpi=100, facecolor='#FFFFFF')
        ax = fig.add_subplot(111, projection='3d')
        
        # Prepare data for 3D Plot
        x = mdates.date2num(df.index)
        y = df['close'].values
        z = df['volume'].values
        
        # Plot 3D line and scatter
        sc = ax.scatter(x, y, z, c=z, cmap='viridis', marker='o', alpha=0.7)
        ax.plot(x, y, z, color=self.colors['teal_dark'], linewidth=1.5, alpha=0.5)
        
        # Labels
        ax.set_title(f"{ticker_name} 3D Analysis: Time vs Price vs Volume", fontsize=14, color=self.colors['teal_accent'], fontweight='bold')
        ax.set_xlabel("Date")
        ax.set_ylabel("Price")
        ax.set_zlabel("Volume")
        
        # Format X axis as dates
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
        ax.xaxis.set_major_locator(mdates.AutoDateLocator())
        for label in ax.get_xticklabels():
            label.set_rotation(45)
            
        fig.colorbar(sc, ax=ax, label="Volume Color", pad=0.1)
        
        # tight_layout and subplots_adjust to minimize clipping on 3D charts
        fig.tight_layout(pad=3.0)
        return fig

    def create_comparison_chart(self, df1, label1, df2, label2):
        """
        Generates a 2D line chart normalizing and comparing two assets.
        """
        fig = plt.Figure(figsize=(12, 6), dpi=100, facecolor='#FFFFFF')
        ax = fig.add_subplot(111)
        
        # Normalize to percentage return from the start of the joint period
        # For simplicity in this method, assume indices overlap or just plot respectively
        start_price1 = df1['close'].iloc[0]
        start_price2 = df2['close'].iloc[0]
        
        ax.plot(df1.index, (df1['close'] / start_price1 - 1) * 100, label=label1, color=self.colors['teal_dark'], linewidth=2)
        ax.plot(df2.index, (df2['close'] / start_price2 - 1) * 100, label=label2, color=self.colors['orange_accent'], linewidth=2)
        
        ax.set_title(f"Performance Comparison: {label1} vs {label2}", fontsize=14, color=self.colors['teal_accent'], fontweight='bold')
        ax.set_ylabel("Percentage Return (%)", color=self.colors['gray_text'])
        ax.legend(loc='upper left')
        
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, color=self.colors['grid'])
        
        fig.autofmt_xdate()
        fig.tight_layout(pad=2.0)
        
        # Hover Tooltips
        if mplcursors:
            lines = [line for line in ax.lines]
            mplcursors.cursor(lines, hover=True).connect(
                "add", lambda sel: sel.annotation.set_text(f"{mdates.num2date(sel.target[0]).strftime('%Y-%m-%d')}\nReturn: {sel.target[1]:.2f}%")
            )
            
        return fig

