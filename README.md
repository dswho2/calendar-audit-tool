# Calendar Audit Tool

A full-stack application to analyze your Google Calendar meeting habits. Built with Django (Backend) and React/Vite (Frontend).

![Dashboard](dashboard.png)
![Focus Time Analysis](focus_time_analysis.png)

## Features
- **Google Authentication**: Secure sign-in with your Google account.
- **Calendar Sync**: Fetches your primary calendar events (last 3 months).
- **Smart Meeting Detection**: Confidence-based heuristic system that analyzes:
  - Attendee count (2+ = likely meeting)
  - Meeting links (Zoom, Google Meet, Teams, etc.)
  - Duration (15+ minutes weighted higher)
  - Keywords (interview, sync, standup, etc.)
  - Meeting type classification (Recruiting, 1:1, Standup, etc.)
- **Interactive Dashboard**: View key metrics like average meetings/week, top collaborators, and hours spent.
- **Real-time Updates**: Instantaneous sync via Server-Sent Events (SSE) with Google Calendar Push Notifications (Webhooks) and async background processing.

## Tech Stack
- **Backend**: Python 3.14, Django 5.0, Django REST Framework, PostgreSQL
- **Frontend**: React, TypeScript, Tailwind CSS, Vite
- **Infrastructure**: Docker (for Postgres), ngrok (for webhook tunneling)

---

## Quick Start - How to Run This App

**Prerequisites:** Docker Desktop running, Python 3.10+, Node.js 18+

### Initial Setup (First Time Only)
```bash
# 1. Create virtual environment and install dependencies
python -m venv venv
venv\Scripts\activate  # Windows (or: source venv/bin/activate on Mac/Linux)
pip install -r requirements.txt

# 2. Start PostgreSQL database
docker-compose up -d

# 3. Initialize database
reset_db.bat  # Windows (or: ./reset_db.sh on Mac/Linux)

# 4. Install frontend dependencies
cd frontend
npm install
cd ..

# 5. Configure .env file with Google credentials
# Set GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
# Set WEBHOOK_URL (get from ngrok in step below)
```

### Running the App (Every Time)

**You need 4 terminals/windows running simultaneously:**

#### Terminal 1: Database (Docker)
```bash
docker-compose up
```
*Keep this running. Alternatively, use `docker-compose up -d` to run in background.*

#### Terminal 2: Django Backend
```bash
# Make sure venv is activated
venv\Scripts\activate  # Windows (or: source venv/bin/activate)
python manage.py runserver
```
*Runs at http://localhost:8000*

#### Terminal 3: Background Task Worker
```bash
# Make sure venv is activated
venv\Scripts\activate  # Windows (or: source venv/bin/activate)
python manage.py process_tasks
```
*Required for webhooks and real-time updates to work*

#### Terminal 4: Frontend
```bash
cd frontend
npm run dev
```
*Runs at http://localhost:5173*

#### Terminal 5 (Optional): ngrok for Webhooks
```bash
ngrok http 8000
```
*Copy the HTTPS URL (e.g., `https://abc123.ngrok.io`) and set in `.env` as:*
```
WEBHOOK_URL=https://abc123.ngrok.io/api/webhook/calendar/
```
*Restart Django server after updating .env*

### After First Login
```bash
# Register webhooks (run once after authenticating with Google)
python manage.py register_webhook
```

### Access the App
Open http://localhost:5173 in your browser and sign in with Google.

---

## Detailed Setup Instructions

### 1. Prerequisites
- Docker & Docker Desktop (must be running)
- Python 3.10+
- Node.js 18+
- ngrok (optional, for webhook testing)

### 2. Google Cloud Console Setup

To use this app with real Google Calendar data, you need to set up OAuth 2.0 credentials in Google Cloud Console.

**Note:** You can skip this step when running in `APP_MODE=mock`. In mock mode, the app uses sample calendar data for demo purposes, but live updates and webhooks will not trigger without access to Google Calendar API. Mock mode is intended for exploring the dashboard and analytics without Google Calendar setup.


#### Steps:

1. **Go to Google Cloud Console**
   - Visit [https://console.cloud.google.com/](https://console.cloud.google.com/)
   - Create a new project or select an existing one

2. **Enable Google Calendar API**
   - Navigate to "APIs & Services" > "Library"
   - Search for "Google Calendar API"
   - Click "Enable"

3. **Configure OAuth Consent Screen**
   - Go to "APIs & Services" > "OAuth consent screen"
   - Select "External" user type (unless you have a Google Workspace)
   - Fill in required fields:
     - App name: "Calendar Audit Tool"
     - User support email: your email
     - Developer contact: your email
   - Add scopes:
     - `https://www.googleapis.com/auth/calendar.readonly`
     - `https://www.googleapis.com/auth/userinfo.email`
     - `openid`
   - Save and continue

4. **Create OAuth 2.0 Client ID**
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth client ID"
   - Application type: "Web application"
   - Name: "Calendar Audit Web Client"
   - **Authorized redirect URIs:** Add the following URL:
     ```
     http://localhost:5173/auth/callback
     ```
   - Click "Create"

5. **Save Your Credentials**
   - Copy the **Client ID** and **Client Secret**
   - You'll use these in the `.env` file as `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`

### 3. Environment Configuration

A `.env.example` file is provided in the root directory as a template. Copy it to `.env` and update with your values:

```bash
# Copy the example file
cp .env.example .env  # Mac/Linux
# or
copy .env.example .env  # Windows
```

Then edit `.env` with your configuration:
```env
# Django Secret Key
SECRET_KEY=django-insecure-change-me-in-production

# Debug Mode
DEBUG=True

# Allowed Hosts
ALLOWED_HOSTS=*

# Database Connection
DATABASE_URL=postgres://user:password@localhost:5432/calendar_audit_db

# Google OAuth Credentials (get from Google Cloud Console)
GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_CLIENT_SECRET=your-client-secret

# Webhook URL (use ngrok URL for local dev)
WEBHOOK_URL=https://your-ngrok-url.ngrok.io/api/webhook/calendar/

# App Mode - Set to 'mock' for demo without Google OAuth, or 'production' for real auth
APP_MODE=production
```

**APP_MODE Options:**
- `production` - Full Google OAuth authentication and real calendar data (default)
- `mock` - Demo mode with mock data, no Google credentials needed (ideal for interviews/demos)

### 4. Database Management

#### First-Time Setup
```bash
docker-compose up -d
reset_db.bat  # Windows
# or
./reset_db.sh  # Mac/Linux
```

#### Reset Database After Model Changes
Whenever you modify Django models, run:
```bash
reset_db.bat  # Windows
# or
./reset_db.sh  # Mac/Linux
```

The script automatically:
- Checks if Docker is running
- Starts database container if needed
- Removes old migration files
- Generates fresh migrations
- Applies them to the database

### 5. Backend Services

The backend requires **two processes** running simultaneously:

1. **Django Development Server** (`runserver`)
   - Handles HTTP requests (API endpoints)
   - Runs at http://localhost:8000

2. **Background Task Worker** (`process_tasks`)
   - Processes async tasks from webhooks
   - Required for real-time calendar updates
   - Must run continuously

### 6. Frontend Development

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at http://localhost:5173 and proxies API requests to Django backend.

### 7. Webhook Setup (For Real-Time Updates)

1. Start ngrok:
   ```bash
   ngrok http 8000
   ```

2. Copy the HTTPS URL (e.g., `https://abc123.ngrok.io`)

3. Update `.env`:
   ```env
   WEBHOOK_URL=https://abc123.ngrok.io/api/webhook/calendar/
   ```

4. Restart Django server

5. After logging in, register webhooks:
   ```bash
   python manage.py register_webhook
   ```

### 8. Usage Flow
1. Open http://localhost:5173
2. Click "Sign in with Google"
3. Authorize the app
4. View your dashboard with calendar metrics
5. Add/modify events in Google Calendar → Dashboard updates automatically (via webhooks + SSE)

---

## How It Works

### Architecture Overview

```
User → Frontend (React/SSE) ←→ Backend (Django) ←→ PostgreSQL
                ↑                      ↓
                |                  Background Worker
                |                  (process_tasks)
                |                      ↓
                └──────────────← Google Calendar API
                                     (Webhooks)
```

### Real-Time Updates Flow

1. **User authenticates** → Webhooks automatically registered with Google Calendar API
2. **SSE connection established** → Frontend maintains persistent connection to backend
3. **User modifies calendar** → Google sends push notification to webhook endpoint
4. **Webhook handler** → Queues async background task (`sync_calendar_bg`)
5. **Background worker** → Processes calendar sync, updates database
6. **SSE broadcast** → Backend notifies frontend via Server-Sent Events
7. **Frontend polling** → Dashboard polls for updated metrics until change detected
8. **UI updates** → Metrics refresh automatically (no manual sync needed)

**Key Components:**
- **SSEProvider** ([frontend/src/context/SSEContext.tsx](frontend/src/context/SSEContext.tsx)) - Persistent connection manager
- **Webhook handler** ([calendar_audit/api/views.py:89](calendar_audit/api/views.py#L89)) - Receives Google notifications
- **Background task** ([calendar_audit/tasks.py](calendar_audit/tasks.py)) - Async calendar sync
- **SSE manager** ([calendar_audit/sse.py](calendar_audit/sse.py)) - Real-time event broadcasting
- **Meeting logic** ([calendar_audit/services/google_calendar_service.py:125](calendar_audit/services/google_calendar_service.py#L125)) - Heuristic scoring

### Meeting Detection (Confidence-Based Heuristics)
The system uses a scoring algorithm to determine if a calendar event is a meeting:

| Factor | Score | Logic |
|--------|-------|-------|
| **Duration** | +2 | Event is 15+ minutes |
| | +1 | Event is 30+ minutes |
| **Attendees** | +3 | 2+ attendees |
| | +1 | 3+ attendees |
| | +1 | 5+ attendees |
| **Meeting Links** | +2 | Contains Zoom/Meet/Teams/Webex link |
| **Keywords** | +1 | Title has "call", "sync", "standup", "meeting", etc. |
| **Recruiting** | +2 | Contains "interview", "recruiting", "hiring", "candidate" |
| **All-Day Events** | -5 | Penalty (usually holidays/reminders) |

**Threshold:** Score ≥ 4 = Classified as Meeting

---

## Development Notes

### Database Management

#### Quick Reset After Model Changes
```bash
reset_db.bat  # Windows
./reset_db.sh # Mac/Linux
```

**Important:** Docker must be running first! The script checks automatically and will warn you if not.

### Background Task Worker

The `process_tasks` command **must run continuously** for webhooks and real-time updates to work. It polls the database for queued tasks and executes them asynchronously.

**What happens if it's not running?**
- Webhooks will queue tasks but they won't process
- Calendar changes won't sync automatically
- SSE events won't trigger
- You'll need to manually click "Sync Calendar"

### SSE (Server-Sent Events) Architecture

The frontend maintains a persistent SSE connection to receive real-time notifications:
- Connection managed by `SSEProvider` (sits between `AuthProvider` and `Router`)
- Single connection per user session (survives navigation)
- Handles React StrictMode double-mounting gracefully
- Auto-reconnects on network errors
- Connection lifecycle tied to authentication state

---

## Project Structure

```
Avoma/
├── calendar_audit/          # Django app
│   ├── api/                 # REST API views
│   ├── models.py            # Database models
│   ├── services/            # Business logic
│   ├── tasks.py             # Background tasks
│   └── sse.py               # Server-Sent Events manager
├── frontend/                # React app
│   ├── src/
│   │   ├── api/             # API client
│   │   ├── context/         # React contexts (Auth, SSE)
│   │   ├── pages/           # Page components
│   │   └── main.tsx         # Entry point
│   └── package.json
├── manage.py                # Django CLI
├── docker-compose.yml       # PostgreSQL setup
├── requirements.txt         # Python dependencies
├── reset_db.bat/.sh         # Database reset scripts
└── README.md                # This file
```

---

## Docker Note
This project uses a hybrid approach:
- **Docker:** PostgreSQL database only
- **Local:** Django backend and React frontend
