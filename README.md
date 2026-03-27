# 🌐 Network Tools Dashboard

> **A professional web-based dashboard for network planning, subnetting, VLAN design, and simulated network monitoring — built with Python, Streamlit, and MySQL.**

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://your-app-name.streamlit.app)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)](https://www.python.org/)
[![MySQL](https://img.shields.io/badge/database-MySQL-orange)](https://www.mysql.com/)

---

## 📋 Project Description

This dashboard provides four core networking tools for engineers, students, and IT consultants:

| Tool | Description |
|------|-------------|
| **Subnet Calculator** | Input any IP + CIDR and instantly see network address, broadcast, usable range, host counts, subnet mask, wildcard mask, and IP class |
| **IP Address Planner (VLSM)** | Allocate up to 5 department subnets from a base network using Variable Length Subnet Masking |
| **VLAN Designer** | Generate Cisco IOS-style VLAN configuration snippets with port assignments |
| **Network Monitoring** | Simulated live device stats with auto-refresh, gauges, and traffic charts |

All tools include **user authentication** (register/login with bcrypt), **persistent save history** per user stored in MySQL, **CSV export**, and a **polished dark-theme UI**.

---

## 🚀 Local Run Instructions

### Prerequisites
- Python 3.11+
- MySQL 8.0+ running locally (or a remote host)

### 1 · Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/network-tools-dashboard.git
cd network-tools-dashboard
```

### 2 · Create and activate virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac / Linux
source venv/bin/activate
```

### 3 · Install dependencies
```bash
pip install -r requirements.txt
```

### 4 · Set up MySQL database
Open MySQL Workbench (or the `mysql` CLI) and run:
```bash
mysql -u root -p < database/setup.sql
```
This creates `network_tools_db`, the `app_user` account, and both tables.  
**Remember to set your own strong password** inside `setup.sql` before running it.

### 5 · Configure environment variables
```bash
# Copy the example .env and fill in your credentials
cp .env.example .env
```
Edit `.env`:
```
DB_HOST=localhost
DB_USER=app_user
DB_PASSWORD=YourStrongPassword123!
DB_NAME=network_tools_db
DB_PORT=3306
```

### 6 · Run the app
```bash
streamlit run app.py
```

The app opens at **http://localhost:8501** ✅

---

## ☁️ Deployment to Streamlit Cloud (Free Live Demo)

### Step 1 · Push to GitHub
```bash
git init
git add .
git commit -m "Initial commit – Network Tools Dashboard"
git remote add origin https://github.com/YOUR_USERNAME/network-tools-dashboard.git
git push -u origin main
```
> Make sure `.env` and `.streamlit/secrets.toml` are in your `.gitignore` (they already are in this repo).

### Step 2 · Create a free MySQL database (for cloud)
Choose one free provider:
- **db4free.net** – completely free, 200 MB, MySQL 8
- **PlanetScale** – generous free tier, MySQL-compatible
- **Railway.app** – free tier with MySQL plugin
- **Aiven.io** – free tier MySQL

Create the database and run `database/setup.sql` on it.

### Step 3 · Deploy on Streamlit Cloud
1. Go to **[share.streamlit.io](https://share.streamlit.io)** and sign in with GitHub.
2. Click **New app**.
3. Select your repository, branch `main`, and main file `app.py`.
4. Click **Advanced settings** → **Secrets**.
5. Paste the following (replace with your cloud DB credentials):
   ```toml
   [db]
   host     = "your-cloud-mysql-host"
   user     = "app_user"
   password = "YourCloudPassword"
   database = "network_tools_db"
   port     = 3306
   ```
6. Click **Deploy!**

### Step 4 · Get your live URL
After ~60 seconds you will receive a public URL like:  
`https://your-username-network-tools-dashboard.streamlit.app`

This is your **live demo link** for your résumé and freelance clients. 🎉

---

## 🗂 Project Structure

```
network-tools-dashboard/
├── app.py                      # Main Streamlit application
├── requirements.txt            # Python dependencies
├── .env.example                # Local env template (copy → .env)
├── .gitignore
├── README.md
├── database/
│   ├── __init__.py
│   ├── setup.sql               # MySQL schema + user creation
│   └── connection.py           # DB connection with secrets fallback
└── utils/
    ├── __init__.py
    ├── auth.py                 # Register / login / calculation CRUD
    ├── network_tools.py        # Subnet, VLSM, VLAN logic
    └── monitoring.py           # Simulated device/traffic data
```

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend / UI | Streamlit |
| Backend logic | Python 3.11+ |
| Network math | `ipaddress` (stdlib) |
| Database | MySQL 8 via `mysql-connector-python` |
| Password hashing | `bcrypt` |
| Data tables | `pandas` |
| Charts & gauges | `plotly` |
| Deployment | Streamlit Cloud (free) |

---

## 📄 License

MIT – free for personal and commercial use.

---

## 📌 Resume Bullet

> "Created and deployed interactive web dashboard for network planning & subnetting using Python + MySQL; live demo used for client consultations."
