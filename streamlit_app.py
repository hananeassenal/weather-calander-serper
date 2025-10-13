"""
streamlit_app.py - Complete Voice-to-Action Smart Assistant

A voice-controlled accessibility assistant using Huawei Cloud services.
Supports: Appointments, Groceries, Smart Home, Email, Navigation

Author: Voice Assistant Team
Version: 1.0.0
"""

import streamlit as st
import base64
import requests
import json
import io
import re
import os
from datetime import datetime
from dotenv import load_dotenv

# Try to import audio recorder, provide fallback if not available
try:
    from audio_recorder_streamlit import audio_recorder
    AUDIO_RECORDER_AVAILABLE = True
except ImportError:
    AUDIO_RECORDER_AVAILABLE = False
    st.warning("⚠️ audio_recorder_streamlit not installed. Voice input disabled. Install with: pip install streamlit-audio-recorder")

# Load environment variables
load_dotenv()

# ============================================================================
# PAGE CONFIGURATION
# ============================================================================

st.set_page_config(
    page_title="Voice Assistant for Accessibility",
    page_icon="🎤",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'About': "Voice-to-Action Smart Assistant for Accessibility v1.0"
    }
)

# ============================================================================
# CUSTOM CSS STYLING
# ============================================================================

st.markdown("""
    <style>
    /* Main header styling */
    .main-header {
        font-size: 3rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
        font-weight: bold;
    }
    
    /* Subtitle styling */
    .subtitle {
        text-align: center;
        color: #666;
        font-size: 1.2rem;
        margin-bottom: 2rem;
    }
    
    /* Button styling */
    .stButton>button {
        width: 100%;
        height: 3rem;
        font-size: 1.1rem;
        font-weight: bold;
        border-radius: 10px;
        transition: all 0.3s;
    }
    
    .stButton>button:hover {
        transform: scale(1.02);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    
    /* Response box styling */
    .response-box {
        background: linear-gradient(135deg, #f0f8ff 0%, #e6f3ff 100%);
        padding: 20px;
        border-radius: 15px;
        border-left: 5px solid #1f77b4;
        margin: 15px 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    /* Intent badge styling */
    .intent-badge {
        display: inline-block;
        padding: 8px 20px;
        border-radius: 25px;
        background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%);
        color: white;
        font-weight: bold;
        margin: 5px 0;
        font-size: 0.9rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.2);
    }
    
    /* Confidence meter */
    .confidence-meter {
        background-color: #f0f0f0;
        border-radius: 10px;
        padding: 5px;
        margin: 10px 0;
    }
    
    /* Feature card styling */
    .feature-card {
        background-color: #ffffff;
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #e0e0e0;
        margin: 10px 0;
        transition: all 0.3s;
    }
    
    .feature-card:hover {
        box-shadow: 0 4px 8px rgba(0,0,0,0.15);
        transform: translateY(-2px);
    }
    
    /* Success/Error message styling */
    .success-msg {
        color: #4CAF50;
        font-weight: bold;
    }
    
    .error-msg {
        color: #f44336;
        font-weight: bold;
    }
    
    /* History item styling */
    .history-item {
        background-color: #fafafa;
        padding: 10px;
        border-radius: 8px;
        margin: 5px 0;
        border-left: 3px solid #1f77b4;
    }
    </style>
""", unsafe_allow_html=True)

# ============================================================================
# CONFIGURATION CLASS
# ============================================================================

class Config:
    """Application configuration from environment variables"""
    
    # Huawei Cloud credentials
    HUAWEI_ACCESS_KEY = os.getenv("HUAWEI_ACCESS_KEY", "")
    HUAWEI_SECRET_KEY = os.getenv("HUAWEI_SECRET_KEY", "")
    HUAWEI_PROJECT_ID = os.getenv("HUAWEI_PROJECT_ID", "")
    HUAWEI_REGION = os.getenv("HUAWEI_REGION", "ap-southeast-3")
    
    # API endpoints
    SIS_ENDPOINT = f"https://sis-ext.{HUAWEI_REGION}.myhuaweicloud.com"
    NLP_ENDPOINT = f"https://nlp.{HUAWEI_REGION}.myhuaweicloud.com"
    IAM_ENDPOINT = f"https://iam.{HUAWEI_REGION}.myhuaweicloud.com"
    
    # Request timeout
    REQUEST_TIMEOUT = 30
    
    @staticmethod
    def is_configured():
        """Check if all required credentials are set"""
        return all([
            Config.HUAWEI_ACCESS_KEY,
            Config.HUAWEI_SECRET_KEY,
            Config.HUAWEI_PROJECT_ID
        ])

# ============================================================================
# HUAWEI CLOUD SERVICE CLASS
# ============================================================================

class HuaweiCloudService:
    """Wrapper for Huawei Cloud API calls"""
    
    def __init__(self):
        self.token_cache = None
        self.token_expiry = None
    
    def get_auth_token(self, force_refresh=False):
        """
        Get authentication token for Huawei Cloud API
        Caches token to reduce API calls
        """
        # Check if we have a valid cached token
        if not force_refresh and self.token_cache and self.token_expiry:
            if datetime.now() < self.token_expiry:
                return self.token_cache
        
        url = f"{Config.IAM_ENDPOINT}/v3/auth/tokens"
        
        headers = {"Content-Type": "application/json"}
        
        body = {
            "auth": {
                "identity": {
                    "methods": ["password"],
                    "password": {
                        "user": {
                            "name": Config.HUAWEI_ACCESS_KEY,
                            "password": Config.HUAWEI_SECRET_KEY,
                            "domain": {
                                "name": Config.HUAWEI_ACCESS_KEY
                            }
                        }
                    }
                },
                "scope": {
                    "project": {
                        "id": Config.HUAWEI_PROJECT_ID
                    }
                }
            }
        }
        
        try:
            response = requests.post(
                url, 
                headers=headers, 
                json=body, 
                timeout=Config.REQUEST_TIMEOUT
            )
            
            if response.status_code == 201:
                token = response.headers.get("X-Subject-Token")
                # Cache token for 23 hours (tokens valid for 24 hours)
                from datetime import timedelta
                self.token_cache = token
                self.token_expiry = datetime.now() + timedelta(hours=23)
                return token
            else:
                st.error(f"Authentication failed: {response.status_code}")
                return None
                
        except requests.exceptions.Timeout:
            st.error("⏱️ Authentication timeout. Please check your internet connection.")
            return None
        except requests.exceptions.RequestException as e:
            st.error(f"❌ Authentication error: {str(e)}")
            return None
    
    def speech_to_text(self, audio_bytes, audio_format="wav", language="english_8k_common"):
        """
        Convert speech audio to text using Huawei ASR
        
        Args:
            audio_bytes: Raw audio data in bytes
            audio_format: Format of audio (wav, mp3, pcm, etc.)
            language: Language model (english_8k_common, chinese_8k_common)
        
        Returns:
            Dict with success status, transcribed text, and confidence score
        """
        token = self.get_auth_token()
        if not token:
            return {"success": False, "error": "Authentication failed"}
        
        # Encode audio to base64
        try:
            audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')
        except Exception as e:
            return {"success": False, "error": f"Audio encoding failed: {str(e)}"}
        
        url = f"{Config.SIS_ENDPOINT}/v1/{Config.HUAWEI_PROJECT_ID}/asr/short-audio"
        
        headers = {
            "Content-Type": "application/json",
            "X-Auth-Token": token
        }
        
        body = {
            "data": audio_base64,
            "property": language,
            "audio_format": audio_format,
            "add_punc": "yes"  # Add punctuation to result
        }
        
        try:
            response = requests.post(
                url, 
                headers=headers, 
                json=body, 
                timeout=Config.REQUEST_TIMEOUT
            )
            
            if response.status_code == 200:
                result = response.json()
                text = result.get("result", {}).get("text", "")
                confidence = result.get("result", {}).get("score", 0)
                
                return {
                    "success": True,
                    "text": text,
                    "confidence": confidence,
                    "raw_response": result
                }
            else:
                error_msg = response.json().get("error_msg", response.text)
                return {
                    "success": False,
                    "error": f"ASR failed: {error_msg}"
                }
                
        except requests.exceptions.Timeout:
            return {"success": False, "error": "Speech recognition timeout"}
        except requests.exceptions.RequestException as e:
            return {"success": False, "error": f"ASR error: {str(e)}"}
        except Exception as e:
            return {"success": False, "error": f"Unexpected error: {str(e)}"}
    
    def text_to_speech(self, text, voice="xiaoyan", speed=0, volume=0, pitch=0):
        """
        Convert text to speech audio using Huawei TTS
        
        Args:
            text: Text to convert to speech
            voice: Voice name (xiaoyan, xiaoyu, xiaomei, etc.)
            speed: Speech speed (-500 to 500)
            volume: Volume level (-20 to 20)
            pitch: Pitch adjustment (-500 to 500)
        
        Returns:
            Audio bytes (WAV format) or None on error
        """
        token = self.get_auth_token()
        if not token:
            return None
        
        url = f"{Config.SIS_ENDPOINT}/v1/{Config.HUAWEI_PROJECT_ID}/tts"
        
        headers = {
            "Content-Type": "application/json",
            "X-Auth-Token": token
        }
        
        body = {
            "text": text,
            "property": voice,
            "audio_format": "wav",
            "sample_rate": "16000",
            "speed": speed,
            "volume": volume,
            "pitch": pitch
        }
        
        try:
            response = requests.post(
                url, 
                headers=headers, 
                json=body, 
                timeout=Config.REQUEST_TIMEOUT
            )
            
            if response.status_code == 200:
                result = response.json()
                audio_base64 = result.get("result", {}).get("data", "")
                
                if audio_base64:
                    # Decode base64 to audio bytes
                    audio_bytes = base64.b64decode(audio_base64)
                    return audio_bytes
                else:
                    st.warning("⚠️ No audio data in TTS response")
                    return None
            else:
                st.error(f"TTS failed: {response.text}")
                return None
                
        except Exception as e:
            st.error(f"TTS error: {str(e)}")
            return None

# ============================================================================
# INTENT CLASSIFICATION CLASS
# ============================================================================

class IntentClassifier:
    """
    Rule-based intent classification system
    Can be enhanced with Huawei NLP API later
    """
    
    # Intent patterns using regular expressions
    INTENT_PATTERNS = {
        "book_appointment": [
            r"book.*appointment",
            r"schedule.*meeting",
            r"make.*appointment",
            r"set up.*meeting",
            r"arrange.*appointment",
            r"doctor.*appointment",
            r"dentist.*appointment",
        ],
        "order_groceries": [
            r"order.*groceries",
            r"buy.*food",
            r"get.*groceries",
            r"purchase.*groceries",
            r"shop.*groceries",
            r"order.*items",
            r"buy.*milk",
            r"get.*eggs",
        ],
        "control_smart_home": [
            r"turn (on|off)",
            r"switch (on|off)",
            r"dim.*lights?",
            r"adjust.*temperature",
            r"set.*thermostat",
            r"lights? (on|off)",
            r"lock.*door",
            r"unlock.*door",
        ],
        "read_email": [
            r"read.*emails?",
            r"check.*emails?",
            r"what.*emails?",
            r"show.*emails?",
            r"any.*messages?",
            r"inbox",
        ],
        "get_navigation": [
            r"navigate to",
            r"directions to",
            r"how to get to",
            r"route to",
            r"take me to",
            r"find.*location",
            r"where is",
        ],
    }
    
    @staticmethod
    def classify(text):
        """
        Classify user intent from text
        
        Args:
            text: User's command text
        
        Returns:
            Dict with intent name and confidence score
        """
        text_lower = text.lower()
        
        # Check patterns for each intent
        best_match = None
        best_confidence = 0.0
        
        for intent, patterns in IntentClassifier.INTENT_PATTERNS.items():
            for pattern in patterns:
                match = re.search(pattern, text_lower)
                if match:
                    # Calculate confidence based on match quality
                    match_length = len(match.group(0))
                    text_length = len(text_lower)
                    confidence = min(match_length / text_length * 2, 1.0)
                    
                    if confidence > best_confidence:
                        best_match = intent
                        best_confidence = confidence
        
        if best_match:
            return {
                "intent": best_match,
                "confidence": best_confidence
            }
        else:
            return {
                "intent": "unknown",
                "confidence": 0.0
            }
    
    @staticmethod
    def extract_entities(text, intent):
        """
        Extract relevant entities from text based on intent
        This is a simple version - can be enhanced with Huawei NLP API
        """
        entities = {}
        text_lower = text.lower()
        
        # Extract time-related entities
        time_patterns = {
            "tomorrow": r"\btomorrow\b",
            "today": r"\btoday\b",
            "next week": r"\bnext week\b",
        }
        
        for entity_name, pattern in time_patterns.items():
            if re.search(pattern, text_lower):
                entities["time"] = entity_name
        
        # Extract location entities (simple version)
        if intent == "get_navigation":
            # Try to extract location after "to"
            location_match = re.search(r"to (.+?)(?:\.|$)", text_lower)
            if location_match:
                entities["destination"] = location_match.group(1).strip()
        
        return entities

# ============================================================================
# ACTION HANDLER CLASS
# ============================================================================

class ActionHandler:
    """
    Handles different action types and generates appropriate responses
    """
    
    # Response templates for each intent
    RESPONSES = {
        "book_appointment": {
            "initial": "✅ I'll help you book an appointment. Please tell me the date, time, and type of appointment you need.",
            "with_time": "✅ I'll book an appointment for {time}. What type of appointment is it?",
            "confirmation": "📅 Appointment scheduled successfully!",
        },
        "order_groceries": {
            "initial": "🛒 I can help you order groceries. What items would you like to add to your cart?",
            "confirmation": "✅ Items added to your grocery cart!",
        },
        "control_smart_home": {
            "initial": "🏠 I'll control your smart home device. What would you like me to do?",
            "success": "✅ Smart home command executed successfully!",
        },
        "read_email": {
            "initial": "📧 Let me check your emails. Connecting to your inbox...",
            "no_emails": "✅ Your inbox is empty. No new messages.",
            "has_emails": "📬 You have {count} new emails. Would you like me to read them?",
        },
        "get_navigation": {
            "initial": "🗺️ I'll get directions for you. Where would you like to go?",
            "with_destination": "🗺️ Getting directions to {destination}...",
            "success": "✅ Route calculated successfully!",
        },
        "unknown": {
            "initial": "❓ I'm not sure what you want me to do. Could you please rephrase your request?",
            "help": "You can ask me to:\n• Book appointments\n• Order groceries\n• Control smart home\n• Read emails\n• Get navigation",
        }
    }
    
    @staticmethod
    def handle(intent, text, entities=None):
        """
        Generate appropriate response for intent
        
        Args:
            intent: Classified intent
            text: Original text
            entities: Extracted entities (optional)
        
        Returns:
            Response text string
        """
        if entities is None:
            entities = {}
        
        responses = ActionHandler.RESPONSES.get(intent, ActionHandler.RESPONSES["unknown"])
        
        # Generate contextual response based on entities
        if intent == "book_appointment" and "time" in entities:
            return responses["with_time"].format(time=entities["time"])
        elif intent == "get_navigation" and "destination" in entities:
            return responses["with_destination"].format(destination=entities["destination"])
        else:
            return responses.get("initial", responses.get("help", "I'm here to help!"))

# ============================================================================
# SESSION STATE INITIALIZATION
# ============================================================================

def initialize_session_state():
    """Initialize Streamlit session state variables"""
    if 'history' not in st.session_state:
        st.session_state.history = []
    
    if 'last_transcription' not in st.session_state:
        st.session_state.last_transcription = ""
    
    if 'last_response' not in st.session_state:
        st.session_state.last_response = ""
    
    if 'last_intent' not in st.session_state:
        st.session_state.last_intent = ""
    
    if 'last_confidence' not in st.session_state:
        st.session_state.last_confidence = 0.0
    
    if 'huawei_service' not in st.session_state:
        st.session_state.huawei_service = HuaweiCloudService()

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def add_to_history(text, intent, response, confidence):
    """Add command to history"""
    st.session_state.history.append({
        "text": text,
        "intent": intent,
        "response": response,
        "confidence": confidence,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    })
    
    # Keep only last 20 items
    if len(st.session_state.history) > 20:
        st.session_state.history = st.session_state.history[-20:]

def format_intent_name(intent):
    """Format intent name for display"""
    return intent.replace("_", " ").title()

def get_intent_icon(intent):
    """Get emoji icon for intent"""
    icons = {
        "book_appointment": "📅",
        "order_groceries": "🛒",
        "control_smart_home": "🏠",
        "read_email": "📧",
        "get_navigation": "🗺️",
        "unknown": "❓"
    }
    return icons.get(intent, "💬")

# ============================================================================
# MAIN APPLICATION
# ============================================================================

def main():
    """Main application function"""
    
    # Initialize session state
    initialize_session_state()
    
    # Header
    st.markdown('<h1 class="main-header">🎤 Voice Assistant for Accessibility</h1>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Helping people with disabilities interact with digital services through voice</p>', unsafe_allow_html=True)
    
    # Check configuration
    if not Config.is_configured():
        st.error("⚠️ **Huawei Cloud credentials not configured!**")
        st.info("""
        **Please set up your `.env` file with:**
        ```
        HUAWEI_ACCESS_KEY=your_access_key
        HUAWEI_SECRET_KEY=your_secret_key
        HUAWEI_PROJECT_ID=your_project_id
        HUAWEI_REGION=ap-southeast-3
        ```
        
        **How to get credentials:**
        1. Sign up at https://www.huaweicloud.com/intl/en-us/
        2. Go to Console → My Credentials → Access Keys
        3. Create and download access key
        4. Get Project ID from Projects tab
        """)
        st.stop()
    
    # ========================================================================
    # SIDEBAR - Settings & History
    # ========================================================================
    
    with st.sidebar:
        st.header("⚙️ Settings")
        
        # Credentials status
        st.success("✅ Credentials configured")
        st.caption(f"Region: {Config.HUAWEI_REGION}")
        
        st.divider()
        
        # Voice settings
        st.subheader("🔊 Voice Settings")
        
        language = st.selectbox(
            "Speech Recognition Language",
            ["English", "Chinese"],
            index=0,
            help="Select the language for speech recognition"
        )
        
        language_code = "english_8k_common" if language == "English" else "chinese_8k_common"
        
        tts_voice = st.selectbox(
            "Text-to-Speech Voice",
            ["xiaoyan", "xiaoyu", "xiaomei", "xiaolin"],
            index=0,
            help="Select the voice for audio responses"
        )
        
        tts_speed = st.slider("Speech Speed", -100, 100, 0, help="Adjust speech speed")
        tts_volume = st.slider("Volume", -10, 10, 0, help="Adjust volume")
        
        st.divider()
        
        # Command history
        st.subheader("📜 Command History")
        
        if st.session_state.history:
            for item in reversed(st.session_state.history[-5:]):
                with st.expander(
                    f"{get_intent_icon(item['intent'])} {format_intent_name(item['intent'])} - {item['timestamp'].split()[1]}", 
                    expanded=False
                ):
                    st.write(f"**You:** {item['text']}")
                    st.write(f"**Assistant:** {item['response']}")
                    st.caption(f"Confidence: {item['confidence']:.0%}")
        else:
            st.info("No commands yet. Try recording or typing!")
        
        if st.button("🗑️ Clear History", use_container_width=True):
            st.session_state.history = []
            st.rerun()
        
        st.divider()
        
        # Quick tips
        st.subheader("💡 Quick Tips")
        st.caption("• Start with text input to test")
        st.caption("• Keep commands short and clear")
        st.caption("• Check history for past commands")
        st.caption("• Adjust voice settings as needed")
    
    # ========================================================================
    # MAIN AREA - Voice Input & Response
    # ========================================================================
    
    col1, col2 = st.columns([3, 2])
    
    with col1:
        st.subheader("🎙️ Voice Input")
        
        # Voice recording section
        if AUDIO_RECORDER_AVAILABLE:
            audio_bytes = audio_recorder(
                text="Click to record voice command",
                recording_color="#e74c3c",
                neutral_color="#3498db",
                icon_size="3x",
                key="voice_recorder"
            )
            
            if audio_bytes:
                st.audio(audio_bytes, format="audio/wav")
                
                with st.spinner("🔄 Processing your voice command..."):
                    # Speech to Text
                    result = st.session_state.huawei_service.speech_to_text(
                        audio_bytes,
                        audio_format="wav",
                        language=language_code
                    )
                    
                    if result.get("success"):
                        transcription = result["text"]
                        asr_confidence = result["confidence"]
                        
                        st.success(f"✅ Transcription: **{transcription}**")
                        st.caption(f"ASR Confidence: {asr_confidence:.0%}")
                        
                        # Classify intent
                        intent_result = IntentClassifier.classify(transcription)
                        intent = intent_result["intent"]
                        confidence = intent_result["confidence"]
                        
                        # Extract entities
                        entities = IntentClassifier.extract_entities(transcription, intent)
                        
                        # Generate response
                        response = ActionHandler.handle(intent, transcription, entities)
                        
                        # Update session state
                        st.session_state.last_transcription = transcription
                        st.session_state.last_response = response
                        st.session_state.last_intent = intent
                        st.session_state.last_confidence = confidence
                        
                        # Add to history
                        add_to_history(transcription, intent, response, confidence)
                        
                        # Generate TTS
                        with st.spinner("🔊 Generating audio response..."):
                            audio_response = st.session_state.huawei_service.text_to_speech(
                                response,
                                voice=tts_voice,
                                speed=tts_speed,
                                volume=tts_volume
                            )
                        
                        if audio_response:
                            st.success("✅ Voice processed successfully!")
                            st.audio(audio_response, format="audio/wav")
                        
                        st.rerun()
                    else:
                        st.error(f"❌ {result.get('error')}")
        else:
            st.warning("⚠️ Voice recording not available. Please install: `pip install streamlit-audio-recorder`")
        
        st.divider()
        
        # Text input for testing
        st.subheader("⌨️ Text Input (for testing)")
        
        with st.form("text_input_form", clear_on_submit=True):
            text_input = st.text_input(
                "Enter your command:",
                placeholder="e.g., Book an appointment tomorrow at 3 PM",
                help="Type a command to test intent classification"
            )
            
            col_submit, col_clear = st.columns([3, 1])
            
            with col_submit:
                submit_button = st.form_submit_button("🚀 Process Command", use_container_width=True)
            
            with col_clear:
                clear_button = st.form_submit_button("🔄 Clear", use_container_width=True)
            
            if submit_button and text_input:
                with st.spinner("Processing..."):
                    # Classify intent
                    intent_result = IntentClassifier.classify(text_input)
                    intent = intent_result["intent"]
                    confidence = intent_result["confidence"]
                    
                    # Extract entities
                    entities = IntentClassifier.extract_entities(text_input, intent)
                    
                    # Generate response
                    response = ActionHandler.handle(intent, text_input, entities)
                    
                    # Update session state
                    st.session_state.last_transcription = text_input
                    st.session_state.last_response = response
                    st.session_state.last_intent = intent
                    st.session_state.last_confidence = confidence
                    
                    # Add to history
                    add_to_history(text_input, intent, response, confidence)
                    
                    st.rerun()
    
    with col2:
        st.subheader("💬 Assistant Response")
        
        if st.session_state.last_transcription:
            # Display transcription
            st.markdown("**You said:**")
            st.info(st.session_state.last_transcription)
            
            # Display intent
            intent_icon = get_intent_icon(st.session_state.last_intent)
            intent_name = format_intent_name(st.session_state.last_intent)
            
            st.markdown(f"""
                <div class="intent-badge">
                    {intent_icon} {intent_name}
                </div>
            """, unsafe_allow_html=True)
            
            # Display confidence
            confidence_pct = st.session_state.last_confidence * 100
            st.progress(st.session_state.last_confidence)
            st.caption(f"Confidence: {confidence_pct:.1f}%")
            
            # Display response
            st.markdown("**Assistant response:**")
            st.markdown(f'<div class="response-box">{st.session_state.last_response}</div>', unsafe_allow_html=True)
        else:
            st.info("👆 Record or type a command to get started!")
            st.caption("Try saying: 'Book an appointment tomorrow'")
    
    # ========================================================================
    # FEATURES SHOWCASE
    # ========================================================================
    
    st.divider()
    st.subheader("🌟 Available Features")
    
    feat_cols = st.columns(3)
    
    features = [
        {
            "icon": "📅",
            "title": "Appointments",
            "items": ["Book doctor visits", "Schedule meetings", "Set reminders", "Manage calendar"]
        },
        {
            "icon": "🛒",
            "title": "Groceries",
            "items": ["Order items", "Check inventory", "Manage cart", "Track deliveries"]
        },
        {
            "icon": "🏠",
            "title": "Smart Home",
            "items": ["Control lights", "Adjust temperature", "Lock doors", "Manage devices"]
        },
        {
            "icon": "📧",
            "title": "Email",
            "items": ["Read messages", "Send emails", "Check inbox", "Manage folders"]
        },
        {
            "icon": "🗺️",
            "title": "Navigation",
            "items": ["Get directions", "Find places", "Traffic updates", "Route planning"]
        },
    ]
    
    for i, feature in enumerate(features):
        with feat_cols[i % 3]:
            st.markdown(f"""
                <div class="feature-card">
                    <h3 style="margin-bottom: 10px;">{feature['icon']} {feature['title']}</h3>
                    <ul style="margin-left: 20px; font-size: 0.9rem;">
                        {''.join([f'<li>{item}</li>' for item in feature['items']])}
                    </ul>
                </div>
            """, unsafe_allow_html=True)
    
    # ========================================================================
    # FOOTER
    # ========================================================================
    
    st.divider()
    
    footer_cols = st.columns([2, 1, 1])
    
    with footer_cols[0]:
        st.caption("🚀 **Voice-to-Action Smart Assistant v1.0**")
        st.caption("Built with Streamlit & Huawei Cloud")
    
    with footer_cols[1]:
        st.caption("📊 **Total Commands:**")
        st.caption(f"{len(st.session_state.history)} processed")
    
    with footer_cols[2]:
        if st.button("ℹ️ About", use_container_width=True):
            st.info("""
            **Voice Assistant for Accessibility**
            
            This application helps people with disabilities interact with digital services through voice commands.
            
            **Powered by:**
            - Huawei Cloud SIS (Speech Recognition & TTS)
            - Huawei Cloud NLP (Intent Classification)
            - Streamlit (User Interface)
            
            **Version:** 1.0.0
            """)

# ============================================================================
# RUN APPLICATION
# ============================================================================

if __name__ == "__main__":
    main()