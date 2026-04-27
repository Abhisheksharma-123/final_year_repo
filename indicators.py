import pandas as pd # pyre-ignore[21]
import numpy as np # pyre-ignore[21]

def calculate_sma(df, window):
    """
    Calculates Simple Moving Average (SMA).
    """
    return df['close'].rolling(window=window).mean()

def calculate_ema(df, window):
    """
    Calculates Exponential Moving Average (EMA).
    """
    return df['close'].ewm(span=window, adjust=False).mean()

def calculate_rsi(df, window=14):
    """
    Calculates Relative Strength Index (RSI).
    """
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()

    rs = gain / loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

def calculate_macd(df, fast=12, slow=26, signal=9):
    """
    Calculates MACD, Signal Line, and Histogram.
    """
    exp1 = df['close'].ewm(span=fast, adjust=False).mean()
    exp2 = df['close'].ewm(span=slow, adjust=False).mean()
    macd = exp1 - exp2
    signal_line = macd.ewm(span=signal, adjust=False).mean()
    histogram = macd - signal_line
    return macd, signal_line, histogram

def add_indicators(df):
    """
    Adds all technical indicators to the DataFrame.
    """
    df['sma_20'] = calculate_sma(df, 20)
    df['sma_50'] = calculate_sma(df, 50)
    df['ema_20'] = calculate_ema(df, 20)
    df['rsi'] = calculate_rsi(df)
    df['macd'], df['macd_signal'], df['macd_hist'] = calculate_macd(df)
    
    # Generate Buy/Sell Signals
    df['buy_signal'] = np.where((df['rsi'] < 30) & (df['sma_20'] > df['sma_50']), df['close'], np.nan)
    df['sell_signal'] = np.where(df['rsi'] > 70, df['close'], np.nan)
    
    return df

def calculate_pnl_metrics(df):
    """
    Calculates Profit & Loss metrics for the entire dataframe period.
    Returns a dictionary with Total P&L, Return %, Best Day, Worst Day.
    """
    if df.empty:
        return {}

    initial_price = df['close'].iloc[0]
    final_price = df['close'].iloc[-1]
    
    total_pnl = final_price - initial_price
    return_pct = (total_pnl / initial_price) * 100
    
    # Daily returns for best/worst day
    df['daily_return'] = df['close'].pct_change() * 100
    best_day = df.loc[df['daily_return'].idxmax()]
    worst_day = df.loc[df['daily_return'].idxmin()]
    
    return {
        'total_pnl': total_pnl,
        'return_pct': return_pct,
        'best_day_date': best_day.name.strftime('%Y-%m-%d'),
        'best_day_return': best_day['daily_return'],
        'worst_day_date': worst_day.name.strftime('%Y-%m-%d'),
        'worst_day_return': worst_day['daily_return']
    }

def predict_next_year(df):
    """
    Predicts stock price trend for the next 12 months (approx 252 trading days)
    using Simple Linear Regression on closing prices.
    Returns a DataFrame with future dates and predicted prices.
    """
    # Prepare data for regression
    df = df.copy()
    df['ordinal_date'] = df.index.map(pd.Timestamp.toordinal)
    
    x = df['ordinal_date'].values
    y = df['close'].values
    
    # Linear Regression (Polyfit degree 1)
    slope, intercept = np.polyfit(x, y, 1)
    
    # Generate future dates (next 1 year)
    last_date = df.index[-1]
    future_dates = pd.date_range(start=last_date + pd.Timedelta(days=1), periods=365, freq='B') # Business days
    future_ordinals = future_dates.map(pd.Timestamp.toordinal)
    
    predicted_prices = slope * future_ordinals + intercept
    
    # Calculate Confidence Intervals (approximate using standard error of residuals)
    residuals = y - (slope * x + intercept)
    std_err = np.std(residuals)
    
    # Using 1.96 for 95% confidence interval
    upper_bound = predicted_prices + (1.96 * std_err)
    lower_bound = predicted_prices - (1.96 * std_err)
    
    prediction_df = pd.DataFrame({
        'date': future_dates,
        'predicted_price': predicted_prices,
        'upper_bound': upper_bound,
        'lower_bound': lower_bound
    })
    prediction_df.set_index('date', inplace=True)
    
    expected_growth = ((predicted_prices[-1] - y[-1]) / y[-1]) * 100
    
    # Calculate a simple Accuracy metrics (R-squared proxy on historical fit)
    y_pred_hist = slope * x + intercept
    ss_res = np.sum((y - y_pred_hist) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)
    r2 = 1 - (ss_res / ss_tot)
    accuracy_pct = max(0, r2 * 100) # R2 as a percentage
    
    return prediction_df, expected_growth, accuracy_pct

def calculate_risk_metrics(df):
    """
    Calculates Risk metrics: Volatility, Max Drawdown, Risk-Reward Ratio.
    """
    # Volatility (Annualized standard deviation of daily returns)
    daily_returns = df['close'].pct_change()
    volatility = daily_returns.std() * np.sqrt(252) * 100 # Annualized %
    
    # Max Drawdown
    cumulative_returns = daily_returns.add(1).cumprod()
    peak = cumulative_returns.cummax()
    drawdown = (cumulative_returns - peak) / peak
    max_drawdown = drawdown.min() * 100 # Percentage
    
    # Risk-Reward Ratio (Simplified: Abs(Total Return) / Max Drawdown)
    total_return = (df['close'].iloc[-1] - df['close'].iloc[0]) / df['close'].iloc[0]
    risk_reward_ratio = abs(total_return) / abs(max_drawdown/100) if max_drawdown != 0 else 0
    
    # Unified Risk Score (0 to 100, where 100 is highest risk)
    # Volatility normalizer: >30% = max risk. Max drawdown normalizer: >50% = max risk.
    norm_vol = min(1.0, volatility / 30.0)
    norm_dd = min(1.0, abs(max_drawdown) / 50.0)
    risk_score = int((norm_vol * 0.6 + norm_dd * 0.4) * 100)
    
    # Risk Level Classification and Color Mapping
    if risk_score < 40:
        risk_level = "Low Risk"
        risk_color = "#388E3C" # Green
    elif 40 <= risk_score < 70:
        risk_level = "Medium Risk"
        risk_color = "#FBC02D" # Yellow
    else:
        risk_level = "High Risk"
        risk_color = "#D32F2F" # Red
        
    return {
        'volatility': volatility,
        'max_drawdown': max_drawdown,
        'risk_reward_ratio': risk_reward_ratio,
        'risk_level': risk_level,
        'risk_score': risk_score,
        'risk_color': risk_color
    }

def get_trading_recommendation(df):
    """
    Generates a Buy/Hold/Sell recommendation based on RSI, MACD, and Trend.
    """
    last_row = df.iloc[-1]
    rsi = last_row['rsi']
    macd = last_row['macd']
    macd_signal = last_row['macd_signal']
    
    # Determine Trend (SMA 20 vs SMA 50)
    trend = "Up" if last_row['sma_20'] > last_row['sma_50'] else "Down"
    
    score = 0
    reasons = []
    
    # RSI Logic
    if rsi < 30:
        score += 1
        reasons.append("RSI is Oversold (<30) -> Bullish")
    elif rsi > 70:
        score -= 1
        reasons.append("RSI is Overbought (>70) -> Bearish")
    else:
        reasons.append("RSI is Neutral")
        
    # MACD Logic
    if macd > macd_signal:
        score += 1
        reasons.append("MACD above Signal line -> Bullish")
    else:
        score -= 1
        reasons.append("MACD below Signal line -> Bearish")
        
    # Trend Logic
    if trend == "Up":
        score += 0.5
        reasons.append("Short-term trend (SMA20 > SMA50) is Up")
    else:
        score -= 0.5
        reasons.append("Short-term trend (SMA20 < SMA50) is Down")
        
    # Final Recommendation
    if score >= 1.5:
        recommendation = "BUY"
    elif score <= -1.5:
        recommendation = "SELL"
    else:
        recommendation = "HOLD"
        
    explanation = " and ".join(reasons)
        
    return recommendation, explanation

def get_news_sentiment(ticker_or_name="Stock"):
    """
    Mock functionality representing a News Sentiment Analysis engine.
    In a full implementation, this would fetch headlines and run NLP.
    """
    import random
    sentiments = ['Positive', 'Neutral', 'Negative']
    weights = [0.4, 0.4, 0.2] # slight positive bias typical in markets
    chosen = random.choices(sentiments, weights=weights, k=1)[0]
    
    mock_headlines = {
        'Positive': f"{ticker_or_name} hits new milestones, analysts raise targets.",
        'Neutral': f"{ticker_or_name} holds steady amid broader market consolidation.",
        'Negative': f"Concerns rise over {ticker_or_name} following recent sector downturns."
    }
    
    color_map = {'Positive': '#388E3C', 'Neutral': '#455A64', 'Negative': '#D32F2F'}
    
    return {
        'sentiment': chosen,
        'headline': mock_headlines[chosen],
        'color': color_map[chosen]
    }
