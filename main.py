# main.py
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
from dotenv import load_dotenv
import openai

from rag_index import get_index
from tts_utils import synthesize_to_mp3

# -------------------- Load Environment --------------------
load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    print("⚠️ WARNING: OPENAI_API_KEY not set. LLM endpoints will return local results only.")
else:
    openai.api_key = OPENAI_API_KEY

# -------------------- App Initialization --------------------
app = FastAPI(title="RAG Conversational API")

origins = ["http://localhost:3000", "http://127.0.0.1:3000"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -------------------- Models --------------------
class QueryRequest(BaseModel):
    query: str
    top_k: Optional[int] = 1   # ✅ Only fetch top 1 document now

class ChatMessage(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[ChatMessage]
    top_k: Optional[int] = 1   # ✅ Only top 1

# -------------------- Helper Functions --------------------
def build_prompt(query: str, retrieved_texts: list) -> str:
    # Use only the most relevant retrieved text
    context = retrieved_texts[0] if retrieved_texts else "No relevant data found."
    return f"""
You are an expert tutor. Answer the user's question clearly and concisely.

CONTEXT:
{context}

USER QUESTION:
{query}

Your answer must be short and friendly.
Return emotion at end in JSON like {{ "emotion": "explaining" }}.
"""

def fallback_emotion_from_text(text: str) -> str:
    txt = text.lower()
    if any(w in txt for w in ["great", "good", "happy", "excellent"]):
        return "happy"
    if any(w in txt for w in ["sorry", "apologize", "can't"]):
        return "sad"
    if any(w in txt for w in ["thinking", "let me", "moment", "hold"]):
        return "thinking"
    return "neutral"

def parse_emotion(answer: str):
    import re
    m = re.search(r'\{["\']?emotion["\']?\s*:\s*["\']?([a-zA-Z0-9_-]+)["\']?\s*\}\s*$', answer)
    emotion = None
    if m:
        emotion = m.group(1)
        answer = re.sub(r'\{["\']?emotion["\']?\s*:\s*["\']?[a-zA-Z0-9_-]+["\']?\s*\}\s*$', '', answer).strip()
    if not emotion:
        emotion = fallback_emotion_from_text(answer)
    return answer, emotion

# -------------------- Routes --------------------
@app.get("/")
def root():
    return {"message": "✅ RAG Conversational API is running!"}

@app.post("/chat")
async def chat_single(req: ChatRequest):
    """Each question is answered independently using only top-1 retrieved doc"""
    if not req.messages:
        raise HTTPException(status_code=400, detail="No messages provided.")
    
    # Only latest user message
    last_user_message = next((m.content for m in reversed(req.messages) if m.role == "user"), None)
    if not last_user_message:
        raise HTTPException(status_code=400, detail="No user message found.")

    idx = get_index()
    retrieved = idx.query(last_user_message, k=req.top_k)
    retrieved_texts = [t for s, t in retrieved]
    prompt = build_prompt(last_user_message, retrieved_texts)

    # If no OpenAI key
    if not OPENAI_API_KEY:
        text = retrieved_texts[0] if retrieved_texts else "No documents found."
        return {"text": text, "emotion": "neutral"}

    try:
        chat_messages = [
            {"role": "system", "content": "You are a helpful tutor."},
            {"role": "user", "content": prompt}
        ]
        resp = openai.ChatCompletion.create(
            model="gpt-4o-mini",
            messages=chat_messages,
            max_tokens=300,
            temperature=0.3
        )
        answer = resp["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print("❌ OpenAI error:", e)
        answer = "I'm sorry, I couldn't fetch an answer."

    answer, emotion = parse_emotion(answer)
    return {"text": answer, "emotion": emotion}

@app.post("/tts")
async def tts_endpoint(payload: dict):
    text = payload.get("text", "")
    if not text:
        raise HTTPException(status_code=400, detail="text required")
    audio_bytes = synthesize_to_mp3(text)
    return StreamingResponse(iter([audio_bytes]), media_type="audio/mpeg")
