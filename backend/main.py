import os
import shutil
from typing import List

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from quiz_llm import QuizCrafter

app = FastAPI()

# CORS setup to allow React/Streamlit frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 🔒 Replace with your frontend domain in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize QuizCrafter (fallback to localhost)
ques_llm = QuizCrafter(base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434"))

# Directory for uploaded PDFs
UPLOAD_FOLDER = "./uploads"


# -------------------- MODELS --------------------
class Answer(BaseModel):
    text: str
    correct: bool


class QuestionResponse(BaseModel):
    question: str
    answers: List[Answer]
    explanation: str = ""   # ✅ make optional


# -------------------- HELPERS --------------------
def format_questions(questions):
    formatted_questions = []
    for question_obj in questions:
        correct_letter = question_obj["correct_answer"].strip()

        # Extract correct answer text
        correct_answer_text = None
        for opt in question_obj["options"]:
            if opt.strip().startswith(correct_letter):
                correct_answer_text = opt.split(")", 1)[-1].strip()
                break

        formatted_question = {
            "question": question_obj["question"],
            "answers": [
                {
                    "text": opt.split(")", 1)[-1].strip(),
                    "correct": (opt.split(")", 1)[-1].strip() == correct_answer_text),
                }
                for opt in question_obj["options"]
            ],
            "explanation": question_obj.get("explanation", ""),
        }

        formatted_questions.append(QuestionResponse(**formatted_question))

    return formatted_questions


# -------------------- ENDPOINTS --------------------

# 1) Upload PDF
@app.post("/upload/")
async def upload_pdf(file: UploadFile = File(...)):
    try:
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        file_path = os.path.join(UPLOAD_FOLDER, "book.pdf")
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        return {"message": "File uploaded successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 2) Generate questions
@app.post("/generate-questions/", response_model=List[QuestionResponse])
async def generate_questions(topic: str = Form(...)):
    try:
        pdf_path = os.path.join(UPLOAD_FOLDER, "book.pdf")
        if not os.path.exists(pdf_path):
            raise HTTPException(status_code=400, detail="PDF not uploaded")

        ques_llm.load_docs(pdf_path)
        questions = ques_llm.get_questions(topic)

        formatted_questions = format_questions(questions)
        return formatted_questions

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
