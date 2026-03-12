"""
AI Tutor - Your Local Study Buddy
A simple, privacy-focused AI tutoring app that runs entirely on your machine.
"""

import streamlit as st
import ollama
import json
import os
from datetime import datetime
from pathlib import Path
import plotly.graph_objects as go
import pandas as pd
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ============================================================================
# CONFIGURATION
# ============================================================================

# Page config
st.set_page_config(
    page_title="AI Tutor",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []
if "models" not in st.session_state:
    st.session_state.models = []
if "progress" not in st.session_state:
    st.session_state.progress = {
        "questions_asked": 0,
        "subjects": {},
        "sessions": [],
        "streak": 0,
        "last_active": None
    }

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def get_available_models():
    """Get list of installed Ollama models"""
    try:
        response = ollama.list()
        models = []
        
        if hasattr(response, 'models'):
            for model in response.models:
                name = getattr(model, 'model', str(model))
                models.append(name)
        
        # Prioritize models
        priority = ['gemma3', 'deepseek-coder', 'llama3', 'mistral']
        models.sort(key=lambda x: next((i for i, p in enumerate(priority) if p in x), len(priority)))
        
        return models
    except Exception as e:
        st.error(f"⚠️ Cannot connect to Ollama. Make sure it's running: `ollama serve`")
        return []

def load_progress():
    """Load user progress from file"""
    progress_file = Path("data/progress.json")
    if progress_file.exists():
        try:
            with open(progress_file, 'r') as f:
                st.session_state.progress = json.load(f)
        except:
            pass

def save_progress():
    """Save user progress to file"""
    Path("data").mkdir(exist_ok=True)
    with open("data/progress.json", 'w') as f:
        json.dump(st.session_state.progress, f, indent=2)

def update_progress(subject):
    """Update learning progress"""
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Update questions count
    st.session_state.progress["questions_asked"] += 1
    
    # Update subject count
    if subject in st.session_state.progress["subjects"]:
        st.session_state.progress["subjects"][subject] += 1
    else:
        st.session_state.progress["subjects"][subject] = 1
    
    # Update streak
    if st.session_state.progress["last_active"] != today:
        if st.session_state.progress["last_active"]:
            last = datetime.strptime(st.session_state.progress["last_active"], "%Y-%m-%d")
            today_date = datetime.now()
            if (today_date - last).days == 1:
                st.session_state.progress["streak"] += 1
            else:
                st.session_state.progress["streak"] = 1
        else:
            st.session_state.progress["streak"] = 1
    
    st.session_state.progress["last_active"] = today
    save_progress()

def create_prompt(mode, level, subject, question):
    """Create prompt based on mode"""
    
    prompts = {
        "Explain": f"""You are a {level} {subject} tutor. 
Explain this topic in a simple, clear way: {question}

Make it:
- Easy to understand
- Include examples
- Break down complex ideas""",

        "Quiz": f"""Create a {level} level {subject} quiz about: {question}

Format:
Question: [question]
A) [option]
B) [option] 
C) [option]
D) [option]
Correct: [letter]
Explanation: [why it's correct]""",

        "Practice": f"""Give me some {level} level {subject} practice problems about: {question}

Include:
- 3 problems of increasing difficulty
- Step-by-step solutions
- Tips for solving""",

        "Summarize": f"""Summarize this {subject} topic for a {level} student: {question}

Keep it:
- Brief (5-7 key points)
- Well-structured
- Easy to remember"""
    }
    
    return prompts.get(mode, prompts["Explain"])

def generate_response(prompt, model, temperature=0.7):
    """Generate response from Ollama"""
    try:
        response = ollama.generate(
            model=model,
            prompt=prompt,
            options={
                "temperature": temperature,
                "num_predict": 1000
            }
        )
        return response['response']
    except Exception as e:
        return f"❌ Error: {str(e)}"

def display_progress_chart():
    """Display learning progress chart"""
    if st.session_state.progress["subjects"]:
        df = pd.DataFrame(
            list(st.session_state.progress["subjects"].items()),
            columns=['Subject', 'Questions']
        )
        
        fig = go.Figure(data=[
            go.Bar(x=df['Subject'], y=df['Questions'], marker_color='#6366f1')
        ])
        
        fig.update_layout(
            title="Learning Progress by Subject",
            xaxis_title="Subject",
            yaxis_title="Questions Asked",
            height=300,
            margin=dict(l=20, r=20, t=40, b=20)
        )
        
        st.plotly_chart(fig, use_container_width=True)

# ============================================================================
# MAIN UI
# ============================================================================

def main():
    """Main application"""
    
    # Load progress
    load_progress()
    
    # Sidebar
    with st.sidebar:
        st.title("🎓 AI Tutor")
        st.caption("Your private learning assistant")
        
        st.divider()
        
        # Learning preferences
        st.subheader("📚 Learning Settings")
        
        level = st.selectbox(
            "Education Level",
            ["School", "High School", "Graduate", "PG/PhD"],
            index=1
        )
        
        subject = st.selectbox(
            "Subject",
            ["Math", "History", "Computer Science", "Physics", "Biology", "Chemistry"],
            index=0
        )
        
        mode = st.selectbox(
            "Mode",
            ["Explain", "Quiz", "Practice", "Summarize"],
            index=0
        )
        
        # Model selection
        st.divider()
        st.subheader("🤖 AI Model")
        
        models = get_available_models()
        if models:
            model = st.selectbox(
                "Select Model",
                models,
                index=0,
                help="Choose which AI model to use"
            )
        else:
            st.error("No models found. Install one:")
            st.code("ollama pull gemma3")
            model = None
        
        # Progress stats
        st.divider()
        st.subheader("📊 Your Progress")
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Questions", st.session_state.progress["questions_asked"])
        with col2:
            st.metric("Streak", f"{st.session_state.progress['streak']} days")
        
        # Temperature slider
        temperature = st.slider(
            "Creativity",
            min_value=0.0,
            max_value=1.0,
            value=0.7,
            step=0.1,
            help="Higher = more creative, Lower = more focused"
        )
        
        # Clear chat button
        if st.button("🗑️ Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()
    
    # Main content area
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.title(f"📖 {mode} Mode")
        
        # Chat messages
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        
        # Chat input
        if prompt := st.chat_input(f"Ask me about {subject}..."):
            if not model:
                st.error("Please install an AI model first!")
                st.stop()
            
            # Add user message
            st.session_state.messages.append({"role": "user", "content": prompt})
            
            with st.chat_message("user"):
                st.markdown(prompt)
            
            # Generate response
            with st.chat_message("assistant"):
                with st.spinner("🤔 Thinking..."):
                    # Create prompt
                    full_prompt = create_prompt(mode, level, subject, prompt)
                    
                    # Get response
                    response = generate_response(full_prompt, model, temperature)
                    
                    # Display response
                    st.markdown(response)
                    
                    # Add to messages
                    st.session_state.messages.append({
                        "role": "assistant", 
                        "content": response,
                        "metadata": {
                            "model": model,
                            "mode": mode,
                            "subject": subject
                        }
                    })
                    
                    # Update progress
                    update_progress(subject)
    
    with col2:
        # Quick actions
        st.subheader("⚡ Quick Actions")
        
        quick_topics = {
            "Math": ["Algebra", "Calculus", "Geometry"],
            "Computer Science": ["Python", "Algorithms", "Data Structures"],
            "Physics": ["Newton's Laws", "Quantum Mechanics", "Thermodynamics"]
        }
        
        for topic in quick_topics.get(subject, ["Basic Concepts", "Examples", "Practice"]):
            if st.button(f"📌 {topic}", use_container_width=True):
                # This would auto-fill the prompt
                st.session_state[f"quick_topic_{topic}"] = True
        
        st.divider()
        
        # Progress chart
        if st.session_state.progress["questions_asked"] > 0:
            display_progress_chart()
        
        # Tips
        st.divider()
        with st.expander("💡 Tips"):
            st.markdown("""
            - **Explain**: Get detailed explanations
            - **Quiz**: Test your knowledge
            - **Practice**: Solve problems
            - **Summarize**: Quick overviews
            """)

# ============================================================================
# WELCOME SCREEN
# ============================================================================

def welcome_screen():
    """Show welcome screen for new users"""
    st.title("🎓 Welcome to AI Tutor!")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("""
        ### 🎯 Personalized
        Get explanations tailored to your level
        """)
    
    with col2:
        st.markdown("""
        ### 🔒 Private
        100% local - your data stays with you
        """)
    
    with col3:
        st.markdown("""
        ### 🚀 Powerful
        Multiple AI models for different subjects
        """)
    
    st.divider()
    
    # Setup guide
    st.subheader("🚀 Get Started")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        **1. Install Ollama**
        ```bash
        # Visit ollama.ai to download
        ollama pull gemma3
        2. Pull a model
bash

ollama pull gemma3

""")

with col2:
st.markdown("""
3. Start the app
bash

streamlit run app.py

4. Start learning!
Choose a subject and ask questions
""")
Check button

if st.button("✅ I'm ready to start!", type="primary", use_container_width=True):
st.session_state.welcome_shown = True
st.rerun()
============================================================================
RUN APP
============================================================================

if name == "main":
Check if we should show welcome screen

if "welcome_shown" not in st.session_state:
welcome_screen()
else:
main()