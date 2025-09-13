# backend/quiz_llm.py

import json
import re
import ast
from dotenv import load_dotenv
from typing import List, Dict, Any

# --- MODIFIED IMPORTS ---
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_core.messages import HumanMessage, SystemMessage
# Google Gemini LLM & embeddings (your current choice)
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .template import SYSTEM_MSG, USER_MSG

# Load environment variables from .env file (for the GOOGLE_API_KEY)
load_dotenv()


def _extract_json_like(text: str):
    """
    Attempt to extract JSON array or object from the model output.
    Tries a few heuristics and fallbacks:
      1) regex find first [...] or {...}
      2) json.loads
      3) ast.literal_eval
      4) naive single->double quote replace and json.loads
    Returns parsed Python object or raises ValueError.
    """
    text = text.strip()

    # Try to find the first JSON array/object using regex
    patterns = [r"(\[.*\])", r"(\{.*\})"]
    for pat in patterns:
        m = re.search(pat, text, flags=re.DOTALL)
        if m:
            candidate = m.group(1).strip()
            # try json.loads
            try:
                return json.loads(candidate)
            except Exception:
                # try ast.literal_eval (handles single quotes)
                try:
                    return ast.literal_eval(candidate)
                except Exception:
                    # try naive single->double quote replacement
                    try:
                        candidate2 = candidate.replace("'", '"')
                        return json.loads(candidate2)
                    except Exception:
                        # continue to other patterns/fallbacks
                        pass

    # As last attempt, try to json.loads the whole text
    try:
        return json.loads(text)
    except Exception:
        try:
            return ast.literal_eval(text)
        except Exception:
            # final fallback: replace single quotes with double quotes and try again
            try:
                return json.loads(text.replace("'", '"'))
            except Exception as e:
                raise ValueError(f"Could not parse JSON from model output: {e}")


class QuizCrafter:
    def __init__(self, base_url: str = None, model: str = "gemini-1.5-flash") -> None:
        """
        QuizCrafter constructs an index from PDF docs and queries the LLM to
        generate quizzes. The LLM is instructed to include a detailed 'explanation'
        field for every question.
        """
        self.system = SYSTEM_MSG
        self.user = USER_MSG

        # Embeddings + LLM (Google Gemini)
        self.embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")

        # If base_url or other config are required, they should be handled by env
        kwargs = {}
        if base_url:
            kwargs["base_url"] = base_url

        self.llm = ChatGoogleGenerativeAI(
            model=model,
            temperature=0.7,
            **kwargs,
        )

        self.documents = None
        self.index = None

    # ---------- Document loading / indexing ----------
    def load_docs(self, file_path: str):
        print("Loading document...")
        self._load_docs(file_path)
        print("Document loaded successfully.")
        return self.documents

    def _load_docs(self, file_path: str):
        loader = PyMuPDFLoader(file_path)
        self.documents = loader.load()

    def split_docs(self, documents, chunk_size=700, chunk_overlap=20):
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size, chunk_overlap=chunk_overlap
        )
        docs = text_splitter.split_documents(documents=documents)
        return docs

    def create_index(self):
        if not self.documents:
            raise ValueError("No documents loaded. Call load_docs() first.")
        print("Creating FAISS Index...")
        docs = self.split_docs(self.documents)
        self.index = FAISS.from_documents(documents=docs, embedding=self.embeddings)
        print("Index created successfully.")
        return self.index

    def get_similar_docs(self, index, query, k=2):
        similar_docs = index.similarity_search(query=query, k=k)
        return similar_docs

    # ---------- Prompting / chat message assembly ----------
    def load_chat_msg(self, topic: str, num_questions: int = 5) -> List:
        """
        Build the messages list for the initial quiz-generation request.
        Adds explicit instructions to produce an 'explanation' for each question.
        """
        print("Loading Chat Template...")
        index = self.create_index()
        query_docs = self.get_similar_docs(index, topic, k=4)
        text = "\n\n".join([doc.page_content for doc in query_docs])

        # Ensure the user template receives the context
        base_user = self.user.format(context=text)

        # Append explicit JSON & explanation requirements to avoid missing fields
        extra_instructions = f"""
Please generate exactly {num_questions} multiple-choice questions strictly focused on the topic:
"{topic}".

Requirements (very important):
- Return a JSON array (top-level) containing objects for each question.
- Each object must have:
  - "question": string
  - "options": array of 4 strings formatted like "A) ...", "B) ...", "C) ...", "D) ..."
  - "correct_answer": single letter "A" or "B" or "C" or "D"
  - "explanation": a clear and detailed explanation (2-5 sentences) explaining WHY the correct option is correct and why the others are not.

Return ONLY the JSON array and nothing else (no surrounding commentary). If you include code fences, ensure the JSON is inside them.
"""

        messages = [
            SystemMessage(content=self.system),
            HumanMessage(content=base_user + "\n\n" + extra_instructions),
        ]
        print("Chat Template Loaded.")
        # keep context text available for follow-up explanation generation if needed
        self._last_context_text = text
        return messages

    # ---------- Main question generation ----------
    def get_questions(self, topic: str, num_questions: int = 5) -> List[Dict[str, Any]]:
        print("Requesting questions...")
        messages = self.load_chat_msg(topic, num_questions=num_questions)

        # invoke the LLM
        result = self.llm.invoke(messages)
        # the ChatGoogleGenerativeAI returns an object with .content
        result_text = str(result.content).strip()

        # normalize triple-backtick / fences and try to extract JSON
        # (handles cases where model wraps JSON in ```json ... ``` or ``` ... ```
        result_text = re.sub(r"^```(?:json)?", "", result_text, flags=re.IGNORECASE)
        result_text = re.sub(r"```$", "", result_text)

        try:
            questions = _extract_json_like(result_text)
        except ValueError as e:
            # printing the output for debugging (helpful during development)
            print("Error parsing result into JSON:")
            print(result_text)
            print("Parsing error:", e)
            return None

        # ensure we have a list
        if not isinstance(questions, list):
            print("Parsed JSON is not a list of questions.")
            return None

        # ensure each question has 'explanation' - if any missing or empty, request explanations
        missing_expl = [i for i, q in enumerate(questions) if not q.get("explanation") or not str(q.get("explanation")).strip()]

        if missing_expl:
            print(f"{len(missing_expl)} question(s) missing explanation. Requesting explanations from LLM...")
            try:
                questions = self._generate_explanations(questions)
            except Exception as e:
                # if explanation generation fails, fill with fallback explanations
                print("Failed to generate explanations via LLM:", e)
                for i, q in enumerate(questions):
                    if not q.get("explanation") or not str(q.get("explanation")).strip():
                        q["explanation"] = f"The correct answer is {q.get('correct_answer', '')}. Review the referenced material for details."

        # persist to disk for debugging
        try:
            with open("questions.json", "w", encoding="utf-8") as f:
                json.dump(questions, f, indent=4, ensure_ascii=False)
        except Exception:
            pass

        print("Questions Generated successfully.")
        return questions

    # ---------- Explanation augmentation (batch) ----------
    def _generate_explanations(self, questions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Send a follow-up request to the LLM to fill in explanations for any missing items.
        We send the questions (without explanations) and ask the model to return the same JSON
        array with the 'explanation' field populated.
        """
        # Build payload of questions (strip any existing explanation)
        minimal_questions = []
        for q in questions:
            minimal_questions.append({
                "question": q.get("question", ""),
                "options": q.get("options", []),
                "correct_answer": q.get("correct_answer", "")
            })

        followup_system = SystemMessage(content=self.system)
        followup_user_content = (
            "I will provide a JSON array of questions. For each entry, add a detailed 'explanation' field "
            "that explains why the correct option is correct (2-5 sentences). Return ONLY the updated JSON array."
            "\n\nHere are the questions:\n\n" + json.dumps(minimal_questions, ensure_ascii=False, indent=2)
        )
        followup_messages = [followup_system, HumanMessage(content=followup_user_content)]

        result = self.llm.invoke(followup_messages)
        result_text = str(result.content).strip()

        # strip fences
        result_text = re.sub(r"^```(?:json)?", "", result_text, flags=re.IGNORECASE)
        result_text = re.sub(r"```$", "", result_text)

        try:
            updated = _extract_json_like(result_text)
        except ValueError as e:
            print("Could not parse explanations response:", e)
            raise

        # If everything parsed correctly, merge explanations back into original questions
        if isinstance(updated, list):
            # map explanations back (by index)
            for i, upd in enumerate(updated):
                if i < len(questions):
                    expl = upd.get("explanation") or upd.get("explain") or ""
                    if expl and str(expl).strip():
                        questions[i]["explanation"] = expl
        else:
            raise ValueError("Explanations response is not a list.")

        return questions
