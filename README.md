# 🎓 HelpDesk AI — Student Support Ticket System v2

> AI-powered student support platform built with Flask, SQLite, and Groq AI. Features smart ticket routing, AI chatbot, real-time tracking, staff management, and a fully public-facing website.

---

## 📋 Table of Contents

1. [Features Overview](#features-overview)
2. [Tech Stack](#tech-stack)
3. [Project Structure](#project-structure)
4. [Local Setup (Development)](#local-setup-development)
5. [Default Login Credentials](#default-login-credentials)
6. [All Pages & Functionality](#all-pages--functionality)
7. [Deployment Guide](#deployment-guide)
   - [Railway (Recommended)](#option-1-railway-recommended--free)
   - [Render](#option-2-render-free)
   - [VPS / Ubuntu Server](#option-3-vps--ubuntu-server)
   - [PythonAnywhere](#option-4-pythonanywhere-free)
8. [Environment Variables](#environment-variables)
9. [Database Schema](#database-schema)
10. [API Endpoints](#api-endpoints)
11. [New Features in v2](#new-features-in-v2)
12. [Troubleshooting](#troubleshooting)

---

## ✨ Features Overview

### 🌐 Public Pages
- **Landing Page** — Hero, feature highlights, stats bar, announcements, portal cards
- **About Us** — Live system stats, department directory, how-it-works guide
- **Contact Us** — Contact form (messages saved to DB for admin review), FAQ accordion, department contacts

### 👨‍🎓 Student Portal
- Register using college-issued Student ID (admin must pre-register the ID)
- Submit support tickets with title, description, category, and priority
- **AI Analysis** — Click "Analyze with AI" before submitting to get an AI suggestion
- **Smart Auto-Assignment** — System routes ticket to least-loaded staff in the correct department
- Track ticket status in real time (Open → In Progress → Resolved → Closed)
- Reply to staff via the comment thread
- **Rate Tickets** — Submit a 1–5 star rating + optional comment after resolution
- View My Profile — student info, ticket statistics, average rating given
- Access announcements on dashboard
- AI Chatbot — 24/7 conversational assistant

### 👷 Staff Portal
- View all assigned tickets, sorted by priority (High first)
- **Department Ticket Pool** — Claim unassigned tickets from your department
- Update ticket status with a note/response
- Post internal notes (hidden from students)
- View full comment thread per ticket

### 🔐 Admin Portal
- **Dashboard** — Live stats: total tickets, open, in-progress, resolved, avg resolution time, avg satisfaction rating, charts by category/status/priority
- **AI Insights** — AI-generated analysis of current ticket patterns
- **All Tickets** — Filter by status, category, priority; search by title/number
- **Assign Ticket (FIXED)** — Change both department AND staff from view ticket page; staff dropdown filters by selected department
- **Student Registry** — Add/delete pre-registered student records
- **Staff Management** — Add staff, **Assign/Change Department (FIXED)**, reset passwords, activate/deactivate, delete
- **Announcements** — Post, toggle visibility, delete announcements shown to students
- **Contact Messages** — View all messages submitted via the Contact Us page; one-click email reply

---

## 🛠 Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.9+ / Flask 3.x |
| Database | SQLite (via `sqlite3`) |
| AI | Groq API (llama3-8b-8192) |
| Frontend | Bootstrap 5.3, Bootstrap Icons, Chart.js |
| Fonts | Space Grotesk, JetBrains Mono (Google Fonts) |
| Auth | Flask session (server-side) |
| Deployment | WSGI-compatible (Gunicorn recommended) |

---

## 📁 Project Structure

```
student_support_v2/
├── run.py                          # Entry point
├── requirements.txt                # Python dependencies
├── .env.example                    # Environment variables template
├── instance/
│   └── support.db                  # SQLite database (auto-created)
└── app/
    ├── __init__.py                 # App factory + DB init + seed data
    ├── ai_utils.py                 # Groq AI integration
    ├── auth_helpers.py             # Login decorators
    ├── blueprints/
    │   ├── __init__.py
    │   ├── main.py                 # Landing, About, Contact routes
    │   ├── auth.py                 # Login, Register, Logout
    │   ├── student.py              # Student dashboard, tickets, profile, rating
    │   ├── staff.py                # Staff dashboard, claim tickets, update
    │   ├── admin.py                # Admin dashboard, staff mgmt, announcements
    │   └── ai_api.py               # AI analyze + chatbot API endpoints
    └── templates/
        ├── base.html               # Unified base (sidebar for auth, navbar for public)
        ├── landing.html            # Home page
        ├── main/
        │   ├── about.html          # About Us page
        │   └── contact.html        # Contact Us page
        ├── auth/
        │   ├── login.html
        │   └── register.html
        ├── admin/
        │   ├── dashboard.html
        │   ├── tickets.html
        │   ├── view_ticket.html    # Fixed assignment panel
        │   ├── staff.html          # Fixed department assignment modal
        │   ├── students.html
        │   ├── announcements.html
        │   └── contacts.html
        ├── staff/
        │   ├── dashboard.html      # Includes unassigned ticket pool
        │   └── view_ticket.html
        └── student/
            ├── dashboard.html      # Includes announcements panel
            ├── new_ticket.html     # With AI analyze button
            ├── view_ticket.html    # With star rating
            ├── profile.html
            └── chatbot.html
```

---

## 💻 Local Setup (Development)

### Prerequisites
- Python 3.9 or higher
- pip
- (Optional) Groq API key for AI features — get free at https://console.groq.com

### Step 1 — Clone / Extract

```bash
unzip student_support_v2.zip
cd student_support_v2
```

### Step 2 — Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4 — Configure Environment

```bash
cp .env.example .env
```

Edit `.env`:
```
SECRET_KEY=your-very-secret-random-key-here
GROQ_API_KEY=your-groq-api-key-here
```

> **Note:** The app works without `GROQ_API_KEY` — AI features will gracefully return fallback messages.

### Step 5 — Run the App

```bash
python run.py
```

Visit: **http://localhost:5000**

The database is created automatically with seed data on first run.

---

## 🔑 Default Login Credentials

| Role | Email | Password |
|------|-------|----------|
| Admin | `admin@college.edu` | `admin123` |
| Staff (Tech) | `tech@college.edu` | `staff123` |
| Staff (Hostel) | `hostel@college.edu` | `staff123` |
| Staff (Academic) | `academic@college.edu` | `staff123` |

### Default Student IDs (for registration)
Register at `/auth/register` using one of these IDs:

| Student ID | Name | Branch | Room |
|-----------|------|--------|------|
| STU001 | Aarav Sharma | CSE | A-101 |
| STU002 | Priya Patel | ECE | B-202 |
| STU003 | Rohan Mehta | ME | C-303 |
| STU004 | Sneha Roy | CSE | A-105 |
| STU005 | Amit Kumar | Civil | B-210 |

---

## 📄 All Pages & Functionality

### Public Pages (no login required)

| URL | Page | Description |
|-----|------|-------------|
| `/` | Landing | Hero, features, announcements, portal cards |
| `/about` | About Us | Stats, departments, mission, how it works |
| `/contact` | Contact Us | Contact form, department contacts, FAQ |
| `/auth/login` | Login | Tabbed login for Student / Staff / Admin |
| `/auth/register` | Register | Student registration with Student ID validation |

### Student Pages (`/student/...`)

| URL | Page | Description |
|-----|------|-------------|
| `/student/` | Dashboard | Ticket list + stats + announcements + quick actions |
| `/student/tickets/new` | New Ticket | Submit form with AI analyze + category routing |
| `/student/tickets/<id>` | View Ticket | Full detail, comments, star rating for resolved tickets |
| `/student/tickets/<id>/comment` | POST | Add reply to ticket |
| `/student/tickets/<id>/rate` | POST | Submit 1–5 star rating after resolution |
| `/student/chatbot` | AI Chatbot | Conversational AI support chat |
| `/student/profile` | Profile | Student info, ticket stats, rating history |

### Staff Pages (`/staff/...`)

| URL | Page | Description |
|-----|------|-------------|
| `/staff/` | Dashboard | Assigned tickets (priority-sorted) + department pool |
| `/staff/tickets/<id>` | View Ticket | Full detail + update status + add note |
| `/staff/tickets/<id>/update` | POST | Update status / post comment |
| `/staff/tickets/claim/<id>` | POST | Claim unassigned ticket from department pool |

### Admin Pages (`/admin/...`)

| URL | Page | Description |
|-----|------|-------------|
| `/admin/` | Dashboard | KPI stats, charts, AI insights, recent tickets |
| `/admin/tickets` | All Tickets | Filterable/searchable ticket list |
| `/admin/tickets/<id>` | View Ticket | Full detail + assign department + assign staff + comment |
| `/admin/tickets/<id>/assign` | POST | Update department and/or staff assignment |
| `/admin/tickets/<id>/comment` | POST | Add admin comment |
| `/admin/students` | Student Registry | Add / delete pre-registered student IDs |
| `/admin/staff` | Staff Management | Add staff, assign department (FIXED), reset pwd, toggle, delete |
| `/admin/staff/assign-department` | POST | Change a staff member's department |
| `/admin/staff/add` | POST | Add new staff member |
| `/admin/staff/reset-password` | POST | Reset staff password |
| `/admin/staff/toggle/<id>` | POST | Activate / deactivate staff |
| `/admin/staff/delete/<id>` | POST | Delete staff (only if no assigned tickets) |
| `/admin/announcements` | Announcements | Post / hide / delete announcements |
| `/admin/contacts` | Contact Inbox | View + reply (via email link) + delete contact messages |
| `/admin/api/chart-data` | JSON API | Chart data for dashboard (category, status, priority, weekly) |

---

## 🚀 Deployment Guide

### Option 1: Railway (Recommended — Free)

Railway offers free hosting with automatic deployments.

**Step 1** — Push to GitHub:
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/helpdesk-ai.git
git push -u origin main
```

**Step 2** — Go to https://railway.app → New Project → Deploy from GitHub → Select your repo

**Step 3** — Add environment variables in Railway dashboard:
```
SECRET_KEY=your-secret-key
GROQ_API_KEY=your-groq-key
```

**Step 4** — Add a `Procfile` in the project root:
```
web: gunicorn run:app
```

**Step 5** — Railway auto-detects Python and deploys. Your app gets a public URL like `https://your-app.up.railway.app`

> **Note for SQLite on Railway:** SQLite data resets on redeploy (ephemeral filesystem). For persistent data, upgrade to Railway's PostgreSQL plugin or use a managed DB.

---

### Option 2: Render (Free)

**Step 1** — Push to GitHub (same as above)

**Step 2** — Go to https://render.com → New → Web Service → Connect GitHub repo

**Step 3** — Configure:
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn run:app`
- **Environment:** Python 3

**Step 4** — Add environment variables:
```
SECRET_KEY=your-secret-key
GROQ_API_KEY=your-groq-key
```

**Step 5** — Deploy. Render gives you a free `https://your-app.onrender.com` URL.

> **Persistent disk:** In Render, add a Disk (Persistent Storage) mounted at `/app/instance` to keep SQLite data across deploys.

---

### Option 3: VPS / Ubuntu Server

For full control (e.g. DigitalOcean, Linode, AWS EC2):

**Step 1** — SSH into your server and install dependencies:
```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv nginx -y
```

**Step 2** — Upload your project:
```bash
scp -r student_support_v2/ user@your-server-ip:/var/www/helpdesk/
```

**Step 3** — Set up the app:
```bash
cd /var/www/helpdesk
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt gunicorn
cp .env.example .env
nano .env   # Fill in SECRET_KEY and GROQ_API_KEY
```

**Step 4** — Create systemd service at `/etc/systemd/system/helpdesk.service`:
```ini
[Unit]
Description=HelpDesk AI Flask App
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/helpdesk
Environment="PATH=/var/www/helpdesk/venv/bin"
EnvironmentFile=/var/www/helpdesk/.env
ExecStart=/var/www/helpdesk/venv/bin/gunicorn -w 4 -b 127.0.0.1:5000 run:app

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable helpdesk
sudo systemctl start helpdesk
```

**Step 5** — Configure Nginx at `/etc/nginx/sites-available/helpdesk`:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/helpdesk /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

**Step 6** — (Optional) Add HTTPS with Certbot:
```bash
sudo apt install certbot python3-certbot-nginx -y
sudo certbot --nginx -d your-domain.com
```

---

### Option 4: PythonAnywhere (Free)

**Step 1** — Sign up at https://www.pythonanywhere.com

**Step 2** — Open a Bash console and run:
```bash
git clone https://github.com/YOUR_USERNAME/helpdesk-ai.git
cd helpdesk-ai
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

**Step 3** — Go to **Web** tab → Add a new web app → Manual configuration → Python 3.10

**Step 4** — Set:
- **Source code:** `/home/YOUR_USERNAME/helpdesk-ai`
- **Virtualenv:** `/home/YOUR_USERNAME/helpdesk-ai/venv`
- **WSGI file:** Edit the WSGI file to contain:

```python
import sys
import os

path = '/home/YOUR_USERNAME/helpdesk-ai'
if path not in sys.path:
    sys.path.append(path)

os.environ['SECRET_KEY'] = 'your-secret-key'
os.environ['GROQ_API_KEY'] = 'your-groq-key'

from run import app as application
```

**Step 5** — Reload the web app. Your site is live at `https://YOUR_USERNAME.pythonanywhere.com`

---

## 🔧 Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | ✅ Yes | Flask session encryption key. Use a long random string. |
| `GROQ_API_KEY` | ⚡ Optional | Groq API key for AI features. Get free at console.groq.com |

Generate a secure `SECRET_KEY`:
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

---

## 🗄 Database Schema

The SQLite database at `instance/support.db` is auto-created on first run.

| Table | Purpose |
|-------|---------|
| `users` | All accounts (student, staff, admin) |
| `student_records` | Pre-registered student IDs managed by admin |
| `student_profiles` | Profile data linked after registration |
| `departments` | 6 support departments with email/phone |
| `staff` | Staff linked to users + departments |
| `tickets` | All support tickets with status, priority, rating |
| `comments` | Ticket comments (public or internal) |
| `announcements` | Admin announcements shown on dashboards |
| `contact_messages` | Messages from the Contact Us form |
| `ticket_attachments` | (Schema ready) Future file attachment support |

---

## 🔌 API Endpoints

### AI API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/ai/analyze` | POST | Analyze ticket text, returns AI suggestion |
| `/ai/chat` | POST | Chatbot message endpoint |

### Admin Chart API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/admin/api/chart-data` | GET | Returns JSON: categories, statuses, priorities, weekly trend |

---

## ✅ New Features in v2

| Feature | Where |
|---------|-------|
| 🐛 **Fix: Assign Department to Staff** | Admin → Staff Management → Building icon |
| 🐛 **Fix: Ticket Department + Staff assignment** | Admin → View Ticket → "Assign Ticket" panel |
| 🌐 **About Us page** | `/about` — public page with stats, departments, how it works |
| 🌐 **Contact Us page** | `/contact` — form + FAQ + department contacts |
| 🔗 **Unified base.html** | Same design system for all pages (public + authenticated) |
| 📢 **Announcements system** | Admin posts → shown on landing + student dashboard |
| 📬 **Contact Inbox** | Admin reads all contact form messages, can email-reply |
| ⭐ **Ticket Rating** | Students rate resolved tickets 1–5 stars |
| 👤 **Student Profile page** | `/student/profile` — info + ticket stats |
| 📥 **Department Ticket Pool** | Staff can claim unassigned tickets from their department |
| ⚖️ **Load-balanced auto-assign** | New tickets assigned to staff with fewest open tickets |
| 📊 **Avg resolution time** | Shown on admin dashboard |
| 📊 **Avg satisfaction rating** | Shown on admin dashboard |
| 📈 **Weekly ticket trend** | Added to admin chart API |

---

## 🛠 Troubleshooting

### App won't start
```bash
# Check Python version (needs 3.9+)
python3 --version

# Reinstall dependencies
pip install -r requirements.txt

# Check for errors
python3 run.py
```

### Database errors / missing tables
Delete `instance/support.db` and restart — the app recreates it automatically:
```bash
rm instance/support.db
python run.py
```

### AI features not working
- Ensure `GROQ_API_KEY` is set in your `.env` file
- The app works without it — AI endpoints return fallback messages
- Get a free key at https://console.groq.com

### Staff can't see tickets
- Ensure the staff member has a department assigned (Admin → Staff Management → Building icon)
- Tickets auto-assign based on department category matching ticket category
- Staff can also claim unassigned tickets from their department pool

### Contact form not saving
- The `contact_messages` table is auto-created — if missing, delete `support.db` and restart
- Admin can view all messages at `/admin/contacts`

### Deployment: SQLite data lost on redeploy
SQLite uses the local filesystem. For cloud deployments:
- **Railway/Render**: Mount a persistent disk at `instance/` folder path
- **VPS**: Data persists naturally — just backup `instance/support.db` regularly
- **PythonAnywhere**: Files persist on their platform

---

## 📞 Support

For issues with this codebase, check:
1. Flask docs: https://flask.palletsprojects.com
2. Groq API docs: https://console.groq.com/docs
3. Bootstrap 5 docs: https://getbootstrap.com/docs/5.3

---

*HelpDesk AI v2 — Built for students, powered by AI*
