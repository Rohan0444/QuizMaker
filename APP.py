import streamlit as st
import tempfile
import os
import json
import asyncio
from backend.quiz_llm import QuizCrafter
import time

# --- Page Configuration ---
st.set_page_config(
    page_title="QuizCraft AI 🧠",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Custom CSS for Enhanced Styling ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
    
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        text-align: center;
        color: white;
        margin-bottom: 2rem;
        box-shadow: 0 10px 30px rgba(102, 126, 234, 0.3);
    }
    
    .main-header h1 {
        font-family: 'Inter', sans-serif;
        font-weight: 700;
        font-size: 3rem;
        margin-bottom: 0.5rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .main-header p {
        font-size: 1.2rem;
        opacity: 0.9;
        font-weight: 300;
    }
    
    .quiz-card {
        background: linear-gradient(145deg, #ffffff, #f8fafc);
        border-radius: 20px;
        padding: 2rem;
        box-shadow: 0 8px 32px rgba(0,0,0,0.1);
        border: 1px solid rgba(255,255,255,0.2);
        margin-bottom: 1.5rem;
        transition: all 0.3s ease;
    }
    
    .quiz-card:hover {
        transform: translateY(-5px);
        box-shadow: 0 15px 40px rgba(0,0,0,0.15);
    }
    
    .question-header {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 15px;
        margin-bottom: 1.5rem;
        text-align: center;
        font-weight: 600;
        font-size: 1.3rem;
        box-shadow: 0 5px 20px rgba(79, 172, 254, 0.3);
    }
    
    .option-card {
        background: white;
        border: 2px solid #e2e8f0;
        border-radius: 12px;
        padding: 1rem;
        margin: 0.5rem 0;
        cursor: pointer;
        transition: all 0.3s ease;
        font-weight: 500;
    }
    
    .option-card:hover {
        border-color: #667eea;
        background: #f8faff;
        transform: translateX(5px);
    }
    
    .correct-answer {
        background: linear-gradient(135deg, #48bb78, #38a169) !important;
        color: white !important;
        border-color: #38a169 !important;
    }
    
    .incorrect-answer {
        background: linear-gradient(135deg, #f56565, #e53e3e) !important;
        color: white !important;
        border-color: #e53e3e !important;
    }
    
    .score-card {
        background: linear-gradient(135deg, #ff6b6b, #feca57);
        color: white;
        padding: 2rem;
        border-radius: 20px;
        text-align: center;
        margin: 2rem 0;
        box-shadow: 0 10px 30px rgba(255, 107, 107, 0.3);
    }
    
    .score-number {
        font-size: 4rem;
        font-weight: 700;
        margin: 1rem 0;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
    }
    
    .explanation-card {
        background: linear-gradient(145deg, #f7fafc, #edf2f7);
        border-left: 5px solid #4299e1;
        border-radius: 10px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 3px 10px rgba(0,0,0,0.1);
    }
    
    .explanation-title {
        color: #2d3748;
        font-weight: 600;
        font-size: 1.1rem;
        margin-bottom: 0.5rem;
        display: flex;
        align-items: center;
    }
    
    .badge {
        display: inline-block;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-weight: 600;
        margin: 0.2rem;
        font-size: 0.9rem;
    }
    
    .badge-excellent {
        background: linear-gradient(135deg, #48bb78, #38a169);
        color: white;
    }
    
    .badge-good {
        background: linear-gradient(135deg, #4299e1, #3182ce);
        color: white;
    }
    
    .badge-needs-improvement {
        background: linear-gradient(135deg, #ed8936, #dd6b20);
        color: white;
    }
    
    .loading-animation {
        text-align: center;
        padding: 2rem;
    }
    
    .config-card {
        background: white;
        border-radius: 15px;
        padding: 1.5rem;
        box-shadow: 0 5px 20px rgba(0,0,0,0.1);
        border: 1px solid #e2e8f0;
    }
    
    .feature-highlight {
        background: linear-gradient(135deg, #667eea, #764ba2);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
        text-align: center;
        font-weight: 500;
    }
    
    /* Streamlit specific overrides */
    .stButton > button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 10px 25px rgba(102, 126, 234, 0.4);
    }
    
    .stProgress .st-bo {
        background: linear-gradient(135deg, #667eea, #764ba2);
    }
    
    .stRadio > label {
        font-weight: 500;
        color: #2d3748;
    }
    
    .explanation-card {
    background: linear-gradient(145deg, #f7fafc, #edf2f7);
    border-left: 5px solid #4299e1;
    border-radius: 10px;
    padding: 1.5rem;
    margin: 1rem 0;
    box-shadow: 0 3px 10px rgba(0,0,0,0.1);
    color: #2d3748;                /* ensure dark text for readability */
}

    .explanation-card p {
        color: #2d3748;                /* explicit text color */
        font-size: 1rem;
        line-height: 1.5;
        margin: 0;
        white-space: pre-wrap;         /* preserve newlines from LLM */
        opacity: 1;                    /* ensure full contrast */
    }

</style>
""", unsafe_allow_html=True)

# --- Session State Initialization ---
if 'quiz_data' not in st.session_state:
    st.session_state.quiz_data = None
if 'quiz_submitted' not in st.session_state:
    st.session_state.quiz_submitted = False
if 'user_answers' not in st.session_state:
    st.session_state.user_answers = {}
if 'explanations' not in st.session_state:
    st.session_state.explanations = {}

# --- Helper Functions ---
def format_quiz_for_display(quiz_json):
    """Enhanced formatting with explanations support"""
    formatted_questions = []
    try:
        if isinstance(quiz_json, str):
            raw_questions = json.loads(quiz_json)
        else:
            raw_questions = quiz_json

        for q in raw_questions:
            options_text = [opt.split(')', 1)[-1].strip() for opt in q["options"]]
            
            correct_option_letter = q["correct_answer"].strip()
            correct_answer_text = ""
            for opt in q["options"]:
                if opt.strip().startswith(correct_option_letter):
                    correct_answer_text = opt.split(')', 1)[-1].strip()
                    break

            # Extract explanation if available
            explanation = q.get("explanation", "")
            
            formatted_questions.append({
                "question": q["question"],
                "options": options_text,
                "correct_answer": correct_answer_text,
                "explanation": explanation
            })
        return formatted_questions
    except (json.JSONDecodeError, TypeError, KeyError) as e:
        st.error(f"❌ Error parsing quiz data: {e}")
        return None

def get_performance_badge(score, total):
    """Generate performance badges based on score"""
    percentage = (score / total) * 100
    if percentage >= 80:
        return "badge-excellent", "🏆 Excellent!"
    elif percentage >= 60:
        return "badge-good", "👏 Good Job!"
    else:
        return "badge-needs-improvement", "📚 Keep Learning!"

def generate_explanation(question, correct_answer, user_answer, is_correct):
    """Generate explanations for quiz questions"""
    if is_correct:
        return f"✅ **Correct!** You selected '{user_answer}' which is the right answer. Great job understanding this concept!"
    else:
        return f"❌ **Incorrect.** You selected '{user_answer}', but the correct answer is '{correct_answer}'. This is an important concept to review."

# --- Main UI Header ---
st.markdown("""
<div class="main-header">
    <h1>🧠 QuizCraft AI</h1>
    <p>Transform your PDFs into engaging, interactive quizzes with AI-powered insights</p>
</div>
""", unsafe_allow_html=True)

# --- Main Layout ---
col1, col2 = st.columns([1, 2])

# --- Sidebar Configuration ---
with col1:
    st.markdown("""
    <div class="config-card">
        <h3 style="color: #2d3748; margin-bottom: 1rem;">⚙️ Quiz Configuration</h3>
    """, unsafe_allow_html=True)
    
    uploaded_file = st.file_uploader(
        "📄 Upload your PDF", 
        type="pdf",
        help="Upload the document you want to create a quiz from."
    )
    
    topic = st.text_input(
        "🎯 Quiz Topic", 
        placeholder="e.g., Machine Learning Basics",
        help="Specify the topic to focus your quiz on."
    )
    
    difficulty = st.selectbox(
        "🎚️ Difficulty Level",
        ["Easy", "Medium", "Hard"],
        index=1,
        help="Choose the difficulty level for your quiz."
    )
    
    num_questions = st.slider(
        "📊 Number of Questions",
        min_value=3,
        max_value=20,
        value=5,
        help="Select how many questions you want in your quiz."
    )
    
    st.markdown("</div>", unsafe_allow_html=True)
    
    # Generate Quiz Button
    if st.button("🚀 Generate Quiz", use_container_width=True, type="primary"):
        if not uploaded_file:
            st.error("📄 Please upload a PDF file first.")
        elif not topic:
            st.error("🎯 Please enter a topic for the quiz.")
        else:
            # Reset state
            st.session_state.quiz_data = None
            st.session_state.quiz_submitted = False
            st.session_state.user_answers = {}
            st.session_state.explanations = {}

            with st.spinner("🤖 AI is crafting your personalized quiz..."):
                try:
                    # Event loop handling
                    try:
                        loop = asyncio.get_running_loop()
                    except RuntimeError:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                    
                    quiz_crafter = QuizCrafter()
                    
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
                        tmp_file.write(uploaded_file.getvalue())
                        tmp_file_path = tmp_file.name
                    
                    quiz_crafter.load_docs(tmp_file_path)
                    raw_quiz_data = quiz_crafter.get_questions(topic, num_questions=num_questions)

                    
                    os.remove(tmp_file_path)
                    
                    st.session_state.quiz_data = format_quiz_for_display(raw_quiz_data)
                    
                    if st.session_state.quiz_data:
                        st.success("✅ Quiz generated successfully!")
                        time.sleep(0.5)
                        st.rerun()
                        
                except Exception as e:
                    st.error(f"❌ Error generating quiz: {e}")
    
    # Feature highlights
    st.markdown("""
    <div class="feature-highlight">
        🌟 AI-Powered Questions<br>
        📈 Instant Feedback<br>
        💡 Detailed Explanations<br>
        📊 Performance Analytics
    </div>
    """, unsafe_allow_html=True)

# --- Main Content Area ---
with col2:
    if st.session_state.quiz_data and not st.session_state.quiz_submitted:
        st.markdown("""
        <div class="quiz-card">
            <h2 style="color: #2d3748; text-align: center; margin-bottom: 1.5rem;">
                📝 Your Personalized Quiz
            </h2>
        </div>
        """, unsafe_allow_html=True)

        with st.form("quiz_form"):
            user_answers = {}
            
            for i, q in enumerate(st.session_state.quiz_data):
                st.markdown(f"""
                <div class="question-header">
                    Question {i+1} of {len(st.session_state.quiz_data)}
                </div>
                """, unsafe_allow_html=True)
                
                st.markdown(f"**{q['question']}**", unsafe_allow_html=True)
                
                user_answers[i] = st.radio(
                    "Select your answer:", 
                    q['options'], 
                    key=f"q_{i}",
                    label_visibility="collapsed"
                )
                
                st.markdown("---")
            
            submitted = st.form_submit_button("🎯 Submit Quiz", use_container_width=True)

        if submitted:
            st.session_state.user_answers = user_answers
            st.session_state.quiz_submitted = True
            
            # Generate explanations
            for i, q in enumerate(st.session_state.quiz_data):
                user_ans = user_answers[i]
                correct_ans = q['correct_answer']
                is_correct = user_ans == correct_ans
                
                if q.get('explanation'):
                    explanation = q['explanation']
                else:
                    explanation = generate_explanation(q['question'], correct_ans, user_ans, is_correct)
                
                st.session_state.explanations[i] = explanation
            
            st.rerun()

    elif st.session_state.quiz_submitted and st.session_state.quiz_data:
        # Results Display
        quiz_data = st.session_state.quiz_data
        user_answers = st.session_state.user_answers
        explanations = st.session_state.explanations
        
        score = sum(1 for i, q in enumerate(quiz_data) if user_answers[i] == q['correct_answer'])
        total = len(quiz_data)
        percentage = (score / total) * 100
        
        badge_class, badge_text = get_performance_badge(score, total)
        
        # Score Card
        st.markdown(f"""
        <div class="score-card">
            <h2>🎉 Quiz Complete!</h2>
            <div class="score-number">{score}/{total}</div>
            <div class="badge {badge_class}">{badge_text}</div>
            <p style="font-size: 1.2rem; margin-top: 1rem;">
                You scored {percentage:.1f}% on this quiz!
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        # Progress visualization
        st.progress(score / total, text=f"Overall Performance: {percentage:.1f}%")
        
        # Detailed Review with Explanations
        st.markdown("## 📚 Detailed Review & Explanations")
        
        for i, q in enumerate(quiz_data):
            user_ans = user_answers[i]
            correct_ans = q['correct_answer']
            is_correct = user_ans == correct_ans
            
            # Question container
            with st.expander(f"Question {i+1}: {q['question']}", expanded=False):
                col_a, col_b = st.columns([2, 1])
                
                with col_a:
                    st.markdown("**Your Answer:**")
                    if is_correct:
                        st.success(f"✅ {user_ans}")
                    else:
                        st.error(f"❌ {user_ans}")
                        st.info(f"✅ Correct: {correct_ans}")
                
                with col_b:
                    if is_correct:
                        st.markdown("🎯 **Status:** Correct")
                    else:
                        st.markdown("📝 **Status:** Incorrect")
                
                # Explanation section
                st.markdown(f"""
                <div class="explanation-card">
                    <div class="explanation-title">
                        💡 Explanation
                    </div>
                    <div style="color: #2d3748; white-space: pre-wrap; font-size: 1rem; line-height:1.5;">
                        {explanations.get(i, 'No explanation available.')}
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
        # Restart button
        if st.button("🔄 Create Another Quiz", use_container_width=True):
            for key in ['quiz_data', 'quiz_submitted', 'user_answers', 'explanations']:
                if key in st.session_state:
                    del st.session_state[key]
            st.rerun()
    
    else:
        # Welcome message
        st.markdown("""
        <div class="quiz-card">
            <div style="text-align: center; padding: 2rem;">
                <h3 style="color: #4a5568;">🚀 Ready to Create Your Quiz?</h3>
                <p style="color: #718096; font-size: 1.1rem;">
                    Upload a PDF document and specify a topic to get started with your 
                    AI-powered quiz experience!
                </p>
                <div style="margin: 2rem 0;">
                    <div style="font-size: 4rem;">📚</div>
                </div>
                <p style="color: #a0aec0;">
                    Your quiz will include detailed explanations for each question 
                    to enhance your learning experience.
                </p>
            </div>
        </div>
        """, unsafe_allow_html=True)

# --- Footer ---
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #718096; padding: 1rem;">
    <p>✨ Enhanced with AI-powered explanations and modern UI design</p>
</div>
""", unsafe_allow_html=True)