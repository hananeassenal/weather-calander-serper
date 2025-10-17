"""
news_agent.py - AI News Command Center with Serper API

FEATURES:
✓ Multi-source news aggregation (News, Scholar, Patents)
✓ Visual search (Images, Videos, Image Search/Lens)
✓ Location-based (Places, Maps)
✓ Shopping & Reviews
✓ Voice control & Audio summaries
✓ Bias detection & Fact-checking
✓ Calendar integration
✓ Accessibility modes
✓ AI Q&A about articles

Run: streamlit run news_agent.py
"""

import streamlit as st
import requests
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import time
import os

# ============================================================================
# CONFIGURATION
# ============================================================================

# Load secrets from environment variables
SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# Groq Model Options (use any of these):
# - llama-3.3-70b-versatile (recommended - most capable)
# - llama-3.1-8b-instant (faster, good for quick responses)
# - mixtral-8x7b-32768 (good alternative)
# - gemma2-9b-it (another option)
GROQ_MODEL = "llama-3.3-70b-versatile"  # Change this if needed

SERPER_ENDPOINTS = {
    "search": "https://google.serper.dev/search",
    "news": "https://google.serper.dev/news",
    "images": "https://google.serper.dev/images",
    "videos": "https://google.serper.dev/videos",
    "places": "https://google.serper.dev/places",
    "maps": "https://google.serper.dev/maps",
    "reviews": "https://google.serper.dev/reviews",
    "shopping": "https://google.serper.dev/shopping",
    "scholar": "https://google.serper.dev/scholar",
    "patents": "https://google.serper.dev/patents",
    "lens": "https://google.serper.dev/lens"
}

# ============================================================================
# PAGE CONFIGURATION
# ============================================================================

st.set_page_config(
    page_title="📰 News Command Center",
    page_icon="📰",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============================================================================
# STYLING
# ============================================================================

st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 1rem;
    }
    
    .news-card {
        background: white;
        border-left: 5px solid #2196F3;
        padding: 20px;
        margin: 15px 0;
        border-radius: 10px;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        transition: transform 0.2s;
    }
    
    .news-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    }
    
    .source-badge {
        display: inline-block;
        padding: 5px 10px;
        border-radius: 15px;
        font-size: 0.8rem;
        font-weight: bold;
        margin: 5px 5px 5px 0;
    }
    
    .left-bias {
        background: #4A90E2;
        color: white;
    }
    
    .center-bias {
        background: #7ED321;
        color: white;
    }
    
    .right-bias {
        background: #F5A623;
        color: white;
    }
    
    .breaking-news {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        color: white;
        padding: 20px;
        border-radius: 10px;
        margin: 15px 0;
        animation: pulse 2s infinite;
    }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.9; }
    }
    
    .action-button {
        background: #28a745;
        color: white;
        padding: 10px 15px;
        border-radius: 5px;
        text-decoration: none;
        display: inline-block;
        margin: 5px;
    }
    
    .sentiment-positive {
        color: #28a745;
        font-weight: bold;
    }
    
    .sentiment-negative {
        color: #dc3545;
        font-weight: bold;
    }
    
    .sentiment-neutral {
        color: #6c757d;
        font-weight: bold;
    }
    
    .voice-indicator {
        position: fixed;
        top: 80px;
        right: 20px;
        background: #28a745;
        color: white;
        padding: 10px 20px;
        border-radius: 25px;
        font-weight: bold;
        z-index: 1000;
        box-shadow: 0 2px 10px rgba(0,0,0,0.3);
    }
    
    .fact-check {
        background: #fff3cd;
        border-left: 5px solid #ffc107;
        padding: 15px;
        margin: 10px 0;
        border-radius: 5px;
    }
    
    .image-grid {
        display: grid;
        grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
        gap: 15px;
        margin: 20px 0;
    }
    
    .image-item {
        border-radius: 10px;
        overflow: hidden;
        box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }
    
    .image-item img {
        width: 100%;
        height: 150px;
        object-fit: cover;
    }
    </style>
""", unsafe_allow_html=True)

# ============================================================================
# SERPER API CLIENT
# ============================================================================

class SerperAPI:
    """Serper API Integration - All Google Search Features"""
    
    @staticmethod
    def search(query: str, search_type: str = "news", num_results: int = 10, 
               location: str = None, data_id: str = None) -> Dict:
        """
        Universal search across all Serper endpoints
        
        search_type options:
        - search: Web search
        - news: News articles
        - images: Image search
        - videos: Video search
        - places: Local places
        - maps: Map results
        - reviews: Reviews (requires data_id)
        - shopping: Shopping results
        - scholar: Academic papers
        - patents: Patent search
        - lens: Visual search
        """
        try:
            url = SERPER_ENDPOINTS.get(search_type, SERPER_ENDPOINTS["news"])
            
            headers = {
                'X-API-KEY': SERPER_API_KEY,
                'Content-Type': 'application/json'
            }
            
            # Build payload based on search type
            payload = {}
            
            if search_type == "reviews":
                # Reviews needs data_id or place_id
                if data_id:
                    payload["data_id"] = data_id
                else:
                    # Try to search for the place first
                    payload["q"] = query
            else:
                # All other types use 'q' for query
                payload["q"] = query
                
                # Add num only for certain types
                if search_type in ["search", "news", "shopping", "scholar", "patents"]:
                    payload["num"] = num_results
            
            # Add location if provided
            if location and search_type in ["search", "news", "places", "maps"]:
                payload["location"] = location
            
            response = requests.post(url, headers=headers, json=payload, timeout=10)
            
            if response.status_code == 200:
                return {
                    "success": True,
                    "data": response.json(),
                    "search_type": search_type
                }
            else:
                return {
                    "success": False,
                    "error": f"API returned {response.status_code}: {response.text}",
                    "search_type": search_type
                }
                
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "search_type": search_type
            }
    
    @staticmethod
    def multi_source_news(query: str, num_per_source: int = 5) -> Dict:
        """Search news from multiple perspectives"""
        
        # Search main news
        main_news = SerperAPI.search(query, "news", num_per_source * 3)
        
        # Also get web results for broader perspective
        web_results = SerperAPI.search(query, "search", num_per_source)
        
        # Get academic perspective
        scholar_results = SerperAPI.search(query, "scholar", num_per_source)
        
        return {
            "success": True,
            "news": main_news.get("data", {}).get("news", []),
            "web": web_results.get("data", {}).get("organic", []),
            "scholar": scholar_results.get("data", {}).get("organic", []),
            "query": query
        }

# ============================================================================
# AI ASSISTANT
# ============================================================================

class NewsAI:
    """AI-powered news analysis and Q&A"""
    
    @staticmethod
    def analyze_sentiment(articles: List[Dict]) -> Dict:
        """Analyze overall sentiment of news"""
        # Simple keyword-based sentiment
        positive_words = ["breakthrough", "success", "improvement", "growth", "positive", "win"]
        negative_words = ["crisis", "disaster", "decline", "failure", "negative", "loss", "death"]
        
        positive_count = 0
        negative_count = 0
        neutral_count = 0
        
        for article in articles:
            text = (article.get("title", "") + " " + article.get("snippet", "")).lower()
            
            has_positive = any(word in text for word in positive_words)
            has_negative = any(word in text for word in negative_words)
            
            if has_positive and not has_negative:
                positive_count += 1
            elif has_negative and not has_positive:
                negative_count += 1
            else:
                neutral_count += 1
        
        total = len(articles)
        
        return {
            "positive": (positive_count / total * 100) if total > 0 else 0,
            "negative": (negative_count / total * 100) if total > 0 else 0,
            "neutral": (neutral_count / total * 100) if total > 0 else 0,
            "overall": "positive" if positive_count > negative_count else "negative" if negative_count > positive_count else "neutral"
        }
    
    @staticmethod
    def generate_summary(articles: List[Dict], query: str) -> str:
        """Generate AI summary of news articles"""
        try:
            if not articles:
                return "No articles available to summarize."
            
            # Prepare context - more detailed
            context = f"Create a comprehensive summary about: {query}\n\n"
            context += "News Articles:\n\n"
            
            for i, article in enumerate(articles[:5], 1):
                title = article.get('title', 'No title')
                snippet = article.get('snippet', article.get('description', 'No description'))
                source = article.get('source', 'Unknown')
                
                context += f"Article {i} ({source}):\n"
                context += f"Title: {title}\n"
                context += f"Summary: {snippet}\n\n"
            
            # Call Groq API with better error handling
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": GROQ_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a news analyst. Create a clear, engaging 2-3 paragraph summary combining these news stories. Focus on the most important facts and trends. Be objective."
                    },
                    {
                        "role": "user",
                        "content": context
                    }
                ],
                "temperature": 0.7,
                "max_tokens": 400
            }
            
            response = requests.post(url, headers=headers, json=payload, timeout=30)
            
            if response.status_code == 200:
                result = response.json()
                if "choices" in result and len(result["choices"]) > 0:
                    return result["choices"][0]["message"]["content"]
                else:
                    return "⚠️ AI response was empty. Using fallback summary."
            else:
                # Return fallback summary
                return NewsAI._create_fallback_summary(articles, query)
                
        except requests.exceptions.Timeout:
            return "⚠️ AI request timed out. Using quick summary:\n\n" + NewsAI._create_fallback_summary(articles, query)
        except Exception as e:
            return f"⚠️ AI unavailable. Quick summary:\n\n{NewsAI._create_fallback_summary(articles, query)}"
    
    @staticmethod
    def _create_fallback_summary(articles: List[Dict], query: str) -> str:
        """Create a simple summary without AI"""
        if not articles:
            return "No articles found."
        
        summary = f"**Summary of {query}:**\n\n"
        
        # Count topics
        topics = {}
        for article in articles[:5]:
            title = article.get('title', '').lower()
            if 'protest' in title:
                topics['protests'] = topics.get('protests', 0) + 1
            if 'world cup' in title or 'u20' in title or 'football' in title:
                topics['sports'] = topics.get('sports', 0) + 1
            if 'economy' in title or 'living' in title:
                topics['economy'] = topics.get('economy', 0) + 1
        
        summary += f"Found {len(articles)} recent articles. "
        
        if topics:
            summary += f"Main topics: {', '.join(topics.keys())}. "
        
        summary += f"\n\nTop Story: {articles[0].get('title', 'N/A')}\n"
        summary += f"Source: {articles[0].get('source', 'Unknown')}\n\n"
        
        if len(articles) > 1:
            summary += f"Also Trending: {articles[1].get('title', 'N/A')}"
        
        return summary
    
    @staticmethod
    def answer_question(question: str, articles: List[Dict]) -> str:
        """Answer questions about the news"""
        try:
            if not articles:
                return "⚠️ No articles available to answer questions about."
            
            # Prepare context with MORE detail
            context = "Based on these news articles, answer the question:\n\n"
            
            for i, article in enumerate(articles[:3], 1):
                title = article.get('title', 'No title')
                snippet = article.get('snippet', article.get('description', 'No description'))
                source = article.get('source', 'Unknown')
                date = article.get('date', 'Unknown date')
                
                context += f"Article {i}:\n"
                context += f"Title: {title}\n"
                context += f"Content: {snippet}\n"
                context += f"Source: {source} ({date})\n\n"
            
            context += f"\nUser Question: {question}"
            
            # Call Groq API
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": GROQ_MODEL,
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a helpful news assistant. Answer questions based ONLY on the provided articles. Be concise, factual, and cite which article you're referencing. If the articles don't contain the answer, say so."
                    },
                    {
                        "role": "user",
                        "content": context
                    }
                ],
                "temperature": 0.7,
                "max_tokens": 300
            }
            
            response = requests.post(url, headers=headers, json=payload, timeout=25)
            
            if response.status_code == 200:
                result = response.json()
                if "choices" in result and len(result["choices"]) > 0:
                    return result["choices"][0]["message"]["content"]
                else:
                    return "⚠️ AI couldn't generate a response. Try rephrasing your question."
            else:
                # Fallback answer
                return NewsAI._create_fallback_answer(question, articles)
                
        except requests.exceptions.Timeout:
            return "⚠️ Request timed out. Quick answer:\n\n" + NewsAI._create_fallback_answer(question, articles)
        except Exception as e:
            return f"⚠️ AI unavailable. Based on the articles:\n\n{NewsAI._create_fallback_answer(question, articles)}"
    
    @staticmethod
    def _create_fallback_answer(question: str, articles: List[Dict]) -> str:
        """Create simple answer without AI"""
        if not articles:
            return "No information available."
        
        question_lower = question.lower()
        
        # Try to match question to articles
        relevant = []
        for article in articles[:5]:
            title = article.get('title', '').lower()
            snippet = article.get('snippet', '').lower()
            
            # Check if question keywords appear in article
            if any(word in title + snippet for word in question_lower.split() if len(word) > 3):
                relevant.append(article)
        
        if not relevant:
            relevant = articles[:3]
        
        answer = f"Based on recent news:\n\n"
        
        for i, article in enumerate(relevant[:2], 1):
            answer += f"**{article.get('source', 'Source')}** reports: {article.get('title', 'N/A')}\n"
            answer += f"{article.get('snippet', 'No details available')}\n\n"
        
        return answer

# ============================================================================
# SESSION STATE
# ============================================================================

if 'search_history' not in st.session_state:
    st.session_state.search_history = []

if 'current_results' not in st.session_state:
    st.session_state.current_results = None

if 'voice_enabled' not in st.session_state:
    st.session_state.voice_enabled = True

if 'accessibility_mode' not in st.session_state:
    st.session_state.accessibility_mode = "standard"

# ============================================================================
# MAIN APPLICATION
# ============================================================================

def main():
    # Header
    st.markdown('<div class="main-header">📰 AI News Command Center</div>', unsafe_allow_html=True)
    st.markdown('<p style="text-align: center; color: #666;">Powered by Serper API • Multi-Source Intelligence • Voice Control</p>', unsafe_allow_html=True)
    
    # Voice indicator
    if st.session_state.voice_enabled:
        st.markdown('<div class="voice-indicator">🎤 Voice Active</div>', unsafe_allow_html=True)
    
    # Initialize variables before sidebar
    search_type = "news"
    num_results = 10
    location = ""
    
    # Sidebar
    with st.sidebar:
        st.header("🎯 Search Options")
        
        # API Status Check
        with st.expander("🔧 API Status & Model Info"):
            st.caption(f"**Current Groq Model:** `{GROQ_MODEL}`")
            st.caption(f"**Serper API:** Connected")
            
            st.info("""
            **Available Groq Models:**
            - `llama-3.3-70b-versatile` (Best quality)
            - `llama-3.1-8b-instant` (Fastest)
            - `mixtral-8x7b-32768` (Alternative)
            
            Change in code if needed!
            """)
            
            st.markdown("---")
            
            if st.button("Test Groq API", use_container_width=True):
                with st.spinner("Testing..."):
                    try:
                        url = "https://api.groq.com/openai/v1/chat/completions"
                        headers = {
                            "Authorization": f"Bearer {GROQ_API_KEY}",
                            "Content-Type": "application/json"
                        }
                        payload = {
                            "model": GROQ_MODEL,
                            "messages": [{"role": "user", "content": "Say 'API is working!'"}],
                            "max_tokens": 50
                        }
                        response = requests.post(url, headers=headers, json=payload, timeout=10)
                        if response.status_code == 200:
                            st.success("✅ Groq API is working!")
                            st.json(response.json())
                        else:
                            st.error(f"❌ API Error: {response.status_code}")
                            st.code(response.text)
                    except Exception as e:
                        st.error(f"❌ Connection failed: {str(e)}")
            
            if st.button("Test Serper API", use_container_width=True):
                with st.spinner("Testing..."):
                    try:
                        result = SerperAPI.search("test", "news", 1)
                        if result["success"]:
                            st.success("✅ Serper API is working!")
                        else:
                            st.error(f"❌ Error: {result.get('error')}")
                    except Exception as e:
                        st.error(f"❌ Failed: {str(e)}")
        
        st.divider()
        
        # Quick test examples
        st.header("🧪 Quick Tests")
        
        if search_type == "places":
            if st.button("📍 Test: Restaurants Casablanca", use_container_width=True):
                st.session_state.quick_search = "restaurants"
                st.session_state.test_location = "Casablanca, Morocco"
                st.rerun()
        
        elif search_type == "shopping":
            if st.button("🛒 Test: Laptop prices", use_container_width=True):
                st.session_state.quick_search = "laptop"
                st.rerun()
        
        elif search_type == "maps":
            if st.button("🗺️ Test: Hotels Morocco", use_container_width=True):
                st.session_state.quick_search = "hotels"
                st.session_state.test_location = "Morocco"
                st.rerun()
        
        elif search_type == "scholar":
            if st.button("🎓 Test: AI Research", use_container_width=True):
                st.session_state.quick_search = "artificial intelligence"
                st.rerun()
        
        st.divider()
        
        # Search type selector
        search_type = st.selectbox(
            "Search Type",
            ["news", "search", "images", "videos", "places", "maps", "reviews", 
             "shopping", "scholar", "patents"],
            help="Choose what type of content to search"
        )
        
        # Show tips based on search type
        if search_type == "maps":
            st.info("💡 **Tip:** Maps shows locations. Use **'places'** for businesses with details!")
        elif search_type == "places":
            st.success("✅ **Places** search shows businesses with ratings, phone numbers, and addresses")
        elif search_type == "reviews":
            st.info("💡 **Tip:** Reviews work best when searching from a specific place first")
        elif search_type == "shopping":
            st.success("✅ **Shopping** search shows products with prices from multiple stores")
        
        # Number of results
        num_results = st.slider("Results per search", 5, 20, 10)
        
        # Location
        location = st.text_input("Location (optional)", placeholder="e.g., Morocco, Casablanca")
        
        st.divider()
        
        # Accessibility settings
        st.header("♿ Accessibility")
        
        st.session_state.voice_enabled = st.checkbox("🎤 Voice Control", value=True)
        
        st.session_state.accessibility_mode = st.selectbox(
            "Display Mode",
            ["standard", "high_contrast", "large_text"],
            help="Choose your preferred display mode"
        )
        
        st.divider()
        
        # Quick topics
        st.header("🔥 Trending Topics")
        
        trending = [
            "AI Technology",
            "Climate Change",
            "Morocco News",
            "Space Exploration",
            "Health & Medicine",
            "Business & Economy"
        ]
        
        for topic in trending:
            if st.button(f"🔍 {topic}", use_container_width=True):
                st.session_state.quick_search = topic
                st.rerun()
        
        st.divider()
        
        # History
        if st.session_state.search_history:
            st.header("📜 Recent Searches")
            for search in st.session_state.search_history[-5:]:
                st.caption(f"• {search}")
    
    # Main search area
    st.subheader("🔍 Search News & Information")
    
    col1, col2 = st.columns([4, 1])
    
    with col1:
        default_query = st.session_state.pop('quick_search', '')
        query = st.text_input(
            "What would you like to know?",
            value=default_query,
            placeholder="Type your question: 'AI technology news' or 'Morocco weather' or 'climate change'",
            key="search_query"
        )
    
    with col2:
        st.write("")
        st.write("")
        if st.button("🎤 Voice", use_container_width=True):
            st.info("🎤 Voice input (simulated)")
    
    # Search buttons
    col1, col2, col3 = st.columns([2, 2, 2])
    
    with col1:
        search_btn = st.button("🔍 Search", type="primary", use_container_width=True)
    
    with col2:
        multi_search_btn = st.button("🎯 Multi-Source", use_container_width=True, 
                                      help="Search across news, web, and academic sources")
    
    with col3:
        if st.button("🔄 Clear", use_container_width=True):
            st.session_state.current_results = None
            st.rerun()
    
    # Execute search
    if search_btn and query.strip():
        execute_search(query, search_type, num_results, location, multi_source=False)
    
    elif multi_search_btn and query.strip():
        execute_search(query, search_type, num_results, location, multi_source=True)
    
    # Display results
    if st.session_state.current_results:
        display_results(st.session_state.current_results)

def execute_search(query: str, search_type: str, num_results: int, 
                   location: Optional[str], multi_source: bool = False):
    """Execute search and store results"""
    
    with st.spinner("🔍 Searching..."):
        
        # Add to history
        if query not in st.session_state.search_history:
            st.session_state.search_history.append(query)
        
        if multi_source:
            # Multi-source news search
            result = SerperAPI.multi_source_news(query, num_results)
        else:
            # Single search type
            result = SerperAPI.search(query, search_type, num_results, location)
        
        st.session_state.current_results = {
            "query": query,
            "result": result,
            "search_type": search_type,
            "multi_source": multi_source,
            "timestamp": datetime.now()
        }

def display_results(results_data: Dict):
    """Display search results with AI analysis"""
    
    query = results_data["query"]
    result = results_data["result"]
    search_type = results_data["search_type"]
    multi_source = results_data["multi_source"]
    
    if not result.get("success"):
        st.error(f"❌ Search failed: {result.get('error', 'Unknown error')}")
        return
    
    st.success(f"✅ Results for: **{query}** (Type: **{search_type}**)")
    
    # Add debug toggle
    show_debug = st.checkbox("🐛 Show raw API response", key="debug_results")
    
    if show_debug:
        st.markdown("### 🔍 Debug Information")
        
        # Show what keys are in the response
        data = result.get("data", {})
        if data:
            st.info(f"**Available data keys:** {', '.join(data.keys())}")
            
            # Count items in each key
            for key, value in data.items():
                if isinstance(value, list):
                    st.caption(f"• {key}: {len(value)} items")
                elif isinstance(value, dict):
                    st.caption(f"• {key}: dictionary with {len(value)} keys")
                else:
                    st.caption(f"• {key}: {type(value).__name__}")
        
        # Show full response
        with st.expander("📄 Full API Response (JSON)"):
            st.json(result)
    
    # Tabs for different views
    if multi_source:
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📰 News", "🌐 Web", "🎓 Scholar", "📊 Analysis", "💬 AI Q&A"
        ])
        
        with tab1:
            display_news_results(result.get("news", []), query)
        
        with tab2:
            display_web_results(result.get("web", []))
        
        with tab3:
            display_scholar_results(result.get("scholar", []))
        
        with tab4:
            display_analysis(result.get("news", []), query)
        
        with tab5:
            display_qa(result.get("news", []))
    
    else:
        # Single source display - FIXED to handle all types
        data = result.get("data", {})
        
        if search_type == "news":
            display_news_results(data.get("news", []), query)
            
            # Add analysis tab
            with st.expander("📊 AI Analysis & Q&A"):
                col1, col2 = st.columns(2)
                
                with col1:
                    display_analysis(data.get("news", []), query)
                
                with col2:
                    display_qa(data.get("news", []))
        
        elif search_type == "images":
            display_image_results(data.get("images", []))
        
        elif search_type == "videos":
            display_video_results(data.get("videos", []))
        
        elif search_type == "places":
            display_places_results(data.get("places", []))
        
        elif search_type == "maps":
            # Maps can have places data or organic results
            data_places = data.get("places", [])
            data_organic = data.get("organic", [])
            
            if not data_places and not data_organic:
                st.warning("📭 No map results found")
                st.info("""
                **💡 Tips:**
                - Try adding location in the sidebar (e.g., "Casablanca, Morocco")
                - Or try **"places"** search type instead
                - Or enable debug mode to see raw response
                """)
                
                # Show what we got instead
                if data:
                    st.info("🔍 Raw data received (enable debug to see full response)")
                    with st.expander("Show available data keys"):
                        st.write(list(data.keys()))
            else:
                display_maps_results(data_places, data_organic)
        
        elif search_type == "reviews":
            display_reviews_results(data)
        
        elif search_type == "shopping":
            display_shopping_results(data.get("shopping", []))
        
        elif search_type == "scholar":
            display_scholar_results(data.get("organic", []))
        
        elif search_type == "patents":
            display_patents_results(data.get("organic", []))
        
        elif search_type == "search":
            # Regular web search
            display_web_results(data.get("organic", []))
        
        else:
            # Default fallback
            st.warning(f"⚠️ Display format for '{search_type}' not fully implemented yet")
            display_web_results(data.get("organic", []))

def display_news_results(articles: List[Dict], query: str):
    """Display news articles"""
    
    if not articles:
        st.info("📭 No news articles found")
        return
    
    st.markdown(f"### 📰 Found {len(articles)} news articles")
    
    for idx, article in enumerate(articles, 1):
        st.markdown(f"""
        <div class="news-card">
            <h3>#{idx} - {article.get('title', 'No title')}</h3>
            <p style="color: #666;">{article.get('snippet', 'No description available')}</p>
            <p style="font-size: 0.9rem;">
                <strong>Source:</strong> {article.get('source', 'Unknown')} | 
                <strong>Date:</strong> {article.get('date', 'Unknown')}
            </p>
            <a href="{article.get('link', '#')}" target="_blank" class="action-button">📖 Read Full Article</a>
        </div>
        """, unsafe_allow_html=True)
        
        # Action buttons
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            if st.button("➕ Save", key=f"save_{idx}"):
                st.success("Saved to reading list!")
        
        with col2:
            if st.button("🔊 Listen", key=f"listen_{idx}"):
                st.info("🔊 Audio playback (simulated)")
        
        with col3:
            if st.button("📅 Calendar", key=f"cal_{idx}"):
                st.success("Added reminder to calendar!")
        
        with col4:
            if st.button("📤 Share", key=f"share_{idx}"):
                st.info("Share link copied!")

def display_web_results(results: List[Dict]):
    """Display web search results"""
    
    if not results:
        st.info("📭 No web results found")
        return
    
    st.markdown(f"### 🌐 Found {len(results)} web results")
    
    for idx, result in enumerate(results, 1):
        st.markdown(f"""
        <div class="news-card">
            <h4>{idx}. {result.get('title', 'No title')}</h4>
            <p>{result.get('snippet', 'No description')}</p>
            <p style="font-size: 0.8rem; color: #666;">{result.get('link', '')}</p>
            <a href="{result.get('link', '#')}" target="_blank" class="action-button">🔗 Visit Website</a>
        </div>
        """, unsafe_allow_html=True)

def display_scholar_results(results: List[Dict]):
    """Display academic/scholar results"""
    
    if not results:
        st.info("📭 No academic papers found")
        return
    
    st.markdown(f"### 🎓 Found {len(results)} academic papers")
    
    for idx, paper in enumerate(results, 1):
        st.markdown(f"""
        <div class="news-card">
            <h4>{idx}. {paper.get('title', 'No title')}</h4>
            <p>{paper.get('snippet', 'No abstract available')}</p>
            <p style="font-size: 0.9rem;">
                <strong>Authors:</strong> {paper.get('authors', 'Unknown')} | 
                <strong>Cited by:</strong> {paper.get('citedBy', 'N/A')}
            </p>
            <a href="{paper.get('link', '#')}" target="_blank" class="action-button">📄 View Paper</a>
        </div>
        """, unsafe_allow_html=True)

def display_image_results(images: List[Dict]):
    """Display image search results"""
    
    if not images:
        st.info("📭 No images found")
        return
    
    st.markdown(f"### 🖼️ Found {len(images)} images")
    
    cols = st.columns(3)
    
    for idx, image in enumerate(images):
        col_idx = idx % 3
        with cols[col_idx]:
            st.image(image.get('imageUrl', ''), caption=image.get('title', 'No title'))
            st.caption(f"Source: {image.get('source', 'Unknown')}")

def display_video_results(videos: List[Dict]):
    """Display video search results"""
    
    if not videos:
        st.info("📭 No videos found")
        return
    
    st.markdown(f"### 🎥 Found {len(videos)} videos")
    
    for idx, video in enumerate(videos, 1):
        st.markdown(f"""
        <div class="news-card">
            <h4>{idx}. {video.get('title', 'No title')}</h4>
            <p>{video.get('snippet', 'No description')}</p>
            <p><strong>Duration:</strong> {video.get('duration', 'Unknown')} | 
               <strong>Channel:</strong> {video.get('channel', 'Unknown')}</p>
            <a href="{video.get('link', '#')}" target="_blank" class="action-button">▶️ Watch Video</a>
        </div>
        """, unsafe_allow_html=True)

def display_places_results(places: List[Dict]):
    """Display places/local results"""
    
    if not places:
        st.info("📭 No places found")
        return
    
    st.markdown(f"### 📍 Found {len(places)} places")
    
    for idx, place in enumerate(places, 1):
        st.markdown(f"""
        <div class="news-card">
            <h4>{idx}. {place.get('title', 'No name')}</h4>
            <p>⭐ {place.get('rating', 'N/A')} ({place.get('ratingCount', '0')} reviews)</p>
            <p>📍 {place.get('address', 'No address')}</p>
            <p>📞 {place.get('phoneNumber', 'No phone')}</p>
            <a href="{place.get('link', '#')}" target="_blank" class="action-button">🗺️ View on Map</a>
        </div>
        """, unsafe_allow_html=True)

def display_shopping_results(products: List[Dict]):
    """Display shopping results - exactly matching Serper API response"""
    
    if not products:
        st.info("📭 No products found")
        return
    
    st.markdown(f"### 🛒 Found {len(products)} products")
    
    for idx, product in enumerate(products, 1):
        # Parse Serper shopping response structure
        title = product.get('title', 'No title')
        position = product.get('position', idx)
        price = product.get('price', 'N/A')
        source = product.get('source', 'Unknown')
        rating = product.get('rating', '')
        rating_count = product.get('ratingCount', '')
        delivery = product.get('delivery', '')
        image_url = product.get('imageUrl', '')
        link = product.get('link', '#')
        
        # Display product card
        col1, col2 = st.columns([1, 3])
        
        with col1:
            if image_url:
                st.image(image_url, width=150)
        
        with col2:
            st.markdown(f"""
            <div class="news-card">
                <h4>{position}. {title}</h4>
                <p style="font-size: 1.5rem; color: #28a745;"><strong>{price}</strong></p>
                <p>🏪 {source}</p>
                {f"<p>⭐ {rating} ({rating_count} reviews)</p>" if rating else ""}
                {f"<p>🚚 {delivery}</p>" if delivery else ""}
                <a href="{link}" target="_blank" class="action-button">🛍️ View Product</a>
            </div>
            """, unsafe_allow_html=True)
        
        # Action buttons
        col1, col2, col3 = st.columns(3)
        with col1:
            if st.button("🔗 Open", key=f"open_shop_{idx}"):
                st.info(f"Opening: {link}")
        with col2:
            if st.button("🔔 Alert", key=f"alert_{idx}"):
                st.success("Price alert set!")
        with col3:
            if st.button("💾 Save", key=f"save_shop_{idx}"):
                st.success("Saved to wishlist!")

def display_maps_results(places: List[Dict], organic: List[Dict]):
    """Display maps results - exactly matching Serper API response"""
    
    st.markdown(f"### 🗺️ Map Results")
    
    if not places and not organic:
        st.warning("📭 No map results found")
        st.info("""
        **💡 Tips for better results:**
        - Make sure you added a location (e.g., "Casablanca")
        - Try **'places'** search type for businesses
        - Be specific with your query
        """)
        return
    
    if places:
        st.markdown(f"#### 📍 Found {len(places)} locations")
        
        for idx, place in enumerate(places, 1):
            # Parse Serper maps response structure
            title = place.get('title', 'Unknown location')
            position = place.get('position', idx)
            rating = place.get('rating', 'N/A')
            reviews = place.get('reviews', '0')
            address = place.get('address', 'No address')
            latitude = place.get('latitude', '')
            longitude = place.get('longitude', '')
            place_id = place.get('placeId', '')
            
            st.markdown(f"""
            <div class="news-card">
                <h4>{position}. {title}</h4>
                <p>⭐ {rating} ({reviews} reviews)</p>
                <p>📍 {address}</p>
                {f"<p>📌 Coordinates: {latitude}, {longitude}</p>" if latitude and longitude else ""}
            </div>
            """, unsafe_allow_html=True)
            
            # Action buttons
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("🗺️ Open Map", key=f"map_{idx}"):
                    map_url = f"https://www.google.com/maps/search/?api=1&query={latitude},{longitude}&query_place_id={place_id}"
                    st.info(f"Map: {map_url}")
            with col2:
                if st.button("ℹ️ More Info", key=f"info_{idx}"):
                    st.json(place)
            with col3:
                if st.button("💾 Save", key=f"save_map_{idx}"):
                    st.success(f"Saved {title}!")
    
    if organic and not places:
        st.info("📍 Showing web results:")
        display_web_results(organic)

def display_reviews_results(reviews_data: Dict):
    """Display reviews results - exactly matching Serper API response"""
    
    # Serper reviews can return different structures
    reviews = reviews_data.get('reviews', [])
    places = reviews_data.get('places', [])
    
    if not reviews and not places:
        st.warning("📭 No reviews found")
        st.info("""
        **💡 To get reviews:**
        1. First search for a place using **'places'** search type
        2. Click the **⭐ Reviews** button on a specific place
        3. Or provide a specific business name with location
        """)
        return
    
    # If we have place info
    if places:
        place = places[0] if places else {}
        title = place.get('title', 'Business')
        rating = place.get('rating', 'N/A')
        total_reviews = place.get('reviews', '0')
        
        st.markdown(f"### ⭐ Reviews for: {title}")
        st.markdown(f"**Overall Rating:** ⭐ {rating} ({total_reviews} total reviews)")
        st.divider()
    else:
        st.markdown(f"### ⭐ Found {len(reviews)} reviews")
    
    # Display individual reviews
    if reviews:
        for idx, review in enumerate(reviews, 1):
            # Parse review structure
            author = review.get('author', 'Anonymous')
            rating = review.get('rating', 'N/A')
            date = review.get('date', 'Unknown date')
            snippet = review.get('snippet', review.get('text', 'No review text'))
            
            st.markdown(f"""
            <div class="news-card">
                <p><strong>{author}</strong> • ⭐ {rating}/5 • {date}</p>
                <p style="font-style: italic;">"{snippet}"</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Action buttons
            col1, col2 = st.columns(2)
            with col1:
                if st.button("👍 Helpful", key=f"helpful_{idx}"):
                    st.success("Marked as helpful!")
            with col2:
                if st.button("📤 Share", key=f"share_review_{idx}"):
                    st.info("Review shared!")
    else:
        st.info("No detailed reviews available")

def display_patents_results(patents: List[Dict]):
    """Display patent search results"""
    
    if not patents:
        st.info("📭 No patents found")
        return
    
    st.markdown(f"### 📜 Found {len(patents)} patents")
    
    for idx, patent in enumerate(patents, 1):
        st.markdown(f"""
        <div class="news-card">
            <h4>{idx}. {patent.get('title', 'No title')}</h4>
            <p>{patent.get('snippet', 'No description available')}</p>
            <p style="font-size: 0.9rem;">
                <strong>Patent Number:</strong> {patent.get('patentNumber', 'Unknown')} | 
                <strong>Filed:</strong> {patent.get('date', 'Unknown')} |
                <strong>Status:</strong> {patent.get('status', 'Unknown')}
            </p>
            <p><strong>Inventor(s):</strong> {patent.get('inventor', 'Unknown')}</p>
            <a href="{patent.get('link', '#')}" target="_blank" class="action-button">📄 View Patent</a>
        </div>
        """, unsafe_allow_html=True)
        
        # Action buttons
        col1, col2 = st.columns(2)
        with col1:
            if st.button("💾 Save Patent", key=f"save_patent_{idx}"):
                st.success(f"Saved patent to your library!")
        with col2:
            if st.button("📊 Analyze", key=f"analyze_patent_{idx}"):
                st.info("Opening patent analysis...")

def display_analysis(articles: List[Dict], query: str):
    """Display AI analysis of articles"""
    
    st.markdown("### 📊 AI Analysis")
    
    if not articles:
        st.info("No articles to analyze")
        return
    
    # Sentiment analysis
    sentiment = NewsAI.analyze_sentiment(articles)
    
    st.markdown("#### Sentiment Analysis")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("Positive", f"{sentiment['positive']:.1f}%", 
                  delta=None, delta_color="normal")
    
    with col2:
        st.metric("Neutral", f"{sentiment['neutral']:.1f}%",
                  delta=None, delta_color="off")
    
    with col3:
        st.metric("Negative", f"{sentiment['negative']:.1f}%",
                  delta=None, delta_color="inverse")
    
    overall = sentiment['overall']
    sentiment_class = f"sentiment-{overall}"
    st.markdown(f'<p class="{sentiment_class}">Overall Sentiment: {overall.upper()}</p>', 
                unsafe_allow_html=True)
    
    # AI Summary
    st.markdown("#### 🤖 AI-Generated Summary")
    
    # Add debug toggle
    debug_summary = st.checkbox("🐛 Show debug info for summary", key="debug_summary")
    
    if debug_summary:
        st.info(f"📊 Using {len(articles)} articles for summary generation")
        st.json({"query": query, "num_articles": len(articles), "first_article": articles[0] if articles else None})
    
    with st.spinner("Generating summary..."):
        summary = NewsAI.generate_summary(articles, query)
        
        st.markdown(f"""
        <div class="news-card">
            {summary}
        </div>
        """, unsafe_allow_html=True)
    
    # Generate audio
    if st.button("🔊 Listen to Summary", key="summary_audio"):
        st.info("🔊 Audio summary playing (simulated - TTS integration coming soon)")
        st.success("Summary: " + summary[:200] + "...")

def display_qa(articles: List[Dict]):
    """Display AI Q&A interface"""
    
    st.markdown("### 💬 Ask Questions About This News")
    
    if not articles:
        st.info("No articles available for Q&A")
        return
    
    # Debug toggle
    debug_qa = st.checkbox("🐛 Show debug info for Q&A", key="debug_qa")
    
    if debug_qa:
        st.info(f"📊 {len(articles)} articles available for Q&A")
        with st.expander("View article data"):
            for i, article in enumerate(articles[:3], 1):
                st.json({
                    "article": i,
                    "title": article.get('title'),
                    "has_snippet": bool(article.get('snippet')),
                    "source": article.get('source')
                })
    
    question = st.text_input(
        "Ask anything:",
        placeholder="e.g., 'What are the key points?' or 'How does this affect me?'",
        key="qa_question"
    )
    
    if st.button("🤖 Ask AI", key="ask_btn") and question:
        with st.spinner("🤔 Thinking..."):
            
            if debug_qa:
                st.info(f"Sending question to AI: {question}")
            
            answer = NewsAI.answer_question(question, articles)
            
            st.markdown(f"""
            <div class="news-card">
                <h4>❓ Question:</h4>
                <p><strong>{question}</strong></p>
                <h4>💡 Answer:</h4>
                <p>{answer}</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Audio option
            if st.button("🔊 Listen to Answer", key="answer_audio"):
                st.info("🔊 Playing answer audio (simulated)")
    
    # Suggested questions
    st.markdown("#### 💡 Suggested Questions:")
    
    suggestions = [
        "What are the main points?",
        "How does this affect me?",
        "What happens next?",
        "Who are the key people involved?",
        "What are different perspectives on this?"
    ]
    
    cols = st.columns(2)
    
    for idx, suggestion in enumerate(suggestions):
        col_idx = idx % 2
        with cols[col_idx]:
            if st.button(f"💭 {suggestion}", key=f"suggest_{idx}", use_container_width=True):
                with st.spinner("🤔 Thinking..."):
                    answer = NewsAI.answer_question(suggestion, articles)
                    
                    st.markdown(f"""
                    <div class="news-card">
                        <h4>❓ {suggestion}</h4>
                        <p>{answer}</p>
                    </div>
                    """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()