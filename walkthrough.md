# Calendar Audit Tool - Walkthrough

---

## Table of Contents
1. [Project Overview](#project-overview)
2. [Architecture & Abstraction Layers](#architecture--abstraction-layers)
3. [Key Implementation Details](#key-implementation-details)
4. [Major Architecture Decisions](#major-architecture-decisions)
5. [Development Challenges](#development-challenges)
6. [Algorithm Deep Dives](#algorithm-deep-dives)
7. [Future Improvements](#future-improvements)

---

## Project Overview

### What is this?
A full-stack calendar analytics application that connects to Google Calendar, analyzes meeting patterns, and provides actionable insights through an interactive dashboard.

### Core Value Proposition
- **Smart Meeting Detection**: Uses rule-based heuristics to distinguish meetings from calendar blocks
- **Actionable Metrics**: Weekly averages, monthly trends, top collaborators, recruiting time
- **Real-time Updates**: Instant sync via webhooks + SSE when calendar changes
- **Focus Time Analysis**: Identifies "deep work" opportunities (60+ minute uninterrupted blocks)

### Tech Stack
- **Backend**: Django 5.0, Django REST Framework, PostgreSQL, django-background-tasks
- **Frontend**: React 18, TypeScript, Tailwind CSS, Vite
- **External Systems**: Google Calendar API, Google OAuth 2.0, Google Push Notifications (webhooks)
- **Infrastructure**: Docker (Postgres), ngrok (webhook tunneling)

---

## Architecture & Abstraction Layers

The application follows a clean layered architecture with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────────┐
│                    EXTERNAL SYSTEMS                         │
│  ┌───────────────┐    ┌──────────────┐   ┌───────────────┐  │
│  │Google Calendar│    │ OAuth 2.0    │   │  Webhooks     │  │
│  └───────────────┘    └──────────────┘   └───────────────┘  │
└─────────────────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                      API / VIEW LAYER                       │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ calendar_audit/api/views.py                          │   │
│  │  • GoogleAuthURLView         - OAuth flow initiation │   │
│  │  • GoogleAuthCallbackView    - Token exchange        │   │
│  │  • SyncCalendarView          - Manual sync trigger   │   │
│  │  • CalendarWebhookView       - Webhook receiver      │   │
│  │  • MetricsView               - Dashboard metrics     │   │
│  │  • FocusTimeView             - Focus time analysis   │   │
│  │  • calendar_updates_sse()    - SSE stream endpoint   │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                     SERVICE LAYER                           │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ calendar_audit/services/                             │   │
│  │  • GoogleAuthService         - OAuth management      │   │
│  │  • GoogleCalendarService     - Event sync & process  │   │
│  │  • MetricsService            - Metric aggregation    │   │
│  │  • MeetingDetectionEngine    - Meeting classifier    │   │
│  │  • FocusTimeAnalyzer         - Focus time algorithm  │   │
│  │  • SSEBroadcaster            - Real-time updates     │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────┐
│                    DATA / MODEL LAYER                       │
│  ┌──────────────────────────────────────────────────────┐   │
│  │ calendar_audit/models.py                             │   │
│  │  • CalendarUser   - User OAuth tokens & webhook info │   │
│  │  • CalendarEvent  - Calendar events & classifications│   │
│  └──────────────────────────────────────────────────────┘   │
│                             │                               │
│                             ▼                               │
│                    ┌──────────────┐                         │
│                    │  PostgreSQL  │                         │
│                    └──────────────┘                         │
└─────────────────────────────────────────────────────────────┘
```

---

## Key Implementation Details

### 1. GoogleCalendarService (`calendar_audit/services/google_calendar_service.py`)

**Purpose**: Main orchestrator for Google Calendar integration

**Key Methods**:
```python
def __init__(self, user: CalendarUser):
    # Initializes Google Calendar API client with user's OAuth credentials
    # Builds meeting detection engine (Strategy Pattern)

def fetch_events(self, time_min, time_max):
    # Fetches events from Google Calendar API
    # Default: 3 months past + 1 month future
    # Handles pagination (maxResults=2500)
    # Includes deleted events for proper cleanup

def sync_events(self):
    # Main sync orchestration method
    # 1. Fetches events from Google
    # 2. Processes each event (_save_event)
    # 3. Updates last_sync timestamp
    # 4. Returns total count

def _save_event(self, google_event):
    # Parses raw Google event JSON
    # Handles deleted/cancelled events
    # Extracts attendees, duration, timestamps
    # Runs meeting detection (_analyze_meeting)
    # Saves to database with update_or_create

def _analyze_meeting(self, summary, attendees, duration, full_event):
    # Delegates to MeetingDetectionEngine
    # Returns (is_meeting, meeting_type, confidence_score)
```

**Data Flow**:
```
Google Calendar API
    ↓ (fetch_events)
Raw Google Event JSON
    ↓ (_save_event)
Parsed Event Data
    ↓ (_analyze_meeting)
Meeting Detection Engine
    ↓ (rule evaluation)
Classification Result
    ↓ (update_or_create)
PostgreSQL Database
```

### 2. Meeting Detection Engine (`calendar_audit/services/meeting_detection/`)

**Purpose**: Rule-based meeting classification using Strategy Pattern

**Why This Architecture?**
- **Separation of Concerns**: Each rule is independent
- **Single Responsibility**: One rule = one classification aspect
- **Open/Closed Principle**: Add rules without modifying existing code
- **Testability**: Can unit test each rule in isolation
- **Maintainability**: Easy to adjust scoring weights

**Structure**:
```
meeting_detection/
├── rule_engine.py          # Orchestrator
├── config.py               # Thresholds & weights
└── rules/
    ├── base_rule.py        # Abstract base class
    ├── duration_rule.py    # Score based on duration
    ├── attendee_rule.py    # Score based on attendee count
    ├── meeting_link_rule.py # Detect Zoom/Meet/Teams links
    ├── keyword_rule.py     # Detect meeting keywords
    ├── all_day_penalty_rule.py # Penalize all-day events
    └── meeting_type_rule.py # Classify meeting type
```

**Rule Evaluation Flow**:
```python
# 1. Each rule implements BaseRule interface
class DurationRule(BaseRule):
    def evaluate(self, event_data) -> RuleResult:
        score = 0
        if event_data['duration'] >= 15:
            score += 2
        if event_data['duration'] >= 30:
            score += 1
        return RuleResult(score=score)

# 2. Engine aggregates scores
total_score = sum(rule.evaluate(event) * rule.weight for rule in rules)

# 3. Threshold determines classification
is_meeting = total_score >= 4
```

**Scoring System**:
| Rule | Base Score | Conditions |
|------|-----------|-----------|
| Duration | 0-3 | 15+ min = +2, 30+ min = +1 |
| Attendees | 0-5 | 2+ = +3, 3+ = +1, 5+ = +1 |
| Meeting Link | 2 | Zoom/Meet/Teams detected |
| Keywords | 1 | Meeting-related terms |
| All-Day Penalty | -5 | Penalizes all-day events |
| Meeting Type | 0 + boost | Classifies type + confidence boost |

### 3. Metrics Service (`calendar_audit/services/metrics_service.py`)

**Purpose**: Aggregates calendar data for dashboard

**Key Methods**:
```python
def get_monthly_summary(self, months=3):
    # Uses Django ORM aggregation (Sum, Count, TruncMonth)
    # Groups meetings by month
    # Calculates total meetings and hours per month

def get_weekly_averages(self):
    # Groups by week (TruncWeek)
    # Averages across last 90 days
    # Returns avg_meetings and avg_hours per week

def get_top_attendees(self, limit=5):
    # Aggregates attendee emails from JSONField
    # Uses Python Counter for frequency analysis
    # Excludes self and resources (resource.calendar.google.com)

def get_recruiting_metrics(self):
    # Filters by meeting_type='Recruiting'
    # Aggregates count and total time

def get_focus_time_metrics(self, work_days=7):
    # On-demand calculation (not stored)
    # Analyzes last 7 work days (Mon-Fri)
    # Returns focus time analysis
```

**Aggregation Strategy: Calculate vs. Store**

**Decision: Calculate Every Time**
- Metrics recomputed on each dashboard load
- No separate aggregate tables or caching

**Why This Approach?**
- **Simplicity**: No cache invalidation complexity
- **Always Fresh**: Metrics reflect current data
- **Good Enough**: ~100-1000 events = <100ms query time
- **Take-Home Scope**: Demonstrates query optimization, not caching architecture

**Trade-offs**:
| Calculate (Current) | Store (Alternative) |
|-------------------|-------------------|
| ✅ Simple implementation | ❌ Requires migrations |
| ✅ Always accurate | ❌ Cache invalidation complexity |
| ✅ No stale data bugs | ❌ Eventual consistency issues |
| ❌ Repeated computation | ✅ Faster response times |
| ❌ Scales to ~10K events | ✅ Scales to millions |

**Production Consideration**: For 100K+ events, would add:
- Redis caching with TTL (e.g., 5 minutes)
- Incremental updates on webhook sync
- Background job to refresh aggregate tables

### 4. Focus Time Analyzer (`calendar_audit/services/focus_time/`)

**Purpose**: Identifies "deep work" opportunities

**Algorithm**: Interval-based gap detection
1. Define work hours (9 AM - 6 PM, excluding 12-1 PM lunch)
2. Fetch all meetings for date range
3. Convert meetings to local timezone intervals
4. Merge overlapping meetings
5. "Punch holes" in available time slots
6. Classify remaining gaps >= 60 min as focus time

**Key Insight**: Calculates in local timezone (PST/PDT), not UTC
- Events stored in UTC in database
- Analysis converts to user's local timezone
- Ensures correct date boundaries (a 5 PM PST meeting is 1 AM UTC next day)

**Configuration** (`config.py`):
```python
WORK_START_HOUR = 9     # 9:00 AM
WORK_END_HOUR = 18      # 6:00 PM
LUNCH_START_HOUR = 12   # 12:00 PM (excluded)
LUNCH_END_HOUR = 13     # 1:00 PM
FOCUS_TIME_THRESHOLD = 60  # >= 60 min = focus time
WORK_DAYS = [0,1,2,3,4]   # Mon-Fri only
```

### 5. Real-Time Updates (Webhooks + SSE)

**Architecture**: Push notifications from Google → Django webhook → SSE → Frontend

**Flow**:
```
1. User syncs calendar
   ↓
2. Django registers webhook with Google
   ↓
3. User modifies event in Google Calendar
   ↓
4. Google sends push notification to webhook URL
   ↓
5. Django webhook handler triggers background sync
   ↓
6. Webhook handler IMMEDIATELY broadcasts SSE: "calendar_updated"
   ↓
7. Frontend receives SSE event → shows "Updating..." indicator
   ↓
8. Frontend POLLS metrics API every 1 second (max 10 attempts)
   ↓
9. When metrics change (meeting count differs) → stops polling
   ↓
10. Dashboard updates automatically (no page refresh)
```

**Important Detail: Why Polling After SSE?**

"Why not just send another SSE event when sync completes?"

**The Architecture Constraint**:
- Background sync runs in **separate process** (django-background-tasks worker)
- SSE broadcaster is **in-memory** in main Django process
- Background task **cannot access** the broadcaster to send completion event

**The Solution (Hybrid Approach)**:
1. **SSE for instant notification**: Webhook handler broadcasts immediately (main process)
2. **Polling for completion detection**: Frontend polls metrics API until data changes

**Code Implementation** (`frontend/src/pages/Dashboard.tsx`):
```typescript
// React to calendar_updated events from SSE
useEffect(() => {
    if (lastEvent?.type === 'calendar_updated') {
        console.log('[Dashboard] Calendar updated, polling for changes...');
        setUpdating(true);

        // Capture current metrics to detect changes
        const currentTotal = metrics?.monthly_summary?.reduce(...) || 0;
        let attempts = 0;
        const maxAttempts = 10; // Poll for up to 10 seconds

        const pollForChanges = async () => {
            attempts++;
            const newMetrics = await fetchMetrics();
            const newTotal = newMetrics?.monthly_summary?.reduce(...) || 0;

            if (newTotal !== currentTotal) {
                // Metrics changed! Stop polling
                setUpdating(false);
            } else if (attempts >= maxAttempts) {
                // Give up after 10 seconds
                setUpdating(false);
            } else {
                // No change yet, poll again in 1 second
                setTimeout(pollForChanges, 1000);
            }
        };

        pollForChanges(); // Start immediately
    }
}, [lastEvent]);
```

**Why This Works Well**:
- **Instant feedback**: "Updating..." indicator appears immediately via SSE
- **Accurate completion**: Polling detects when new data is actually available
- **No false positives**: Compares meeting count, not just timestamp
- **Bounded**: Max 10 attempts (10 seconds) prevents infinite polling
- **Simple**: No need for complex inter-process communication

**Alternative Approaches Considered**:

| Approach | Pros | Cons |
|----------|------|------|
| **Hybrid (Current)** | Instant notification + accurate detection | Small polling overhead |
| Pure SSE (2 events) | No polling | Background task can't broadcast |
| Pure Polling | Simple | Delayed notification, wasteful |
| Redis Pub/Sub | Works across processes | Adds dependency, overkill for MVP |
| WebSockets | Bidirectional | More complex, unnecessary |

**Production Improvement**:
- Replace django-background-tasks with **Celery**
- Use **Redis Pub/Sub** for SSE broadcaster
- Background task publishes to Redis when sync completes
- All Django instances receive event → broadcast to SSE clients
- **Eliminates polling entirely**

**SSE Implementation** (`calendar_audit/sse.py`):
- **In-memory pub/sub**: Simple Queue-based broadcaster
- **Per-user channels**: Each user gets their own event queue
- **Keepalive**: Every 5 seconds to prevent connection timeout
- **Production Note**: Would use Redis Pub/Sub for multi-server deployments

**Background Tasks** (`calendar_audit/tasks.py`):
- Uses django-background-tasks (simple for MVP)
- Runs in separate process (start_worker.bat)
- Webhook triggers async sync for instant feel
- **Production Note**: Would use Celery + Redis for distributed task queue

---

## Major Architecture Decisions

### 1. Why Webhooks Instead of Polling?

**Decision**: Google Calendar Push Notifications (webhooks)

**Alternatives Considered**:
| Approach | Pros | Cons |
|---------|------|------|
| Polling | Simple, no webhook setup | API rate limits, delayed updates, wasteful |
| Webhooks | Instant updates, efficient | Requires public URL, setup complexity |
| WebSockets | Bidirectional | Overkill for one-way updates |

**Why Webhooks?**:
- Instant updates (< 1 second latency)
- No API rate limit concerns
- Google pushes only when changes occur
- Event-driven architecture

**Trade-offs**:
- Requires public URL (ngrok for local dev)
- Must handle webhook verification and renewals
- Needs background task queue for async processing

### 2. Why Server-Sent Events (SSE) Instead of WebSockets?

**Decision**: SSE for real-time frontend updates

**Alternatives Considered**:
| Technology | Use Case | Complexity |
|-----------|----------|-----------|
| Polling | Simple, works everywhere | High latency, server load |
| SSE | Server → Client updates | Simple HTTP, built-in reconnect |
| WebSockets | Bidirectional communication | More complex, overkill here |

**Why SSE?**:
- One-way updates (server → client) is all we need
- Built on HTTP (no special protocols)
- Auto-reconnect on disconnect
- Simpler than WebSockets for this use case
- EventSource API built into browsers

**Trade-offs**:
- One-way only (not relevant for this use case)
- HTTP/1.1 connection per user (not an issue at small scale)

### 3. Why Strategy Pattern for Meeting Detection?

**Decision**: Rule Engine with Strategy Pattern

**Alternatives Considered**:
| Approach | Pros | Cons |
|---------|------|------|
| Giant if/else | Fast to write | Unmaintainable, hard to test |
| Config-driven | Less code | Logic hidden in data structures |
| Rule Engine | SOLID principles, testable | More initial code |
| ML Classifier | Most accurate | Requires training data, overkill |

**Why Rule Engine?**:
- **Interview Value**: Demonstrates GoF design pattern knowledge
- **Maintainability**: Each rule is independent class
- **Testability**: Unit test rules individually
- **Extensibility**: Add rules without modifying engine

### 4. Why Calculate Metrics Instead of Storing Aggregates?

**Decision**: Recompute metrics on each request

**Why?**:
- **Simplicity**: No cache invalidation logic
- **Always Accurate**: No stale data
- **Good Enough**: 100-1000 events = <100ms
- **Take-Home Scope**: Demonstrates SQL/ORM skills, not distributed caching

**When to Store**:
- 10K+ events per user
- Complex aggregations (> 500ms)
- Production scale requirements

**How to Store** (if needed):
```python
# Incremental approach
def update_metrics_on_sync():
    # Update only changed months
    # Store in MetricSnapshot model
    # Use last_sync timestamp for delta
```

---

## Development Challenges

### What Was Easy?

**1. Project Structure**
- Coming from backend experience, architecting layers was straightforward
- Clear separation of concerns (models → services → views)
- Django's conventions (apps, settings, migrations) made sense quickly

**2. Core Logic**
- Meeting detection algorithm: mostly conditional logic and scoring
- Metrics aggregation: SQL/ORM queries (GROUP BY, COUNT, SUM)
- Focus time: interval math (datetime arithmetic)

**3. React Frontend**
- Component structure fairly intuitive
- State management with hooks (useState, useEffect)
- Tailwind CSS made styling quick

### What Was Hard?

**1. Django Learning Curve**
- **Challenge**: First Django project, unfamiliar with ecosystem
- **Examples**:
  - Understanding Django's migration system
  - ORM quirks (select_related, prefetch_related)
  - Settings configuration (INSTALLED_APPS, MIDDLEWARE)
  - Management commands vs views vs tasks

**2. Google OAuth 2.0 Flow**
- **Challenge**: First time implementing OAuth 2.0 from scratch
- **Difficulties**:
  - Understanding authorization_code flow vs implicit
  - Handling redirect URIs (localhost vs ngrok)
  - Refresh token gotchas (only sent on first auth)
  - Token expiry and refresh logic
  - Credential persistence and security
- **Takeaway**: OAuth is complex; production would use library (e.g., django-allauth)

**3. Google Calendar Push Notifications (Webhooks)**
- **Challenge**: Most complex integration
- **Difficulties**:
  - Understanding webhook registration API (watch endpoint)
  - Handling sync vs exists events
  - Channel ID management and renewal (expires in 24 hours)
  - ngrok tunneling for local development
  - Webhook verification headers
  - Background task integration
  - Silent failures (webhook setup worked, but no notifications)

**4. Server-Sent Events (SSE) Connection Management**
- **Challenge**: First time implementing SSE, ran into React-specific issues
- **Initial Approach**: Created SSE connection in a component
- **The Bug**: React StrictMode double-mounts components in development
  - Each mount created a new SSE connection
  - Old connection would die when component re-mounted
  - Frontend would lose connection after initial render
  - Confusing because it worked in production (no StrictMode)
- **Debugging Process**:
  1. Noticed SSE connection dropping immediately after connecting
  2. Console showed duplicate "Creating SSE connection" logs
  3. Researched React StrictMode behavior (intentional double-mount)
  4. Learned about connection cleanup in useEffect
- **Solution**: Provider Pattern at App Level
  ```typescript
  // BAD: SSE in component (double-mounted by StrictMode)
  function Dashboard() {
    useEffect(() => {
      const eventSource = new EventSource(...);  // ❌ Created twice!
      return () => eventSource.close();
    }, []);
  }

  // GOOD: SSE in provider with ref guard
  export const SSEProvider = ({ children }) => {
    const eventSourceRef = useRef<EventSource | null>(null);

    useEffect(() => {
      // Prevent duplicate connections
      if (eventSourceRef.current) {
        console.log('Connection already exists, skipping');
        return;
      }

      eventSourceRef.current = new EventSource(...);
      return () => {
        eventSourceRef.current?.close();
        eventSourceRef.current = null;
      };
    }, [user?.user_id]);

    return <SSEContext.Provider value={...}>{children}</SSEContext.Provider>;
  };

  // Mount at app level (under AuthProvider)
  <AuthProvider>
    <SSEProvider>
      <Dashboard />
    </SSEProvider>
  </AuthProvider>
  ```
- **Takeaway**:
  - **React StrictMode**: Intentionally double-mounts in dev to catch bugs
  - **Provider Pattern**: Better for app-wide stateful connections
  - **Ref Guards**: Use refs to prevent duplicate side effects
  - **SSE Lifecycle**: EventSource needs proper cleanup or connections leak

**5. Background Tasks + SSE Coordination**
- **Challenge**: Background task runs in separate process, can't directly broadcast SSE
- **Solution**: Broadcast from webhook handler (main Django process), not from task
- **Problem**: Initially tried to broadcast from task → no events received
- **Takeaway**: Understand process boundaries in concurrent systems

---

## Algorithm Deep Dives

### 1. Meeting Detection Algorithm

**Problem**: Distinguish meetings from calendar blocks (lunch, focus time, personal events)

**Approach**: Weighted rule-based scoring system

**Rules & Scoring**:

```python
# Rule 1: Duration
if duration >= 15 minutes → +2 points
if duration >= 30 minutes → +1 point (total +3)

# Rule 2: Attendees
if attendee_count >= 2 → +3 points
if attendee_count >= 3 → +1 point (total +4)
if attendee_count >= 5 → +1 point (total +5)

# Rule 3: Meeting Link (Zoom, Meet, Teams)
if meeting_link_detected → +2 points

# Rule 4: Keywords
if contains ['meeting', 'sync', 'standup', 'interview', 'call', 'discussion', 'review']
   → +1 point (case-insensitive, partial match)

# Rule 5: All-Day Penalty
if all_day_event → -5 points (to exclude holidays, PTO, etc.)

# Rule 6: Meeting Type Classifier
- Detects specific types (Recruiting, 1:1, Standup, All-Hands, Large Meeting)
- Returns meeting_type + optional confidence_boost (+2 for recruiting)

# Threshold
is_meeting = total_score >= 4
```

**Example Scenarios**:

| Event | Duration | Attendees | Link | Keywords | All-Day | Score | Result |
|-------|----------|-----------|------|----------|---------|-------|--------|
| "Team Sync" 30min, 3 people, Zoom | +3 | +4 | +2 | +1 | 0 | **10** | ✅ Meeting |
| "Lunch Block" 60min, solo | +3 | 0 | 0 | 0 | 0 | **3** | ❌ Not Meeting |
| "Interview: John" 45min, 2 people | +3 | +3 | 0 | +1 | 0 | **7+2** | ✅ Meeting (Recruiting) |
| "Holiday" all-day | +3 | 0 | 0 | 0 | -5 | **-2** | ❌ Not Meeting |

**Why Rule-Based Instead of ML?**:
- No training data available
- Rules are explainable (important for user trust)
- Easy to tune based on user feedback
- **If I had data**: Binary classification problem → Logistic Regression or Random Forest
  - Features: duration, attendee_count, has_link, keyword_count, time_of_day, etc.
  - Metrics: Precision/Recall (optimize for high recall to avoid missing meetings)
  - Could fine-tune threshold based on F1 score

### 2. Focus Time Algorithm

**Problem**: Identify uninterrupted blocks of 60+ minutes during work hours

**Approach**: Interval-based hole-punching algorithm

**Algorithm Steps**:

```python
# 1. Define work canvas (available time slots)
morning_slot = (9:00 AM, 12:00 PM)    # 3 hours
afternoon_slot = (1:00 PM, 6:00 PM)   # 5 hours
# Total: 8 hours per work day (excluding lunch)

# 2. Fetch and convert meetings to local timezone
meetings = [
    (9:30 AM, 10:00 AM),  # Morning standup
    (2:00 PM, 2:30 PM),   # 1:1
    (3:00 PM, 3:30 PM),   # Another meeting
]

# 3. Merge overlapping meetings
# (Handles back-to-back meetings or overlaps)
merged = [(9:30 AM, 10:00 AM), (2:00 PM, 2:30 PM), (3:00 PM, 3:30 PM)]

# 4. Punch holes in available slots
morning_gaps = [
    (9:00 AM, 9:30 AM),   # 30 min (too short)
    (10:00 AM, 12:00 PM)  # 120 min ✅ FOCUS TIME
]
afternoon_gaps = [
    (1:00 PM, 2:00 PM),   # 60 min ✅ FOCUS TIME
    (2:30 PM, 3:00 PM),   # 30 min (too short)
    (3:30 PM, 6:00 PM)    # 150 min ✅ FOCUS TIME
]

# 5. Filter for >= 60 min blocks
focus_blocks = [120 min, 60 min, 150 min]
total_focus_time = 330 min = 5.5 hours
focus_percentage = (5.5 / 8) * 100 = 68.75%
```

**Edge Cases Handled**:
- **Lunch hour**: Always excluded (12-1 PM)
- **All-day events**: Entire day = 0 focus time
- **Back-to-back meetings**: Gap < 5 min = no gap
- **Overlapping meetings**: Merged before processing
- **Weekends**: Skipped (only Mon-Fri counted)
- **Timezone**: Analysis in local time (PST/PDT), not UTC

**Why This Matters**:
- Research shows deep work requires ≥60 min uninterrupted time
- Helps users optimize schedules (e.g., block meetings in clusters)
- Product-minded feature (inspired by Meta's internal tools)

---

## Future Improvements

### For Production Deployment

**1. Distributed Architecture**
- **Task Queue**: Replace django-background-tasks with **Celery + Redis**
  - Distributed workers across multiple servers
  - Task prioritization and retry logic
  - Monitoring with Flower
- **SSE**: Replace in-memory pub/sub with **Redis Pub/Sub**
  - Share events across multiple Django instances
  - Persistent connection state

**2. Caching & Performance**
- **Redis Caching**:
  - Cache dashboard metrics (TTL: 5 minutes)
  - Cache-aside pattern with fallback to database
  - Invalidate on webhook sync
- **Database Optimization**:
  - Add composite indexes for common queries
  - Partition events table by date
  - Read replicas for metrics queries

**3. Security Enhancements**
- **OAuth Tokens**:
  - Encrypt tokens at rest (django-encrypted-fields)
  - Rotate refresh tokens periodically
  - Implement token revocation
- **Webhook Security**:
  - Verify X-Goog-Channel-Token
  - Rate limiting on webhook endpoint
  - HTTPS only (no ngrok)
- **API Authentication**:
  - JWT tokens instead of AllowAny
  - API rate limiting per user

**4. Observability**
- **Logging**: Structured logging (JSON) to ELK stack
- **Monitoring**: Prometheus + Grafana for metrics
- **Alerting**: PagerDuty for webhook failures
- **Tracing**: Jaeger for distributed tracing

**5. Meeting Classification Improvements**
- **Semantic Comparison**:
  - Embed meetings with labels and data
  - Compare vectors for semantically similar
- **Machine Learning Approach**:
  - Collect labeled dataset (is_meeting: true/false)
  - Train binary classifier (Logistic Regression or Random Forest)
  - Features: duration, attendee_count, has_link, keyword_count, hour_of_day
  - Evaluate with precision/recall/F1 score
  - Fine-tune threshold to optimize for recall (don't miss meetings)
- **Parameter Tuning**:
  - A/B test different thresholds
  - User feedback loop ("Was this a meeting?")
  - Adjust weights based on user corrections

---