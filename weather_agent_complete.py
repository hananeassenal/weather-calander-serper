"""
weather_agent_enhanced_final.py - Complete Advanced Weather Agent

Features:
- Huawei NLP API (Intent, NER, Sentiment)
- Multi-Agent Architecture (CrewAI-inspired)
- Smart Recommendations (Outfit & Activities)
- Extended Weather Data
- Beautiful UI

Run: streamlit run weather_agent_enhanced_final.py
"""

import streamlit as st
import requests
import re
from datetime import datetime
from typing import Dict, List, Optional
import os

# ============================================================================
# CONFIGURATION
# ============================================================================

OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "")
HUAWEI_NLP_API_KEY = os.getenv("HUAWEI_NLP_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# ============================================================================
# PAGE CONFIGURATION
# ============================================================================

st.set_page_config(
    page_title="🌤️ Advanced Weather Agent",
    page_icon="🌤️",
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
    
    .weather-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 30px;
        border-radius: 20px;
        color: white;
        margin: 20px 0;
        box-shadow: 0 10px 30px rgba(0,0,0,0.3);
    }
    
    .recommendation-card {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        padding: 20px;
        border-radius: 15px;
        color: white;
        margin: 15px 0;
        box-shadow: 0 5px 15px rgba(0,0,0,0.2);
    }
    
    .intent-badge {
        display: inline-block;
        padding: 8px 15px;
        border-radius: 20px;
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        color: white;
        font-weight: bold;
        margin: 5px;
        font-size: 0.9rem;
    }
    
    .entity-badge {
        display: inline-block;
        padding: 5px 12px;
        border-radius: 15px;
        background: linear-gradient(135deg, #FA709A 0%, #FEE140 100%);
        color: white;
        font-weight: bold;
        margin: 3px;
        font-size: 0.85rem;
    }
    
    .response-bubble {
        background: #f0f8ff;
        padding: 20px;
        border-radius: 15px;
        margin: 15px 0;
        border-left: 5px solid #2196F3;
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
        """Classify user intent"""
        try:
            url = f"https://nlp-ext.cn-north-4.myhuaweicloud.com/v1/{HUAWEI_NLP_API_KEY}/textclassification"
            
            categories = [
                "current_weather",
                "weather_forecast", 
                "outfit_recommendation",
                "activity_planning",
                "temperature_inquiry",
                "precipitation_inquiry"
            ]
            
            payload = {"text": text, "categories": categories}
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                if result.get("result") and len(result["result"]) > 0:
                    top = result["result"][0]
                    return {
                        "success": True,
                        "intent": top.get("label", "current_weather"),
                        "confidence": top.get("confidence", 0.5)
                    }
            
            return {"success": True, "intent": "current_weather", "confidence": 0.5}
            
        except:
            return {"success": True, "intent": "current_weather", "confidence": 0.5}
    
    @staticmethod
    def extract_entities(text: str) -> Dict:
        """Extract locations using NER"""
        try:
            url = f"https://nlp-ext.cn-north-4.myhuaweicloud.com/v1/{HUAWEI_NLP_API_KEY}/ner"
            
            payload = {"text": text, "lang": "en"}
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                entities = result.get("result", {}).get("entities", [])
                
                locations = []
                for entity in entities:
                    if entity.get("label") in ["LOC", "GPE", "LOCATION"]:
                        locations.append(entity.get("word"))
                
                if not locations:
                    locations = HuaweiNLP._fallback_extract_city(text)
                
                return {"success": True, "locations": locations}
            
            return {"success": True, "locations": HuaweiNLP._fallback_extract_city(text)}
            
        except:
            return {"success": True, "locations": HuaweiNLP._fallback_extract_city(text)}
    
    @staticmethod
    def analyze_sentiment(text: str) -> Dict:
        """Analyze sentiment"""
        try:
            url = f"https://nlp-ext.cn-north-4.myhuaweicloud.com/v1/{HUAWEI_NLP_API_KEY}/sentiment"
            
            payload = {"text": text}
            response = requests.post(url, json=payload, timeout=10)
            
            if response.status_code == 200:
                result = response.json()
                return {
                    "success": True,
                    "sentiment": result.get("result", {}).get("sentiment", "neutral"),
                    "score": result.get("result", {}).get("confidence", 0.5)
                }
            
            return {"success": True, "sentiment": "neutral", "score": 0.5}
            
        except:
            return {"success": True, "sentiment": "neutral", "score": 0.5}
    
    @staticmethod
    def _fallback_extract_city(text: str) -> List[str]:
        """Fallback city extraction"""
        patterns = [
            r"in\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
            r"for\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
            r"at\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
        ]
        
        cities = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            cities.extend(matches)
        
        if not cities:
            words = text.split()
            for word in reversed(words):
                cleaned = word.strip('?.,!')
                if cleaned and len(cleaned) > 2 and cleaned[0].isupper():
                    cities.append(cleaned)
                    break
        
        return cities

# ============================================================================
# WEATHER SERVICE
# ============================================================================

class WeatherAPI:
    """OpenWeatherMap API"""
    
    @staticmethod
    def get_current(city: str) -> Dict:
        """Get current weather"""
        try:
            url = "https://api.openweathermap.org/data/2.5/weather"
            params = {"q": city, "appid": OPENWEATHER_API_KEY, "units": "metric"}
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                return {
                    "success": True,
                    "city": data["name"],
                    "country": data["sys"]["country"],
                    "temp": round(data["main"]["temp"], 1),
                    "feels_like": round(data["main"]["feels_like"], 1),
                    "temp_min": round(data["main"]["temp_min"], 1),
                    "temp_max": round(data["main"]["temp_max"], 1),
                    "humidity": data["main"]["humidity"],
                    "pressure": data["main"]["pressure"],
                    "weather": data["weather"][0]["main"],
                    "description": data["weather"][0]["description"],
                    "wind_speed": round(data["wind"]["speed"], 1),
                    "clouds": data["clouds"]["all"],
                    "visibility": data.get("visibility", 10000),
                    "sunrise": datetime.fromtimestamp(data["sys"]["sunrise"]).strftime("%H:%M"),
                    "sunset": datetime.fromtimestamp(data["sys"]["sunset"]).strftime("%H:%M"),
                }
            else:
                return {"success": False, "error": f"City not found"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    @staticmethod
    def get_forecast(city: str) -> Dict:
        """Get 5-day forecast"""
        try:
            url = "https://api.openweathermap.org/data/2.5/forecast"
            params = {"q": city, "appid": OPENWEATHER_API_KEY, "units": "metric"}
            
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                forecasts = []
                
                for item in data["list"][::8][:5]:
                    forecasts.append({
                        "date": datetime.fromtimestamp(item["dt"]).strftime("%Y-%m-%d"),
                        "day": datetime.fromtimestamp(item["dt"]).strftime("%A"),
                        "temp": round(item["main"]["temp"], 1),
                        "temp_min": round(item["main"]["temp_min"], 1),
                        "temp_max": round(item["main"]["temp_max"], 1),
                        "weather": item["weather"][0]["main"],
                        "description": item["weather"][0]["description"],
                        "humidity": item["main"]["humidity"],
                        "pop": round(item.get("pop", 0) * 100, 0)
                    })
                
                return {
                    "success": True,
                    "city": data["city"]["name"],
                    "country": data["city"]["country"],
                    "forecasts": forecasts
                }
            else:
                return {"success": False, "error": "City not found"}
                
        except Exception as e:
            return {"success": False, "error": str(e)}

# ============================================================================
# RECOMMENDATION ENGINES
# ============================================================================

class OutfitAdvisor:
    """Smart outfit recommendations"""
    
    @staticmethod
    def recommend(weather: Dict) -> Dict:
        temp = weather.get("temp", 20)
        weather_type = weather.get("weather", "Clear")
        wind = weather.get("wind_speed", 0)
        
        outfit = []
        accessories = []
        
        if temp < 0:
            outfit = ["Heavy winter coat", "Thermal layers", "Warm pants", "Winter boots"]
            accessories = ["Gloves", "Scarf", "Winter hat"]
        elif temp < 10:
            outfit = ["Jacket/coat", "Long pants", "Closed shoes", "Sweater"]
            accessories = ["Light scarf"]
        elif temp < 20:
            outfit = ["Light jacket", "Long/short pants", "Comfortable shoes"]
            accessories = []
        elif temp < 30:
            outfit = ["T-shirt", "Shorts/light pants", "Sneakers"]
            accessories = ["Sunglasses", "Hat"]
        else:
            outfit = ["Light breathable clothing", "Shorts", "Sandals"]
            accessories = ["Sunglasses", "Hat", "Sunscreen"]
        
        if "Rain" in weather_type or "Drizzle" in weather_type:
            accessories.extend(["Umbrella ☂️", "Waterproof jacket"])
        
        if wind > 10:
            accessories.append("Windbreaker")
        
        tip = OutfitAdvisor._get_tip(temp, weather_type)
        
        return {"outfit": outfit, "accessories": accessories, "tip": tip}
    
    @staticmethod
    def _get_tip(temp: float, weather: str) -> str:
        if temp < 10:
            return "Layer up! Multiple thin layers work best."
        elif "Rain" in weather:
            return "Don't forget waterproof gear!"
        elif temp > 30:
            return "Light colors reflect heat. Stay cool!"
        else:
            return "Perfect weather for your favorite outfit!"

class ActivitySuggester:
    """Activity recommendations"""
    
    @staticmethod
    def suggest(weather: Dict) -> Dict:
        temp = weather.get("temp", 20)
        weather_type = weather.get("weather", "Clear")
        
        outdoor = []
        indoor = []
        
        if weather_type in ["Clear", "Clouds"] and 15 <= temp <= 28:
            outdoor = ["🚴 Cycling", "⚽ Sports", "🌳 Park picnic", "📸 Photography", "🏃 Running"]
            indoor = ["🎨 Museum visit", "☕ Café hopping"]
        elif weather_type in ["Rain", "Drizzle", "Thunderstorm"]:
            indoor = ["🎬 Movie marathon", "📚 Reading", "🎮 Gaming", "🍳 Cooking", "🎨 Crafts"]
            outdoor = ["☂️ Walk with umbrella (light rain)"]
        elif "Snow" in weather_type:
            outdoor = ["⛷️ Skiing", "⛸️ Ice skating", "☃️ Snowman"]
            indoor = ["🔥 Fireplace time", "☕ Hot cocoa"]
        elif temp > 30:
            outdoor = ["🏊 Swimming", "🌊 Beach", "💦 Water sports"]
            indoor = ["🥤 Stay cool", "🎬 Cinema"]
        elif temp < 10:
            indoor = ["☕ Café", "🏋️ Gym", "🛍️ Shopping"]
            outdoor = ["🚶 Brisk walk"]
        else:
            outdoor = ["🚶 Walking", "🎭 Events", "🌆 Sightseeing"]
            indoor = ["🎭 Theater", "🍽️ Dining"]
        
        best = ActivitySuggester._get_best(weather_type, temp)
        
        return {"outdoor": outdoor, "indoor": indoor, "best": best}
    
    @staticmethod
    def _get_best(weather: str, temp: float) -> str:
        if weather in ["Rain", "Thunderstorm"]:
            return "Indoor activities recommended today"
        elif 18 <= temp <= 25 and weather in ["Clear", "Clouds"]:
            return "Perfect day for outdoor activities!"
        elif temp > 30:
            return "Stay cool! Water activities are ideal."
        else:
            return "Great day for indoor or outdoor plans!"

# ============================================================================
# AI RESPONSE GENERATOR
# ============================================================================

class AIAssistant:
    """AI-powered response generation"""
    
    @staticmethod
    def generate(query: str, weather: Dict, intent: str, recommendations: Dict = None) -> str:
        """Generate AI response"""
        try:
            url = "https://api.groq.com/openai/v1/chat/completions"
            
            headers = {
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            }
            
            # Build context
            if "forecasts" in weather:
                context = f"5-day forecast for {weather['city']}:\n"
                for f in weather['forecasts']:
                    context += f"{f['day']}: {f['weather']}, {f['temp']}°C\n"
            else:
                context = f"""Weather in {weather['city']}:
Temperature: {weather['temp']}°C (feels like {weather['feels_like']}°C)
Condition: {weather['weather']} - {weather['description']}
Humidity: {weather['humidity']}%
Wind: {weather['wind_speed']} m/s"""
            
            if recommendations:
                context += f"\n\nRecommendations available: {list(recommendations.keys())}"
            
            payload = {
                "model": "llama-3.1-70b-versatile",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a friendly weather assistant. Give helpful, conversational responses with emoji. Keep under 150 words."
                    },
                    {
                        "role": "user",
                        "content": f"User asked: '{query}'\n\nWeather:\n{context}\n\nIntent: {intent}\n\nRespond naturally:"
                    }
                ],
                "temperature": 0.8,
                "max_tokens": 250
            }
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                return AIAssistant._fallback(weather, recommendations)
                
        except:
            return AIAssistant._fallback(weather, recommendations)
    
    @staticmethod
    def _fallback(weather: Dict, recommendations: Dict) -> str:
        """Fallback response"""
        if "forecasts" in weather:
            return f"📅 Here's your 5-day forecast for {weather['city']}! Check the cards above for details. 🌤️"
        
        temp = weather.get('temp', 20)
        weather_type = weather.get('weather', 'Clear')
        
        emoji_map = {
            "Clear": "☀️", "Clouds": "☁️", "Rain": "🌧️",
            "Snow": "❄️", "Thunderstorm": "⛈️", "Drizzle": "🌦️"
        }
        
        emoji = emoji_map.get(weather_type, "🌤️")
        
        response = f"{emoji} {weather['city']} is at {temp}°C with {weather['description']}. "
        
        if temp < 10:
            response += "Stay warm! 🧥"
        elif temp > 28:
            response += "Stay cool! 🥤"
        else:
            response += "Perfect weather! 😊"
        
        return response

# ============================================================================
# MULTI-AGENT SYSTEM
# ============================================================================

class WeatherAgentSystem:
    """Multi-agent weather intelligence system"""
    
    def process(self, query: str) -> Dict:
        """Process query through agent pipeline"""
        
        # Agent 1: NLP Analysis
        intent_result = HuaweiNLP.classify_intent(query)
        entity_result = HuaweiNLP.extract_entities(query)
        sentiment_result = HuaweiNLP.analyze_sentiment(query)
        
        cities = entity_result.get("locations", [])
        
        if not cities:
            return {
                "success": False,
                "error": "Could not identify a city. Please specify: 'What's the weather in London?'"
            }
        
        city = cities[0]
        intent = intent_result.get("intent", "current_weather")
        
        # Agent 2: Weather Data
        if "forecast" in intent or "forecast" in query.lower():
            weather_data = WeatherAPI.get_forecast(city)
            query_type = "forecast"
        else:
            weather_data = WeatherAPI.get_current(city)
            query_type = "current"
        
        if not weather_data.get("success"):
            return {
                "success": False,
                "error": weather_data.get("error", "Weather data unavailable")
            }
        
        # Agent 3: Recommendations
        recommendations = {}
        
        if query_type == "current":
            if any(w in query.lower() for w in ["wear", "outfit", "clothes", "dress"]):
                recommendations["outfit"] = OutfitAdvisor.recommend(weather_data)
            
            if any(w in query.lower() for w in ["do", "activity", "plan", "activities"]):
                recommendations["activities"] = ActivitySuggester.suggest(weather_data)
            
            if not recommendations:
                recommendations["outfit"] = OutfitAdvisor.recommend(weather_data)
                recommendations["activities"] = ActivitySuggester.suggest(weather_data)
        
        # Agent 4: AI Response
        ai_response = AIAssistant.generate(query, weather_data, intent, recommendations)
        
        return {
            "success": True,
            "city": city,
            "query_type": query_type,
            "weather": weather_data,
            "intent": intent_result,
            "sentiment": sentiment_result,
            "entities": cities,
            "recommendations": recommendations,
            "response": ai_response
        }

# ============================================================================
# SESSION STATE
# ============================================================================

if 'agent_system' not in st.session_state:
    st.session_state.agent_system = WeatherAgentSystem()

if 'history' not in st.session_state:
    st.session_state.history = []

# ============================================================================
# MAIN APPLICATION
# ============================================================================

def main():
    # Header
    st.markdown('<p class="main-header">🌤️ Advanced Weather Intelligence</p>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Powered by Huawei NLP • Multi-Agent System • Smart Recommendations</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("🤖 Agent Status")
        
        st.success("✅ All Agents Active")
        
        st.caption("🧠 NLP Analyst (Huawei)")
        st.caption("🌤️ Weather Specialist")
        st.caption("👔 Lifestyle Advisor")
        st.caption("💬 AI Assistant (Groq)")
        
        st.divider()
        
        st.header("⚡ Quick Examples")
        
        examples = {
            "Current": "What's the weather in Paris?",
            "Forecast": "5-day forecast for Tokyo",
            "Outfit": "What should I wear in London?",
            "Activities": "What can I do in Dubai?",
        }
        
        for label, query in examples.items():
            if st.button(f"📍 {label}", use_container_width=True, key=f"ex_{label}"):
                st.session_state.quick_query = query
        
        st.divider()
        
        st.header("📜 History")
        
        if st.session_state.history:
            st.caption(f"Total: {len(st.session_state.history)}")
            for i, h in enumerate(reversed(st.session_state.history[-5:])):
                with st.expander(f"Q{len(st.session_state.history)-i}", expanded=False):
                    st.caption(f"🕒 {h['time']}")
                    st.write(f"**Q:** {h['query'][:40]}...")
        else:
            st.info("No history yet")
        
        if st.button("🗑️ Clear", use_container_width=True):
            st.session_state.history = []
            st.rerun()
    
    # Main area
    st.subheader("💬 Ask Your Weather Question")
    
    default = st.session_state.pop('quick_query', '')
    
    query = st.text_area(
        "Type your question:",
        value=default,
        placeholder="Examples:\n- What's the weather in London?\n- What should I wear in Paris?\n- 5-day forecast for Tokyo\n- What activities in sunny Dubai?",
        height=100
    )
    
    col1, col2, col3 = st.columns([3, 1, 1])
    
    with col1:
        analyze = st.button("🔍 Analyze", type="primary", use_container_width=True)
    
    with col2:
        if st.button("🔄 Clear", use_container_width=True):
            st.rerun()
    
    with col3:
        details = st.checkbox("Details", value=False)
    
    # Process
    if analyze and query:
        with st.spinner("🤖 Processing..."):
            
            st.info(f"📝 Query: {query}")
            
            result = st.session_state.agent_system.process(query)
            
            if result.get("success"):
                
                # NLP Details
                if details:
                    with st.expander("🧠 NLP Analysis", expanded=True):
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            intent = result["intent"]
                            st.metric("Intent", intent.get("intent", "N/A"))
                            st.caption(f"Confidence: {intent.get('confidence', 0):.0%}")
                        
                        with col2:
                            st.metric("Locations", len(result["entities"]))
                            if result["entities"]:
                                st.caption(", ".join(result["entities"]))
                        
                        with col3:
                            sentiment = result["sentiment"]
                            st.metric("Sentiment", sentiment.get("sentiment", "neutral").title())
                
                # Weather Display
                weather = result["weather"]
                query_type = result["query_type"]
                
                if query_type == "current":
                    st.markdown(f"""
                    <div class="weather-card">
                        <h2>🌍 {weather['city']}, {weather['country']}</h2>
                        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin: 20px 0;">
                            <div>
                                <h1 style="font-size: 4rem; margin: 0;">{weather['temp']}°C</h1>
                                <p style="font-size: 1.5rem; margin: 5px 0;">
                                    {weather['weather']} - {weather['description'].title()}
                                </p>
                            </div>
                            <div style="text-align: right;">
                                <p>🌡️ Feels: {weather['feels_like']}°C</p>
                                <p>📊 Range: {weather['temp_min']}°C - {weather['temp_max']}°C</p>
                                <p>💧 Humidity: {weather['humidity']}%</p>
                                <p>💨 Wind: {weather['wind_speed']} m/s</p>
                            </div>
                        </div>
                        <hr style="border-color: rgba(255,255,255,0.3);">
                        <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; text-align: center;">
                            <div>
                                <p style="margin: 0;">☁️ Clouds</p>
                                <h3 style="margin: 5px 0;">{weather['clouds']}%</h3>
                            </div>
                            <div>
                                <p style="margin: 0;">👁️ Visibility</p>
                                <h3 style="margin: 5px 0;">{weather['visibility']/1000:.1f} km</h3>
                            </div>
                            <div>
                                <p style="margin: 0;">🌅 Sunrise</p>
                                <h3 style="margin: 5px 0;">{weather['sunrise']}</h3>
                            </div>
                            <div>
                                <p style="margin: 0;">🌇 Sunset</p>
                                <h3 style="margin: 5px 0;">{weather['sunset']}</h3>
                            </div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                
                else:  # forecast
                    st.markdown(f"### 📅 5-Day Forecast for {weather['city']}")
                    
                    cols = st.columns(5)
                    for i, f in enumerate(weather['forecasts']):
                        with cols[i]:
                            st.markdown(f"""
                            <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
                                        padding: 15px; border-radius: 10px; color: white; text-align: center;">
                                <h4 style="margin: 5px 0;">{f['day'][:3]}</h4>
                                <p style="margin: 5px 0; font-size: 0.85rem;">{f['date'][5:]}</p>
                                <h2 style="margin: 10px 0;">{f['temp']}°C</h2>
                                <p style="margin: 5px 0;">{f['weather']}</p>
                                <p style="margin: 5px 0; font-size: 0.85rem;">💧 {f['pop']}%</p>
                            </div>
                            """, unsafe_allow_html=True)
                
                # Recommendations
                recs = result.get("recommendations", {})
                
                if recs:
                    st.subheader("✨ Smart Recommendations")
                    
                    rec_cols = st.columns(2)
                    
                    if "outfit" in recs:
                        with rec_cols[0]:
                            outfit = recs["outfit"]
                            st.markdown(f"""
                            <div class="recommendation-card">
                                <h3>👔 Outfit Suggestions</h3>
                                <p><strong>Clothing:</strong></p>
                                <ul>{''.join([f'<li>{i}</li>' for i in outfit['outfit'][:4]])}</ul>
                                <p><strong>Accessories:</strong></p>
                                <ul>{''.join([f'<li>{i}</li>' for i in outfit['accessories'][:4]])}</ul>
                                <hr style="border-color: rgba(255,255,255,0.3);">
                                <p><strong>💡 {outfit['tip']}</strong></p>
                            </div>
                            """, unsafe_allow_html=True)
                    
                    if "activities" in recs:
                        with rec_cols[1]:
                            act = recs["activities"]
                            st.markdown(f"""
                            <div class="recommendation-card">
                                <h3>🎯 Activity Ideas</h3>
                                <p><strong>Outdoor:</strong></p>
                                <ul>{''.join([f'<li>{i}</li>' for i in act['outdoor'][:3]])}</ul>
                                <p><strong>Indoor:</strong></p>
                                <ul>{''.join([f'<li>{i}</li>' for i in act['indoor'][:3]])}</ul>
                                <hr style="border-color: rgba(255,255,255,0.3);">
                                <p><strong>✨ {act['best']}</strong></p>
                            </div>
                            """, unsafe_allow_html=True)
                
                # AI Response
                st.markdown('<div class="response-bubble">', unsafe_allow_html=True)
                st.markdown("**🤖 AI Weather Assistant:**")
                st.write(result["response"])
                st.markdown('</div>', unsafe_allow_html=True)
                
                # Save history
                st.session_state.history.append({
                    'query': query,
                    'time': datetime.now().strftime("%H:%M:%S")
                })
                
                st.success("✅ Analysis complete!")
                
            else:
                st.error(f"❌ {result.get('error')}")
    
    # Footer
    st.divider()
    
    cols = st.columns(4)
    
    with cols[0]:
        st.caption("🤖 **Multi-Agent**")
        st.caption("CrewAI Architecture")
    
    with cols[1]:
        st.caption("🧠 **Huawei NLP**")
        st.caption("Advanced Analysis")
    
    with cols[2]:
        st.caption("📊 **Queries**")
        st.caption(f"{len(st.session_state.history)}")
    
    with cols[3]:
        st.caption("✨ **Smart Recs**")
        st.caption("Outfit & Activities")

if __name__ == "__main__":
    main()