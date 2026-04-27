import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Optional, Any
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk # type: ignore
import sys
import os
import webbrowser

# Add src to path to allow imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from data_loader import load_data, validate_data # type: ignore
from indicators import add_indicators, calculate_pnl_metrics, predict_next_year, calculate_risk_metrics, get_trading_recommendation, get_news_sentiment # type: ignore
from visualizer import StockVisualizer # type: ignore

class PastelCard(tk.Frame):
    """
    A KPI Card with a solid pastel background color, rounded-ish look (via border).
    Top-left: Title
    Center/bottom: Value
    """
    def __init__(self, master, bg_color, title, value, icon_text="📊", **kwargs):
        super().__init__(master, bg=bg_color, relief=tk.FLAT, borderwidth=0, **kwargs)
        
        # Inner padding frame (to simulate margin)
        self.inner = tk.Frame(self, bg=bg_color, padx=15, pady=10)
        self.inner.pack(fill=tk.BOTH, expand=True)

        # Title Row
        self.lbl_title = tk.Label(self.inner, text=title, bg=bg_color, fg="#333", font=("Segoe UI", 10, "bold"))
        self.lbl_title.pack(anchor="w")
        
        # Main Value
        self.lbl_value = tk.Label(self.inner, text=value, bg=bg_color, fg="#000", font=("Segoe UI", 22, "bold"))
        self.lbl_value.pack(anchor="w", pady=(5, 0))

        # Icon/Decoration (Optional - bottom right)
        self.lbl_icon = tk.Label(self.inner, text=icon_text, bg=bg_color, fg="#333", font=("Segoe UI", 16))
        self.lbl_icon.place(relx=1.0, rely=1.0, anchor="se")

class ChartPanel(tk.Frame):
    """
    A generic white panel for charts.
    """
    def __init__(self, master, title, **kwargs):
        super().__init__(master, bg="white", relief=tk.FLAT, padx=10, pady=10, **kwargs)
        
        self.header = tk.Frame(self, bg="white")
        self.header.pack(fill=tk.X, pady=(0, 10))
        
        self.title_lbl = tk.Label(self.header, text=title, bg="white", fg="#00695C", font=("Segoe UI", 12, "bold"))
        self.title_lbl.pack(side=tk.LEFT)
        
        self.content = tk.Frame(self, bg="white")
        self.content.pack(fill=tk.BOTH, expand=True)

class StockApp:
    listbox_stocks: tk.Listbox
    cb_compare: ttk.Combobox
    lbl_status: tk.Label
    main_area: tk.Frame
    canvas: tk.Canvas
    scrollbar: ttk.Scrollbar
    scrollable_frame: tk.Frame
    canvas_window: int
    lbl_placeholder: tk.Label
    chart_type_var: tk.StringVar
    panel_main: "ChartPanel"
    kpi_frame: tk.Frame

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Stock Investment Dashboard")
        self.root.geometry("1600x900")
        
        # Main window background (Light Gray/White)
        self.root.configure(bg="#F5F7FA")

        self.df: Any = None
        self.datasets: dict[str, Any] = {} # mapping ticker -> df
        self.current_ticker: Optional[str] = None
        self.compare_ticker: Optional[str] = None
        self.current_time_filter: str = "MAX"
        self.chart_type_var = tk.StringVar(value="2D Price Trend")
        
        self.visualizer: Any = StockVisualizer()

        self._setup_layout()

    def _setup_layout(self):
        # --- LEFT SIDEBAR (Dark Teal) ---
        sidebar = tk.Frame(self.root, bg="#004D40", width=250)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False) # Force width
        
        # Logo / Title Area
        tk.Label(sidebar, text="STOCKS", bg="#004D40", fg="white", font=("Segoe UI", 24, "bold")).pack(pady=(40, 5))
        tk.Label(sidebar, text="ANALYTICS", bg="#004D40", fg="#80CBC4", font=("Segoe UI", 10, "bold")).pack(pady=(0, 40))
        
        # Controls
        btn_load = tk.Button(sidebar, text="Load Data", command=self.load_file, 
                             bg="#26A69A", fg="white", font=("Segoe UI", 11, "bold"), 
                             relief=tk.FLAT, pady=10, cursor="hand2")
        btn_load.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(sidebar, text="Loaded Stocks:", bg="#004D40", fg="#80CBC4", font=("Segoe UI", 10)).pack(anchor="w", padx=20)
        self.listbox_stocks = tk.Listbox(sidebar, bg="#00332A", fg="white", selectbackground="#B2DFDB", selectforeground="black", height=5, relief=tk.FLAT)
        self.listbox_stocks.pack(fill=tk.X, padx=20, pady=5)
        self.listbox_stocks.bind("<<ListboxSelect>>", self._on_stock_select)
        
        # Compare Section
        tk.Label(sidebar, text="Compare With:", bg="#004D40", fg="#80CBC4", font=("Segoe UI", 10)).pack(anchor="w", padx=20, pady=(10, 0))
        self.cb_compare = ttk.Combobox(sidebar, state="readonly")
        self.cb_compare.pack(fill=tk.X, padx=20, pady=5)
        
        btn_compare = tk.Button(sidebar, text="View Comparison", command=self._trigger_comparison, 
                             bg="#37474F", fg="white", font=("Segoe UI", 9, "bold"), relief=tk.FLAT, cursor="hand2")
        btn_compare.pack(fill=tk.X, padx=20, pady=5)
        
        # Spacer
        tk.Frame(sidebar, bg="#004D40").pack(fill=tk.BOTH, expand=True)

        btn_export = tk.Button(sidebar, text="Export CSV Report", command=self.export_report, 
                             bg="#FFB300", fg="#004D40", font=("Segoe UI", 10, "bold"), 
                             relief=tk.FLAT, pady=10, cursor="hand2")
        btn_export.pack(fill=tk.X, padx=20, pady=20)
        
        self.lbl_status = tk.Label(sidebar, text="Ready", bg="#004D40", fg="#B2DFDB", font=("Segoe UI", 9))
        self.lbl_status.pack(side=tk.BOTTOM, pady=10)
        
        # --- MAIN CONTENT AREA ---
        self.main_area = tk.Frame(self.root, bg="#F5F7FA")
        self.main_area.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Create Scrollable Canvas
        self.canvas = tk.Canvas(self.main_area, bg="#F5F7FA", highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.main_area, orient="vertical", command=self.canvas.yview)
        self.scrollable_frame = tk.Frame(self.canvas, bg="#F5F7FA")

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(
                scrollregion=self.canvas.bbox("all")
            )
        )

        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(30, 0), pady=(0, 30))
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=(0, 30))
        
        # Time Filter Bar (Above canvas)
        filter_frame = tk.Frame(self.main_area, bg="#F5F7FA")
        filter_frame.pack(side=tk.TOP, fill=tk.X, pady=(15, 5), padx=30)
        tk.Label(filter_frame, text="Time Frame: ", bg="#F5F7FA", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT)
        for t in ["1M", "6M", "1Y", "5Y", "MAX"]:
            btn = tk.Button(filter_frame, text=t, command=lambda tf=t: self.set_time_filter(tf), # type: ignore
                            bg="#ECEFF1", relief=tk.FLAT, width=5, cursor="hand2")
            btn.pack(side=tk.LEFT, padx=3)
            
        # Dataset Link
        dataset_frame = tk.Frame(self.main_area, bg="#F5F7FA")
        dataset_frame.pack(side=tk.TOP, fill=tk.X, pady=(0, 10), padx=30)
        tk.Label(dataset_frame, text="Provide Datasets: ", bg="#F5F7FA", font=("Segoe UI", 10, "bold")).pack(side=tk.LEFT)
        lbl_link = tk.Label(dataset_frame, text="🔗 Get Datasets from Kaggle", bg="#F5F7FA", fg="#0066cc", cursor="hand2", font=("Segoe UI", 10, "underline"))
        lbl_link.pack(side=tk.LEFT)
        lbl_link.bind("<Button-1>", lambda e: webbrowser.open_new("https://www.kaggle.com/datasets/camnugent/sandp500"))
            
        # Place canvas and scrollbar after time filter
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(30, 0), pady=0)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y, pady=0)
        
        # Initial Placeholder
        self.lbl_placeholder = tk.Label(self.scrollable_frame, text="Please load data from the sidebar to begin analysis.", 
                                        font=("Segoe UI", 16), bg="#F5F7FA", fg="#888")
        self.lbl_placeholder.pack(expand=True, pady=100)

    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.canvas_window, width=event.width)
        
    def _on_mousewheel(self, event):
        self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def load_file(self):
        file_path = filedialog.askopenfilename(
            title="Select Stock Data",
            filetypes=[("Data Files", "*.json *.csv"), ("JSON Files", "*.json"), ("CSV Files", "*.csv"), ("All Files", "*.*")]
        )
        
        if not file_path:
            return

        try:
            self.lbl_status.config(text="Loading...")
            self.root.update()

            df = load_data(file_path)
            validate_data(df)
            df = add_indicators(df)
            
            ticker = os.path.basename(file_path).split('.')[0].upper()
            self.datasets[ticker] = df
            
            # Update Lists
            if ticker not in self.listbox_stocks.get(0, tk.END):
                self.listbox_stocks.insert(tk.END, ticker)
                
            ops = list(self.datasets.keys())
            self.cb_compare['values'] = ops
            
            self.lbl_status.config(text=f"Loaded: {ticker}")
            
            # Auto select if first
            if self.current_ticker is None:
                self.listbox_stocks.selection_set(0)
                self.current_ticker = ticker
            
            # Re-render dashboard
            if self.lbl_placeholder.winfo_exists():
                self.lbl_placeholder.destroy()
                
            self._render_dashboard()
            
        except Exception as e:
            messagebox.showerror("Error", str(e))
            self.lbl_status.config(text="Error")

    def _on_stock_select(self, event):
        sel = self.listbox_stocks.curselection()
        if sel:
            self.current_ticker = self.listbox_stocks.get(sel[0])
            self.chart_type_var.set("2D Price Trend") # Reset to default chart
            self._render_dashboard()
            
    def _trigger_comparison(self):
        comp = self.cb_compare.get()
        if comp and comp != self.current_ticker and comp in self.datasets:
            self.compare_ticker = comp
            self.chart_type_var.set("Performance Comparison")
            self._render_dashboard()

    def set_time_filter(self, timeframe):
        self.current_time_filter = timeframe
        if self.current_ticker:
            self._render_dashboard()
            
    def export_report(self):
        ticker = self.current_ticker
        if not ticker:
            return
        df = self.datasets[ticker]
        save_path = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if save_path:
            df.to_csv(save_path)
            messagebox.showinfo("Export", f"Data exported successfully to {save_path}")

    def _get_filtered_df(self, ticker: str):
        if ticker not in self.datasets:
            return None
        df = self.datasets[ticker].copy()
        
        import pandas as pd # type: ignore
        last_date = df.index[-1]
        
        if self.current_time_filter == "1M":
            cutoff = last_date - pd.DateOffset(months=1)
        elif self.current_time_filter == "6M":
            cutoff = last_date - pd.DateOffset(months=6)
        elif self.current_time_filter == "1Y":
            cutoff = last_date - pd.DateOffset(years=1)
        elif self.current_time_filter == "5Y":
            cutoff = last_date - pd.DateOffset(years=5)
        else:
            cutoff = df.index[0]
            
        return df[df.index >= cutoff]

    def _render_dashboard(self):
        ticker = self.current_ticker
        if not ticker: return
        
        # Clear existing
        for w in self.scrollable_frame.winfo_children(): w.destroy()
        
        self.df = self._get_filtered_df(ticker)
        if self.df is None or self.df.empty: return
        
        # Calculations
        pnl = calculate_pnl_metrics(self.df)
        risk = calculate_risk_metrics(self.df)
        rec, rec_exp = get_trading_recommendation(self.df)
        pred_df, growth, accuracy = predict_next_year(self.df)
        sentiment = get_news_sentiment(self.current_ticker)
        
        # --- RENDER CHARTS (Top/Middle) ---
        
        # 1. Main Price Trends (Top)
        self.panel_main = ChartPanel(self.scrollable_frame, "Advanced Price Analysis")
        self.panel_main.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        # Add Combobox for switching
        chart_options = ["2D Price Trend", "3D Price/Volume", "Return Distribution", "Correlation Heatmap", "Performance Comparison"]
        
        cb_chart = ttk.Combobox(self.panel_main.header, textvariable=self.chart_type_var, values=chart_options, state="readonly", width=20)
        cb_chart.pack(side=tk.RIGHT)
        cb_chart.bind("<<ComboboxSelected>>", self._on_chart_switch)
        
        self._update_main_chart()
        
        # 2. Prediction Chart (Middle)
        panel_pred = ChartPanel(self.scrollable_frame, "Trend-based Prediction Model")
        panel_pred.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
        
        fig_pred = self.visualizer.create_prediction_chart(self.df, pred_df, growth, accuracy)
        self._embed_figure(fig_pred, panel_pred.content, toolbar=False)
        
        tk.Label(panel_pred.content, text="* Prediction based on Linear Regression trend analysis. Accuracy estimated via R-squared.", 
                 bg="white", font=("Segoe UI", 9, "italic"), fg="#888").pack(pady=5)

        # --- RENDER INSIGHTS (Bottom) ---
        
        bottom_frame = tk.Frame(self.scrollable_frame, bg="#F5F7FA")
        bottom_frame.pack(fill=tk.X, expand=True)
        
        # Left side: KPIs
        self.kpi_frame = tk.Frame(bottom_frame, bg="#F5F7FA")
        self.kpi_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        
        for i in range(2): self.kpi_frame.columnconfigure(i, weight=1)
        
        # 1. Total Return (Light Blue)
        kpi1 = PastelCard(self.kpi_frame, bg_color="#E3F2FD", title="Total Return", value=f"{pnl['return_pct']:.2f}%", icon_text="💰")
        kpi1.grid(row=0, column=0, sticky="ew", padx=(0, 15), pady=(0, 15))
        
        # 2. Risk (Dynamic Color)
        kpi2 = PastelCard(self.kpi_frame, bg_color=risk.get('risk_color', "#F3E5F5"), title="Risk Level", value=f"{risk.get('risk_score', risk['risk_level'])}/100", icon_text="⚠️")
        kpi2.grid(row=0, column=1, sticky="ew", pady=(0, 15))
        
        # 3. Forecast (Light Orange)
        kpi3 = PastelCard(self.kpi_frame, bg_color="#FFF3E0", title="1-Year Forecast", value=f"{growth:.2f}%", icon_text="📈")
        kpi3.grid(row=1, column=0, sticky="ew", padx=(0, 15))
        
        # 4. Recommendation (Light Green)
        kpi4 = PastelCard(self.kpi_frame, bg_color="#E8F5E9", title="Recommendation", value=rec, icon_text="🔔")
        kpi4.grid(row=1, column=1, sticky="ew")
        
        # 5. Sentiment
        kpi5 = PastelCard(self.kpi_frame, bg_color=sentiment.get('color', '#455A64'), title="News Sentiment", value=sentiment.get('sentiment', 'Neutral'), icon_text="📰")
        kpi5.lbl_title.config(fg="white")
        kpi5.lbl_value.config(fg="white")
        kpi5.grid(row=0, column=2, rowspan=2, sticky="nsew", padx=(15, 0))

        # Rec & Sentiment Info Label
        info_frame = tk.Frame(self.scrollable_frame, bg="#F5F7FA")
        info_frame.pack(fill=tk.X, expand=True, pady=(0, 15))
        tk.Label(info_frame, text=f"Rec Logic: {rec_exp}", bg="#F5F7FA", fg="#455A64", font=("Segoe UI", 10)).pack(anchor="w")
        tk.Label(info_frame, text=f"News: {sentiment.get('headline', '')}", bg="#F5F7FA", fg="#455A64", font=("Segoe UI", 10, "italic")).pack(anchor="w")

        # Right side: Risk Stats
        panel_stats = ChartPanel(bottom_frame, "Risk Summary")
        panel_stats.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=(10, 0))
        
        # Custom layout for risk stats inside the panel
        f = tk.Frame(panel_stats.content, bg="white")
        f.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        stats = [
            ("Volatility", f"{risk['volatility']:.2f}%"),
            ("Max Drawdown", f"{risk['max_drawdown']:.2f}%"),
            ("Best Day", f"{pnl['best_day_return']:.2f}%"),
            ("Worst Day", f"{pnl['worst_day_return']:.2f}%")
        ]
        
        for k, v in stats:
            row = tk.Frame(f, bg="white")
            row.pack(fill=tk.X, pady=8)
            tk.Label(row, text=k, bg="white", fg="#546E7A", font=("Segoe UI", 11)).pack(side=tk.LEFT)
            tk.Label(row, text=v, bg="white", fg="#263238", font=("Segoe UI", 11, "bold")).pack(side=tk.RIGHT)
            
            tk.Frame(f, bg="#ECEFF1", height=1).pack(fill=tk.X)

        # --- EXPLANATION FOR NON-TECH USERS ---
        explanation_panel = ChartPanel(self.scrollable_frame, "Simple Explanation")
        explanation_panel.pack(fill=tk.BOTH, expand=True, pady=(20, 20))
        
        header_frame = tk.Frame(explanation_panel.content, bg="white")
        header_frame.pack(fill=tk.X, padx=10, pady=(10, 0))
        
        tk.Label(header_frame, text="Language / भाषा:", bg="white", font=("Segoe UI", 10, "bold"), fg="#546E7A").pack(side=tk.LEFT)
        
        lang_map = {
            "English": "en",
            "Hindi (हिंदी)": "hi",
            "Gujarati (ગુજરાતી)": "gu",
            "Marathi (मराठी)": "mr",
            "Tamil (தமிழ்)": "ta",
            "Telugu (తెలుగు)": "te",
            "Spanish (Español)": "es",
            "French (Français)": "fr",
            "Chinese (中文)": "zh-CN",
            "Arabic (العربية)": "ar"
        }
        
        lang_var = tk.StringVar(value="English")
        lang_cb = ttk.Combobox(header_frame, textvariable=lang_var, values=list(lang_map.keys()), state="readonly", width=25)
        lang_cb.pack(side=tk.LEFT, padx=10)
        
        expl_text = tk.Text(explanation_panel.content, bg="#F9FBE7", font=("Segoe UI", 12), fg="#33691E", wrap=tk.WORD, height=8, relief=tk.FLAT, padx=15, pady=15)
        expl_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        base_explanation = (
            f"Here is a simple summary for the stock: {self.current_ticker}\n\n"
            f"1. Profit & Loss: If you invested in this stock during the given timeframe, your return would be {pnl['return_pct']:.2f}%. "
            f"Its best single day saw a {pnl['best_day_return']:.2f}% gain, while the worst day had a {pnl['worst_day_return']:.2f}% drop.\n\n"
            f"2. Risk Profile: The risk level is rated as {risk.get('risk_level', 'Unknown')} ({risk.get('risk_score', 0)}/100). "
            f"The price fluctuates by about {risk['volatility']:.2f}%, and the biggest historic drop from its peak was {risk['max_drawdown']:.2f}%.\n\n"
            f"3. AI Prediction & Market Sentiment: Our AI model predicts that the stock price could change by {growth:.2f}% over the next year. "
            f"Currently, the news sentiment around this stock is '{sentiment.get('sentiment', 'Neutral')}'.\n\n"
            f"4. Final Verdict: {rec}. {rec_exp}"
        )
        
        expl_text.insert(tk.END, base_explanation)
        expl_text.config(state=tk.DISABLED)
        
        def _translate_explanation(event):
            selected_lang = lang_map[lang_var.get()]
            if selected_lang == "en":
                expl_text.config(state=tk.NORMAL)
                expl_text.delete("1.0", tk.END)
                expl_text.insert(tk.END, base_explanation)
                expl_text.config(state=tk.DISABLED)
                return
            
            expl_text.config(state=tk.NORMAL)
            expl_text.delete("1.0", tk.END)
            expl_text.insert(tk.END, "Translating... Please wait. (अनुवाद हो रहा है...)")
            expl_text.config(state=tk.DISABLED)
            self.root.update()
            
            def do_translation():
                try:
                    from deep_translator import GoogleTranslator
                    translated = GoogleTranslator(source='en', target=selected_lang).translate(base_explanation)
                    expl_text.config(state=tk.NORMAL)
                    expl_text.delete("1.0", tk.END)
                    expl_text.insert(tk.END, translated)
                    expl_text.config(state=tk.DISABLED)
                except Exception as e:
                    expl_text.config(state=tk.NORMAL)
                    expl_text.delete("1.0", tk.END)
                    expl_text.insert(tk.END, f"Error during translation: {str(e)}\n\nPlease ensure you have an active internet connection.")
                    expl_text.config(state=tk.DISABLED)
            
            # Run translation in a brief thread just to keep UI somewhat responsive
            import threading
            threading.Thread(target=do_translation, daemon=True).start()

        lang_cb.bind("<<ComboboxSelected>>", _translate_explanation)

    def _on_chart_switch(self, event=None):
        if self.df is not None:
            self._update_main_chart()

    def _update_main_chart(self):
        # Clear existing content in main panel
        for w in self.panel_main.content.winfo_children():
            w.destroy()
            
        chart_type = self.chart_type_var.get()
        ticker = self.current_ticker
        if not ticker:
            return
        
        if chart_type == "2D Price Trend":
            fig = self.visualizer.create_chart(self.df, ticker_name=ticker)
            self._embed_figure(fig, self.panel_main.content, toolbar=False)
        elif chart_type == "3D Price/Volume":
            fig = self.visualizer.create_3d_chart(self.df, ticker_name=ticker)
            self._embed_figure(fig, self.panel_main.content, toolbar=True)
        elif chart_type == "Return Distribution":
            fig = self.visualizer.create_distribution_chart(self.df, ticker_name=ticker)
            self._embed_figure(fig, self.panel_main.content, toolbar=False)
        elif chart_type == "Correlation Heatmap":
            fig = self.visualizer.create_correlation_heatmap(self.df, ticker_name=ticker)
            self._embed_figure(fig, self.panel_main.content, toolbar=False)
        elif chart_type == "Performance Comparison":
            comp = self.compare_ticker
            if comp and comp in self.datasets:
                df2 = self._get_filtered_df(comp)
                if df2 is not None and not df2.empty:
                    fig = self.visualizer.create_comparison_chart(self.df, ticker, df2, comp)
                    self._embed_figure(fig, self.panel_main.content, toolbar=False)
                else:
                    tk.Label(self.panel_main.content, text="Selected comparison stock data is empty for the current time frame.", bg="white").pack()
            else:
                tk.Label(self.panel_main.content, text="Please select a valid stock in 'Compare With' dropdown.", bg="white").pack()

    def _embed_figure(self, fig, parent, toolbar=False):
        canvas = FigureCanvasTkAgg(fig, master=parent)
        canvas.draw()
        canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        
        if toolbar:
            # Add Matplotlib Toolbar for 3D interaction (and zooming)
            tb_frame = tk.Frame(parent, bg="white")
            tb_frame.pack(side=tk.BOTTOM, fill=tk.X)
            tb = NavigationToolbar2Tk(canvas, tb_frame)
            tb.update()
            tb.pack(side=tk.BOTTOM, fill=tk.X)

if __name__ == "__main__":
    root = tk.Tk()
    app = StockApp(root)
    root.mainloop()

