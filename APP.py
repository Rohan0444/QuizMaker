import streamlit as st
import tempfile
import os
import json
import asyncio
from backend.quiz_llm import QuizCrafter 


st.set_page_config(
    page_title="QuizCraft AI 🧠",
    page_icon="🤖",
    layout="centered",
    initial_sidebar_state="expanded"
)

# --- Session State Initialization ---
# This ensures that variables persist across user interactions
if 'quiz_data' not in st.session_state:
    st.session_state.quiz_data = None
if 'quiz_submitted' not in st.session_state:
    st.session_state.quiz_submitted = False
if 'user_answers' not in st.session_state:
    st.session_state.user_answers = {}

# --- Helper Function to Format Quiz Data ---
def format_quiz_for_display(quiz_json):
    """
    Formats the raw JSON from QuizCrafter into a more UI-friendly structure.
    It separates the option letter (A, B, C, D) from the text.
    """
    formatted_questions = []
    try:
        
        if isinstance(quiz_json, str):
            raw_questions = json.loads(quiz_json)
        else:
            raw_questions = quiz_json

        for q in raw_questions:
            # Strip the letter prefix (e.g., "A) ") from options
            options_text = [opt.split(')', 1)[-1].strip() for opt in q["options"]]
            
            # Find the correct answer text
            correct_option_letter = q["correct_answer"].strip()
            correct_answer_text = ""
            for opt in q["options"]:
                if opt.strip().startswith(correct_option_letter):
                    correct_answer_text = opt.split(')', 1)[-1].strip()
                    break

            formatted_questions.append({
                "question": q["question"],
                "options": options_text,
                "correct_answer": correct_answer_text
            })
        return formatted_questions
    except (json.JSONDecodeError, TypeError, KeyError) as e:
        st.error(f"Error parsing the quiz data from the model. Please try again. Details: {e}")
        st.code(quiz_json) # Display the raw output for debugging
        return None

# --- Main Application UI ---
st.title("QuizCraft AI 🧠")
st.markdown("Upload a PDF, specify a topic, and generate an interactive quiz in seconds!")

# --- Sidebar for Configuration ---
with st.sidebar:
    st.header("⚙️ Configuration")
    
    uploaded_file = st.file_uploader(
        "Upload your PDF", 
        type="pdf",
        help="The document you want to create a quiz from."
    )
    
    topic = st.text_input(
        "Quiz Topic", 
        
        help="The specific topic to focus the quiz on."
    )
    
    st.markdown("---")
    
    if st.button("🚀 Generate Quiz", use_container_width=True, type="primary"):
        if not uploaded_file:
            st.error("Please upload a PDF file first.")
        elif not topic:
            st.error("Please enter a topic for the quiz.")
        else:
            # Reset state for a new quiz
            st.session_state.quiz_data = None
            st.session_state.quiz_submitted = False
            st.session_state.user_answers = {}

            with st.spinner("Hold tight! The AI is crafting your quiz... ⏳"):
                try:
                    # FIX: Manually create and set the asyncio event loop
                    # This is necessary because Streamlit runs in a thread without a default event loop
                    try:
                        loop = asyncio.get_running_loop()
                    except RuntimeError:
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                    
                    # Initialize your QuizCrafter
                    quiz_crafter = QuizCrafter()
                    
                    # Save uploaded file to a temporary location
                    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
                        tmp_file.write(uploaded_file.getvalue())
                        tmp_file_path = tmp_file.name
                    
                    # Run the backend logic
                    quiz_crafter.load_docs(tmp_file_path)
                    raw_quiz_data = quiz_crafter.get_questions(topic)
                    
                    # Clean up the temporary file
                    os.remove(tmp_file_path)
                    
                    # Format and store the quiz in session state
                    st.session_state.quiz_data = format_quiz_for_display(raw_quiz_data)
                    
                    if st.session_state.quiz_data:
                        st.success("Quiz generated successfully!")
                        
                except Exception as e:
                    st.error(f"An error occurred during quiz generation: {e}")

# --- Display Quiz ---
if st.session_state.quiz_data:
    st.markdown("---")
    st.header("👇 Here's Your Quiz!")

    with st.form("quiz_form"):
        user_answers = {}
        for i, q in enumerate(st.session_state.quiz_data):
            st.subheader(f"Question {i+1}: {q['question']}")
            user_answers[i] = st.radio(
                "Select your answer:", 
                q['options'], 
                key=f"q_{i}",
                label_visibility="collapsed"
            )
        
        submitted = st.form_submit_button("Submit Answers", use_container_width=True)

    if submitted:
        st.session_state.user_answers = user_answers
        st.session_state.quiz_submitted = True
        st.rerun()

# --- Display Results ---
if st.session_state.quiz_submitted and st.session_state.quiz_data:
    st.markdown("---")
    st.header("📊 Quiz Results")
    
    score = 0
    quiz_data = st.session_state.quiz_data
    user_answers = st.session_state.user_answers

    for i, q in enumerate(quiz_data):
        if user_answers[i] == q['correct_answer']:
            score += 1

    st.progress(score / len(quiz_data), text=f"You scored {score} out of {len(quiz_data)}")
    
    st.markdown("### Detailed Review:")
    for i, q in enumerate(quiz_data):
        with st.expander(f"Question {i+1}: {q['question']}", expanded=True):
            user_ans = user_answers[i]
            correct_ans = q['correct_answer']
            
            if user_ans == correct_ans:
                st.success(f"**Your answer:** {user_ans} ✅ (Correct!)")
            else:
                st.error(f"**Your answer:** {user_ans} ❌")
                st.info(f"**Correct answer:** {correct_ans}")