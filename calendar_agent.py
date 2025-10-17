"""
calendar_agent.py - Fixed Calendar Agent

Key Fixes:
- Better event display
- Fixed timezone handling
- Improved debugging
- Always shows results
- Better simulated mode

Run: streamlit run calendar_agent.py
"""

import streamlit as st
import requests
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dateutil import parser
import json
import os

# Google Calendar imports
try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    import pickle
    import os.path
    GOOGLE_CALENDAR_AVAILABLE = True
except ImportError:
    GOOGLE_CALENDAR_AVAILABLE = False

# ============================================================================
# CONFIGURATION
# ============================================================================

# Load secrets from environment variables
HUAWEI_NLP_API_KEY = os.getenv("HUAWEI_NLP_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

SCOPES = ['https://www.googleapis.com/auth/calendar']

# ============================================================================
# PAGE CONFIGURATION
# ============================================================================

st.set_page_config(
    page_title="📅 Calendar Agent",
    page_icon="📅",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# STYLING
# ============================================================================

st.markdown("""
    <style>
    .main-header {
        font-size: 3.5rem;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        font-weight: bold;
        margin-bottom: 0.5rem;
    }
    
    .subtitle {
        text-align: center;
        color: #666;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    
    .event-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 15px;
        color: white;
        margin: 10px 0;
        box-shadow: 0 5px 15px rgba(0,0,0,0.2);
    }
    
    .upcoming-event {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        padding: 15px;
        border-radius: 10px;
        color: white;
        margin: 8px 0;
    }
    
    .intent-badge {
        display: inline-block;
        padding: 8px 15px;
        border-radius: 20px;
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        color: white;
        font-weight: bold;
        margin: 5px;
    }
    
    .response-bubble {
        background: #f0f8ff;
        padding: 20px;
        border-radius: 15px;
        margin: 15px 0;
        border-left: 5px solid #2196F3;
    }
    
    .debug-box {
        background: #fff3cd;
        padding: 15px;
        border-radius: 10px;
        margin: 10px 0;
        border-left: 4px solid #ffc107;
    }
    </style>
""", unsafe_allow_html=True)

# ============================================================================
# HUAWEI NLP SERVICE
# ============================================================================

class HuaweiNLP:
    """Huawei NLP API Integration"""
    
    @staticmethod
    def classify_intent(text: str) -> Dict:
        """Classify calendar intent"""
        try:
            url = f"https://nlp-ext.cn-north-4.myhuaweicloud.com/v1/{HUAWEI_NLP_API_KEY}/textclassification"
            
            categories = [
                "create_event",
                "list_events",
                "check_schedule",
                "cancel_event",
                "modify_event",
                "check_availability",
                "find_time_slot",
                "general_inquiry"
            ]
            
            payload = {"text": text, "categories": categories}
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                if result.get("result") and len(result["result"]) > 0:
                    top = result["result"][0]
                    confidence = top.get("confidence", 0.5)
                    intent = top.get("label", "general_inquiry")
                    
                    if confidence < 0.6 or intent == "general_inquiry":
                        return HuaweiNLP._fallback_intent(text)
                    
                    return {
                        "success": True,
                        "intent": intent,
                        "confidence": confidence
                    }
            
            return HuaweiNLP._fallback_intent(text)
            
        except Exception as e:
            return HuaweiNLP._fallback_intent(text)
    
    @staticmethod
    def _fallback_intent(text: str) -> Dict:
        """Fallback intent detection using keywords"""
        text_lower = text.lower()
        
        if any(w in text_lower for w in ["list", "show", "what", "upcoming", "events", "today", "tomorrow", "week", "calendar"]):
            intent = "list_events"
            confidence = 0.85
        elif any(w in text_lower for w in ["create", "book", "add", "schedule", "new"]):
            intent = "create_event"
            confidence = 0.85
        elif any(w in text_lower for w in ["cancel", "delete", "remove"]):
            intent = "cancel_event"
            confidence = 0.85
        elif any(w in text_lower for w in ["change", "modify", "update", "reschedule"]):
            intent = "modify_event"
            confidence = 0.85
        elif any(w in text_lower for w in ["available", "free", "busy"]):
            intent = "check_availability"
            confidence = 0.8
        else:
            intent = "list_events"
            confidence = 0.6
        
        return {"success": True, "intent": intent, "confidence": confidence}

# ============================================================================
# GOOGLE CALENDAR SERVICE
# ============================================================================

class GoogleCalendarService:
    """Google Calendar API integration"""
    
    def __init__(self):
        self.service = None
        self.authenticated = False
    
    def authenticate(self):
        """Authenticate with Google Calendar"""
        if not GOOGLE_CALENDAR_AVAILABLE:
            return False
        
        try:
            creds = None
            
            if os.path.exists('token.pickle'):
                with open('token.pickle', 'rb') as token:
                    creds = pickle.load(token)
            
            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not os.path.exists('credentials.json'):
                        return False
                    
                    flow = InstalledAppFlow.from_client_secrets_file(
                        'credentials.json', SCOPES)
                    creds = flow.run_local_server(port=0)
                
                with open('token.pickle', 'wb') as token:
                    pickle.dump(creds, token)
            
            self.service = build('calendar', 'v3', credentials=creds)
            self.authenticated = True
            return True
        except Exception as e:
            st.error(f"Google Calendar auth failed: {e}")
            return False
    
    def list_events(self, max_results: int = 10, days_ahead: int = 7, 
                    start_time: Optional[datetime] = None, end_time: Optional[datetime] = None) -> Dict:
        """List events"""
        if not self.authenticated:
            return {"success": False, "error": "Not authenticated"}
        
        try:
            if start_time and end_time:
                time_min = start_time.isoformat() + 'Z'
                time_max = end_time.isoformat() + 'Z'
            else:
                now_dt = datetime.utcnow()
                time_min = now_dt.isoformat() + 'Z'
                time_max = (now_dt + timedelta(days=days_ahead)).isoformat() + 'Z'
            
            events_result = self.service.events().list(
                calendarId='primary',
                timeMin=time_min,
                timeMax=time_max,
                maxResults=max_results,
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            events = events_result.get('items', [])
            
            parsed_events = []
            for event in events:
                start = event['start'].get('dateTime', event['start'].get('date'))
                parsed_events.append({
                    'id': event['id'],
                    'title': event.get('summary', 'Untitled'),
                    'start': start,
                    'location': event.get('location', ''),
                    'description': event.get('description', '')
                })
            
            return {"success": True, "events": parsed_events}
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def create_event(self, title: str, start_time: datetime, end_time: datetime, 
                     description: str = "", location: str = "") -> Dict:
        """Create event"""
        if not self.authenticated:
            return {"success": False, "error": "Not authenticated"}
        
        try:
            event = {
                'summary': title,
                'location': location,
                'description': description,
                'start': {
                    'dateTime': start_time.isoformat(),
                    'timeZone': 'UTC',
                },
                'end': {
                    'dateTime': end_time.isoformat(),
                    'timeZone': 'UTC',
                },
            }
            
            created_event = self.service.events().insert(
                calendarId='primary', 
                body=event
            ).execute()
            
            return {
                "success": True,
                "event_id": created_event['id'],
                "link": created_event.get('htmlLink')
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}

# ============================================================================
# SIMULATED CALENDAR
# ============================================================================

class SimulatedCalendar:
    """Simulated calendar for testing"""
    
    def __init__(self):
        self.events = []
        self.authenticated = True
        
        # Create realistic sample events
        now = datetime.now()
        
        # Today's events
        self.events.append({
            'id': 'today-morning',
            'title': 'Morning Standup',
            'start': now.replace(hour=9, minute=0, second=0, microsecond=0).isoformat(),
            'location': 'Zoom',
            'description': 'Daily team sync'
        })
        
        self.events.append({
            'id': 'today-afternoon',
            'title': 'Client Meeting',
            'start': now.replace(hour=14, minute=30, second=0, microsecond=0).isoformat(),
            'location': 'Conference Room A',
            'description': 'Q4 Review'
        })
        
        # Tomorrow's events
        tomorrow = now + timedelta(days=1)
        self.events.append({
            'id': 'tomorrow-1',
            'title': 'Team Lunch',
            'start': tomorrow.replace(hour=12, minute=0, second=0, microsecond=0).isoformat(),
            'location': 'Downtown Restaurant',
            'description': 'Team building'
        })
        
        # Future events
        for i in range(2, 5):
            future_date = now + timedelta(days=i)
            self.events.append({
                'id': f'future-{i}',
                'title': f'Meeting {i}',
                'start': future_date.replace(hour=10+i, minute=0, second=0, microsecond=0).isoformat(),
                'location': f'Room {i}',
                'description': f'Sample event {i}'
            })
    
    def authenticate(self):
        return True
    
    def create_event(self, title: str, start_time: datetime, end_time: datetime,
                     description: str = "", location: str = "") -> Dict:
        event = {
            'id': f'sim-{len(self.events) + 1}',
            'title': title,
            'start': start_time.isoformat(),
            'location': location,
            'description': description
        }
        self.events.append(event)
        
        return {
            "success": True,
            "event_id": event['id'],
            "message": "✅ Event created in simulated calendar"
        }
    
    def list_events(self, max_results: int = 10, days_ahead: int = 7, 
                    start_time: Optional[datetime] = None, end_time: Optional[datetime] = None) -> Dict:
        """List events with proper filtering"""
        now = datetime.now()
        
        # Set time window
        if start_time and end_time:
            window_start = start_time
            window_end = end_time
        else:
            window_start = now
            window_end = now + timedelta(days=days_ahead)
        
        # Filter events
        filtered_events = []
        for event in self.events:
            try:
                event_start = parser.parse(event['start'])
                # Remove timezone info for comparison
                if event_start.tzinfo:
                    event_start = event_start.replace(tzinfo=None)
                
                if window_start <= event_start <= window_end:
                    filtered_events.append(event)
            except:
                continue
        
        # Sort by start time
        filtered_events.sort(key=lambda x: parser.parse(x['start']))
        
        return {
            "success": True,
            "events": filtered_events[:max_results],
            "total_found": len(filtered_events)
        }

# ============================================================================
# AI ASSISTANT
# ============================================================================

class AIAssistant:
    """AI response generation"""
    
    @staticmethod
    def generate(query: str, intent: str, calendar_data: Dict = None) -> str:
        """Generate response"""
        try:
            url = "https://api.groq.com/openai/v1/chat/completions"
            
            headers = {
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            }
            
            context = f"User query: {query}\nIntent: {intent}\n"
            
            if calendar_data and calendar_data.get("events"):
                context += f"\nFound {len(calendar_data['events'])} events"
            
            payload = {
                "model": "llama-3.1-70b-versatile",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a helpful calendar assistant. Be concise and friendly."
                    },
                    {
                        "role": "user",
                        "content": context
                    }
                ],
                "temperature": 0.7,
                "max_tokens": 200
            }
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                return AIAssistant._fallback_response(intent, calendar_data)
                
        except:
            return AIAssistant._fallback_response(intent, calendar_data)
    
    @staticmethod
    def _fallback_response(intent: str, calendar_data: Dict) -> str:
        """Fallback responses"""
        if calendar_data and calendar_data.get("events"):
            count = len(calendar_data["events"])
            return f"📅 Found {count} event{'s' if count != 1 else ''} in your calendar!"
        elif intent in ["list_events", "check_schedule"]:
            return "📅 Your calendar is clear for this period."
        elif intent == "create_event":
            return "✅ Ready to create a new event. Fill in the details below!"
        else:
            return "📅 How can I help you with your calendar?"

# ============================================================================
# CALENDAR AGENT SYSTEM
# ============================================================================

class CalendarAgentSystem:
    """Multi-agent system"""
    
    def __init__(self, calendar_service):
        self.calendar = calendar_service
    
    def process(self, query: str) -> Dict:
        """Process query"""
        
        # Step 1: Classify intent
        intent_result = HuaweiNLP.classify_intent(query)
        intent = intent_result.get("intent", "list_events")
        
        # Step 2: Handle based on intent
        calendar_data = None
        
        if intent in ["list_events", "check_schedule"]:
            q = query.lower()
            now = datetime.now()
            
            # Parse time frame from query
            if "today" in q:
                start = now.replace(hour=0, minute=0, second=0, microsecond=0)
                end = start + timedelta(days=1)
                calendar_data = self.calendar.list_events(max_results=50, start_time=start, end_time=end)
            elif "tomorrow" in q:
                start = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
                end = start + timedelta(days=1)
                calendar_data = self.calendar.list_events(max_results=50, start_time=start, end_time=end)
            elif "week" in q:
                start = now.replace(hour=0, minute=0, second=0, microsecond=0)
                end = start + timedelta(days=7)
                calendar_data = self.calendar.list_events(max_results=100, start_time=start, end_time=end)
            else:
                # Default: next 7 days
                calendar_data = self.calendar.list_events(max_results=20, days_ahead=7)
        
        elif intent == "create_event":
            return {
                "success": True,
                "intent": intent,
                "requires_input": True,
                "message": "Let's create a new event!"
            }
        
        # Step 3: Generate AI response
        ai_response = AIAssistant.generate(query, intent, calendar_data)
        
        return {
            "success": True,
            "intent": intent,
            "intent_confidence": intent_result.get("confidence", 0.5),
            "calendar_data": calendar_data,
            "response": ai_response,
            "requires_input": False
        }

# ============================================================================
# SESSION STATE
# ============================================================================

if 'calendar_service' not in st.session_state:
    if GOOGLE_CALENDAR_AVAILABLE:
        service = GoogleCalendarService()
        if service.authenticate():
            st.session_state.calendar_service = service
            st.session_state.calendar_mode = "Google Calendar"
        else:
            st.session_state.calendar_service = SimulatedCalendar()
            st.session_state.calendar_mode = "Simulated"
    else:
        st.session_state.calendar_service = SimulatedCalendar()
        st.session_state.calendar_mode = "Simulated"

if 'agent_system' not in st.session_state:
    st.session_state.agent_system = CalendarAgentSystem(st.session_state.calendar_service)

if 'history' not in st.session_state:
    st.session_state.history = []

# ============================================================================
# MAIN APP
# ============================================================================

def main():
    # Header
    st.markdown('<p class="main-header">📅 Calendar Intelligence Agent</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Multi-Agent System • Smart Scheduling</p>', unsafe_allow_html=True)
    
    # Show calendar mode prominently
    if st.session_state.calendar_mode == "Simulated":
        st.warning("⚠️ Running in SIMULATED MODE - Showing sample events, not your real calendar")
        with st.expander("🔧 How to connect real Google Calendar"):
            st.markdown("""
            **Steps to connect your Google Calendar:**
            1. Install required packages: `pip install google-auth google-auth-oauthlib google-api-python-client`
            2. Get credentials from [Google Cloud Console](https://console.cloud.google.com/)
            3. Enable Google Calendar API
            4. Download `credentials.json` to the same folder as this script
            5. Restart the app
            """)
    else:
        st.success("✅ Connected to your Google Calendar")
    
    # Sidebar
    with st.sidebar:
        st.header("⚡ Quick Actions")
        
        quick_actions = {
            "📋 Today": "What's on my calendar today?",
            "📅 Tomorrow": "Show tomorrow's events",
            "📆 This Week": "Show this week's calendar",
            "📊 All Events": "List all my upcoming events",
        }
        
        for label, query_text in quick_actions.items():
            if st.button(label, use_container_width=True):
                st.session_state.quick_query = query_text
                st.rerun()
        
        st.divider()
        
        st.caption(f"**Mode:** {st.session_state.calendar_mode}")
        st.caption(f"**Queries:** {len(st.session_state.history)}")
        
        if st.button("🗑️ Clear History", use_container_width=True):
            st.session_state.history = []
            st.rerun()
    
    # Main query input
    st.subheader("💬 Ask About Your Calendar")
    
    default_query = st.session_state.pop('quick_query', '')
    
    query = st.text_input(
        "Type your question:",
        value=default_query,
        placeholder="Examples: Show today's events, What's on my calendar this week?",
        key="query_input"
    )
    
    col1, col2 = st.columns([4, 1])
    
    with col1:
        process_btn = st.button("🔍 Process Query", type="primary", use_container_width=True)
    
    with col2:
        if st.button("🔄", use_container_width=True):
            st.rerun()
    
    # Process query
    if process_btn and query.strip():
        with st.spinner("🤖 Processing your request..."):
            
            try:
                # Process the query
                result = st.session_state.agent_system.process(query)
                
                if result.get("success"):
                    # Show intent
                    intent = result.get("intent", "unknown")
                    confidence = result.get("intent_confidence", 0.0)
                    
                    st.markdown(f'<span class="intent-badge">🎯 {intent.replace("_", " ").title()} ({confidence:.0%})</span>', 
                               unsafe_allow_html=True)
                    
                    # Show calendar data
                    calendar_data = result.get("calendar_data")
                    
                    if calendar_data and calendar_data.get("success"):
                        events = calendar_data.get("events", [])
                        
                        if events:
                            st.success(f"✅ Found {len(events)} event(s)")
                            
                            st.subheader("📅 Your Events")
                            
                            for idx, event in enumerate(events, 1):
                                try:
                                    event_time = parser.parse(event['start'])
                                    formatted_time = event_time.strftime("%A, %B %d at %I:%M %p")
                                    
                                    with st.container():
                                        st.markdown(f"""
                                        <div class="upcoming-event">
                                            <h4>#{idx} - {event['title']}</h4>
                                            <p>🕐 {formatted_time}</p>
                                            {f"<p>📍 {event['location']}</p>" if event.get('location') else ""}
                                            {f"<p>📝 {event['description']}</p>" if event.get('description') else ""}
                                        </div>
                                        """, unsafe_allow_html=True)
                                except Exception as e:
                                    st.error(f"Error displaying event: {e}")
                        else:
                            st.info("📭 No events found in this time period")
                    
                    # Show AI response
                    st.markdown('<div class="response-bubble">', unsafe_allow_html=True)
                    st.markdown("**🤖 Assistant:**")
                    st.write(result.get("response", "Done!"))
                    st.markdown('</div>', unsafe_allow_html=True)
                    
                    # Save to history
                    st.session_state.history.append({
                        'query': query,
                        'time': datetime.now().strftime("%H:%M:%S"),
                        'intent': intent
                    })
                    
                else:
                    st.error(f"❌ Error: {result.get('error', 'Unknown error')}")
            
            except Exception as e:
                st.error(f"❌ Unexpected error: {str(e)}")
                st.exception(e)
    
    elif process_btn and not query.strip():
        st.warning("⚠️ Please enter a question or request")
    
    # Show recent history
    if st.session_state.history:
        with st.expander("📜 Recent Queries", expanded=False):
            for h in reversed(st.session_state.history[-5:]):
                st.caption(f"🕐 {h['time']} | 🎯 {h['intent']} | 💬 {h['query'][:50]}...")

if __name__ == "__main__":
    main()