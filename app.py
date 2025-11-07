import streamlit as st
import yfinance as yf
import backtrader as bt
import pandas as pd

# ========== STRATEGY ==========
class SMAStrategy(bt.Strategy):
    def __init__(self):
        self.sma = bt.indicators.SimpleMovingAverage(self.data.close, period=20)

    def next(self):
        if not self.position and self.data.close[0] > self.sma[0]:
            self.buy()
        elif self.position and self.data.close[0] < self.sma[0]:
            self.sell()

# ========== STREAMLIT UI ==========
st.set_page_config(page_title="Algo Backtester", page_icon="📈", layout="centered")
st.title("📈 Algo Backtester Dashboard")
st.sidebar.header("⚙️ Settings")

# User Inputs
ticker = st.sidebar.text_input("Enter Ticker (e.g., INFY.NS, ^NSEI):", "^NSEI")
period_option = st.sidebar.selectbox(
    "Select Time Period",
    ["3mo", "6mo", "1y", "2y", "5y", "10y", "max"],
    index=2
)

# ========== DATA LOADER (ROBUST) ==========
def load_data(ticker, period):
    st.write(f"Fetching {period} of data for {ticker}...")
    result = yf.download(ticker, period=period, interval="1d", progress=False)

    # --- Handle tuple return ---
    if isinstance(result, tuple):
        data = result[0]
    else:
        data = result

    # --- Ensure it's a proper DataFrame ---
    if not isinstance(data, pd.DataFrame):
        data = pd.DataFrame(data)

    # --- Clean up DataFrame ---
    data = data.copy()
    data.dropna(inplace=True)

    # --- Handle multi-index columns (fix Backtrader bug) ---
    if isinstance(data.columns, pd.MultiIndex):
        data.columns = data.columns.get_level_values(0)

    # --- Rename columns if needed ---
    rename_map = {
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Adj Close": "adj_close",
        "Volume": "volume"
    }
    data.rename(columns=rename_map, inplace=True)

    return data

# ========== BACKTEST RUN ==========
if st.sidebar.button("🚀 Run Backtest"):
    st.info("Fetching data and running backtest... Please wait.")

    # Automatically add NSE suffix if missing
    if not ticker.endswith(".NS") and not ticker.startswith("^"):
        ticker = ticker + ".NS"

    data = load_data(ticker, period_option)

    if data.empty:
        st.error("❌ No data found. Try another ticker symbol like TCS.NS or INFY.NS.")
    else:
        cerebro = bt.Cerebro()
        bt_data = bt.feeds.PandasData(dataname=data)
        cerebro.adddata(bt_data)
        cerebro.addstrategy(SMAStrategy)
        cerebro.broker.set_cash(100000)

        start_val = cerebro.broker.getvalue()
        cerebro.run()
        end_val = cerebro.broker.getvalue()

        profit = end_val - start_val
        pct_return = (profit / start_val) * 100

        st.success(f"✅ Backtest Complete for **{ticker}** ({period_option})")
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Starting Value", f"₹{start_val:,.2f}")
        col2.metric("Ending Value", f"₹{end_val:,.2f}")
        col3.metric("Profit/Loss", f"₹{profit:,.2f}")
        col4.metric("Return (%)", f"{pct_return:.2f}%")

        st.write("📊 **Price Chart Preview:**")
        st.line_chart(data["close"])

        st.caption("Strategy: Buy when price > 20-day SMA, sell when price < 20-day SMA.")
