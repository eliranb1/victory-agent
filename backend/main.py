from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import anthropic
import base64
import json
import asyncio
import os
from typing import Optional
from pydantic import BaseModel

from agent import VictoryAgent

app = FastAPI(title="Victory Shopping Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

claude_client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

class TextListRequest(BaseModel):
    text: str

class AudioRequest(BaseModel):
    audio_base64: str

# ─── חילוץ רשימת קניות ───────────────────────────────────────────

def extract_list_with_claude(text: str) -> list[dict]:
    """שולח טקסט ל-Claude ומקבל רשימה מובנית"""
    response = claude_client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        messages=[{
            "role": "user",
            "content": f"""אתה עוזר לחלץ רשימת קניות מטקסט בעברית.
חלץ את כל הפריטים מהטקסט הבא והחזר JSON בלבד (ללא טקסט נוסף):
{{
  "items": [
    {{"name": "שם המוצר", "quantity": 1, "unit": "יחידות/ק״ג/ליטר/etc", "notes": "הערות אם יש"}}
  ]
}}

טקסט:
{text}"""
        }]
    )
    raw = response.content[0].text.strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)["items"]


def extract_list_from_image(image_base64: str, media_type: str = "image/jpeg") -> list[dict]:
    """שולח תמונה ל-Claude Vision ומחלץ רשימת קניות"""
    response = claude_client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=1000,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": image_base64
                    }
                },
                {
                    "type": "text",
                    "text": """זוהי תמונה של רשימת קניות בעברית (כתב יד או מודפס).
חלץ את כל הפריטים והחזר JSON בלבד:
{
  "items": [
    {"name": "שם המוצר", "quantity": 1, "unit": "יחידות/ק״ג/ליטר/etc", "notes": ""}
  ]
}"""
                }
            ]
        }]
    )
    raw = response.content[0].text.strip()
    raw = raw.replace("```json", "").replace("```", "").strip()
    return json.loads(raw)["items"]


# ─── נקודות קצה ──────────────────────────────────────────────────

@app.post("/parse/text")
async def parse_text(req: TextListRequest):
    """מקבל טקסט ומחזיר רשימה מובנית"""
    try:
        items = extract_list_with_claude(req.text)
        return {"items": items}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/parse/image")
async def parse_image(file: UploadFile = File(...)):
    """מקבל תמונה (צילום כתב יד / גלריה) ומחזיר רשימה"""
    try:
        content = await file.read()
        b64 = base64.b64encode(content).decode()
        media_type = file.content_type or "image/jpeg"
        items = extract_list_from_image(b64, media_type)
        return {"items": items}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/parse/audio")
async def parse_audio(file: UploadFile = File(...)):
    """מקבל קובץ שמע, מתמלל עם Whisper ומחלץ רשימה"""
    try:
        import openai
        openai_client = openai.OpenAI(api_key=os.environ["OPENAI_API_KEY"])
        content = await file.read()

        # שמירה זמנית
        tmp_path = f"/tmp/{file.filename}"
        with open(tmp_path, "wb") as f:
            f.write(content)

        with open(tmp_path, "rb") as f:
            transcript = openai_client.audio.transcriptions.create(
                model="whisper-1",
                file=f,
                language="he"
            )

        items = extract_list_with_claude(transcript.text)
        return {"items": items, "transcript": transcript.text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/parse/file")
async def parse_file(file: UploadFile = File(...)):
    """מקבל קובץ (txt/pdf/xlsx/docx) ומחלץ רשימה"""
    try:
        content = await file.read()
        filename = file.filename.lower()
        text = ""

        if filename.endswith(".txt"):
            text = content.decode("utf-8", errors="ignore")

        elif filename.endswith(".pdf"):
            import fitz  # PyMuPDF
            import io
            doc = fitz.open(stream=content, filetype="pdf")
            for page in doc:
                text += page.get_text()

        elif filename.endswith((".xlsx", ".xls")):
            import pandas as pd
            import io
            df = pd.read_excel(io.BytesIO(content), header=None)
            text = "\n".join(df.astype(str).values.flatten().tolist())

        elif filename.endswith(".docx"):
            import docx
            import io
            doc = docx.Document(io.BytesIO(content))
            text = "\n".join([p.text for p in doc.paragraphs])

        else:
            # ניסיון כתמונה
            b64 = base64.b64encode(content).decode()
            items = extract_list_from_image(b64, file.content_type or "image/jpeg")
            return {"items": items}

        items = extract_list_with_claude(text)
        return {"items": items}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/shop")
async def shop(items: list = None, body: dict = None):
    """מריץ את הסוכן – גולש לויקטורי ואוסף מוצרים"""
    if body:
        items = body.get("items", [])
    if not items:
        raise HTTPException(status_code=400, detail="No items provided")

    try:
        agent = VictoryAgent(
            username=os.environ["VICTORY_USERNAME"],
            password=os.environ["VICTORY_PASSWORD"]
        )
        result = await agent.shop(items)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/shop/start")
async def shop_start(request: dict):
    """מתחיל תהליך קניות ומחזיר task_id"""
    items = request.get("items", [])
    if not items:
        raise HTTPException(status_code=400, detail="No items provided")

    task_id = f"task_{int(asyncio.get_event_loop().time() * 1000)}"
    tasks[task_id] = {"status": "running", "progress": [], "result": None}

    asyncio.create_task(run_shopping_task(task_id, items))
    return {"task_id": task_id}


tasks = {}

async def run_shopping_task(task_id: str, items: list):
    try:
        agent = VictoryAgent(
            username=os.environ["VICTORY_USERNAME"],
            password=os.environ["VICTORY_PASSWORD"],
            progress_callback=lambda msg: tasks[task_id]["progress"].append(msg)
        )
        result = await agent.shop(items)
        tasks[task_id]["status"] = "done"
        tasks[task_id]["result"] = result
    except Exception as e:
        tasks[task_id]["status"] = "error"
        tasks[task_id]["result"] = {"error": str(e)}


@app.get("/shop/status/{task_id}")
async def shop_status(task_id: str):
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    return tasks[task_id]


@app.get("/health")
async def health():
    return {"status": "ok"}
