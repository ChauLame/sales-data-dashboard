# Streamlit Dashboard Package

Files included:
- app.py
- requirements.txt
- customers.csv
- orders.csv
- returns.csv
- customer_analysis_script.py (if available)

## Run locally
1. Open a terminal in this folder
2. Install dependencies:
   pip install -r requirements.txt
3. Start the app:
   streamlit run app.py

## Features
- Sidebar filters for region, category, and date range
- KPI cards
- Plotly charts:
  - Monthly sales over time
  - Total sales by region
  - Profit by category
  - Discount vs profit
  - Returned vs not returned orders
- Download filtered data as CSV
