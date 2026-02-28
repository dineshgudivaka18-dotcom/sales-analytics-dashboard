# 📊 Sales Analytics Dashboard
### End-to-End Project: Python · SQL · HTML/CSS/JS

---

## 🚀 Live Dashboard
Open `index.html` in any browser — **no server needed**.

Deploy to GitHub Pages:
```
https://YOUR_USERNAME.github.io/sales-analytics-dashboard/
```

---

## 📁 Project Structure
```
sales-analytics-dashboard/
├── index.html                      ← 🌐 Interactive dashboard (deploy this)
├── 1_generate_and_clean_data.py    ← 🐍 Generate 5000-row dataset + clean
├── 2_sql_schema_and_kpis.sql       ← 🗄️  DB schema + KPI SQL queries
├── 3_load_sql_and_kpi_analysis.py  ← 🐍 Load CSV to SQL + charts
├── 4_powerbi_dax_measures.txt      ← 📊 Power BI DAX + layout guide
├── requirements.txt
└── README.md
```

---

## 📊 Dashboard Pages
| Page | Contents |
|------|---------|
| Overview | Revenue, Profit, Margin KPIs · Monthly trend · MoM Growth |
| Products | Top 10 products · Margin chart · Full table |
| Customers | Segments · RFM scoring · Revenue per customer |
| Regional | Region performance · Region×Channel matrix |

---

## 🐍 Python Setup
```bash
pip install -r requirements.txt
python 1_generate_and_clean_data.py   # creates sales_clean.csv
python 3_load_sql_and_kpi_analysis.py # load to DB + charts
```

---

## 🌐 GitHub Pages Deployment
```bash
git init
git add .
git commit -m "Sales Analytics Dashboard"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/sales-analytics-dashboard.git
git push -u origin main
# Then: Settings → Pages → Source: main → Save
```
