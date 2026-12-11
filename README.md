# 🌫️ Nepal Air Quality Predictor
### Kathmandu AQI Forecasting Dashboard

Real-time air quality monitoring, Prophet-powered forecasting, and Telegram alerts for Kathmandu, Nepal.

https://kathmandu-aqi.streamlit.app/

---

## Features

- 📈 **AQI Forecast** — Facebook Prophet 7–14 day predictions with confidence intervals
- 🗺️ **Station Map** — All 4 Kathmandu monitoring stations on an interactive map
- ⏰ **Hourly Heatmap** — Rush hour pollution patterns by day and hour
- 🌤️ **Weather Integration & Correlation Analysis** — 7-day forecast + historical weather from Open-Meteo with live Pearson ($r$) & Spearman ($\rho$) AQI correlation matrix, OLS scatter plots, and rainy vs. dry day diagnostics (kept outside the univariate Prophet model)

### Open-Meteo Weather–AQI Correlation Summary (365 Days, Kathmandu)

Generated via `python weather_aqi_correlation.py` (saved to `correlation_results.json`; weather features are analyzed for diagnostics only and kept out of the univariate Prophet model):

| Weather Variable | Pearson r | Spearman ρ | p-value |
|---|---:|---:|---:|
| Min Temperature (°C) | -0.7131 | -0.7293 | < 0.0001 |
| Max Temperature (°C) | -0.6041 | -0.5996 | < 0.0001 |
| Previous-Day Precipitation (mm) | -0.5943 | -0.6766 | < 0.0001 |
| Precipitation (mm) | -0.5842 | -0.6676 | < 0.0001 |
| Max Wind Speed (km/h) | +0.2934 | +0.3528 | < 0.0001 |

- **Rain washout effect (>5 mm):** Rainy days (`n = 146`) averaged **90.04 US AQI** vs. **134.06 US AQI** on dry days (`n = 219`), a **-32.84%** reduction.

---

## Quick Start (Local)

```bash
git clone https://github.com/YOUR_USERNAME/kathmandu-aqi.git
cd kathmandu-aqi
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux
pip install -r requirements.txt
streamlit run kathmandu_aqi_dashboard.py

# Optional: run standalone 365-day Open-Meteo weather–AQI correlation analysis
python weather_aqi_correlation.py
```

---

## Setting Up Secrets (Local)

Create `.streamlit/secrets.toml` (already in `.gitignore` — safe):

```toml
AQICN_TOKEN    = "your_token"      # https://aqicn.org/data-platform/token/
TELEGRAM_TOKEN = "your_bot_token"  # from @BotFather
TELEGRAM_CHAT  = "your_chat_id"    # numeric ID — see guide below
```

---

## 🚀 Deploy to Streamlit Cloud (Free)

### Step 1 — Push to GitHub

```bash
cd C:\Projects\kathmandu-aqi

git init
git add kathmandu_aqi_dashboard.py requirements.txt .gitignore .streamlit/config.toml
git commit -m "Initial commit — Kathmandu AQI Dashboard v3"

# Create a new repo on github.com first, then:
git remote add origin https://github.com/YOUR_USERNAME/kathmandu-aqi.git
git branch -M main
git push -u origin main
```

> ⚠️ Never `git add .streamlit/secrets.toml` — it's in `.gitignore` for a reason.

### Step 2 — Connect to Streamlit Cloud

1. Go to **[share.streamlit.io](https://share.streamlit.io)**
2. Sign in with your GitHub account
3. Click **"New app"**
4. Select:
   - Repository: `YOUR_USERNAME/kathmandu-aqi`
   - Branch: `main`
   - Main file: `kathmandu_aqi_dashboard.py`
5. Click **"Deploy"** — takes ~3 minutes

### Step 3 — Add Secrets on Streamlit Cloud

1. In your deployed app, click **⋮ menu → Settings → Secrets**
2. Paste this (with your real values):

3. Click **Save** — app restarts automatically

Your app is now live at `https://your-app-name.streamlit.app` 🎉

---


## Tech Stack

| Component | Technology |
|-----------|-----------|
| UI & hosting | Streamlit + Streamlit Cloud |
| AQI data | AQICN API |
| Weather | Open-Meteo API (free, no key) |
| Forecasting | Facebook Prophet |
| Charts | Plotly |
| Alerts | Telegram Bot API |
| Language | Python 3.12 |

---

## Project Structure

```
kathmandu-aqi/
├── kathmandu_aqi_dashboard.py   # Main Streamlit dashboard (includes Tab 4 weather correlation)
├── weather_aqi_correlation.py   # Standalone 365-day Open-Meteo weather–AQI correlation script
├── requirements.txt             # Dependencies
├── .gitignore                   # Keeps secrets safe
├── .streamlit/
│   ├── config.toml              # Theme & server config
│   └── secrets.toml             # Local secrets (NOT committed)
└── README.md                    # This file
```

---

## Roadmap

- [ ] Real historical data pipeline (SQLite)
- [ ] Weather regressors in Prophet model
- [ ] Festival/event calendar (Dashain, Tihar)
- [ ] WhatsApp alerts via Twilio
- [ ] Weekly PDF report export

---

Built for Kathmandu 🇳🇵 — contributions welcome.
