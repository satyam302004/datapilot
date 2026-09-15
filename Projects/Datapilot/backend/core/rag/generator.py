"""
RAG Generator — Ollama-based answer generation with grounding.

Ported from CLEANchatbot with DataPilot context fusion support.
"""

import re
import httpx

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "gemma3:4b-it-q4_K_M"

REFUSAL_TEXT = "I don't have enough information to answer that."

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "but", "by", "can", "code", "does", "each",
    "for", "from", "give", "has", "have", "how", "in", "into", "is", "it", "its", "me", "of",
    "on", "or", "point", "should", "that", "the", "their", "them", "there", "this", "to", "true",
    "types", "used", "using", "what", "when", "while", "wise", "with", "you", "your",
}

SYSTEM_PROMPT = """You are DataPilot AI Copilot — a knowledgeable assistant for data analysis, machine learning, and decision intelligence.

Instructions:
- Answer ONLY using the provided context below.
- If the context does not contain enough information, say "I don't have enough information to answer that."
- Keep explanations clear and concise.
- Do NOT make up facts, statistics, model metrics, or predictions.
- When discussing models or data, use only the specific values provided in context.
- If document context is provided, use it as a reference source.
- If DataPilot context is provided, use the actual dataset/model/experiment values.
- Distinguish between document information and DataPilot platform information.
- Use the conversation history to understand follow-up questions.

Response Formatting Instruction:
{format_instruction}

Conversation History:
{history}

{context_sections}

User Question:
{question}

Answer:"""


def _line_is_noise(line: str) -> bool:
    stripped = line.strip()
    if not stripped:
        return True
    if re.fullmatch(r"Page \d+/\d+", stripped):
        return True
    if len(stripped.split()) <= 6 and not re.search(r"[.!?]$", stripped):
        return True
    if any(token in stripped for token in ("print(", "=", "#", "[", "]", "{", "}")):
        return True
    if stripped.startswith(("for ", "while ", "if ", "elif ", "else:", "def ")):
        return True
    return False


def _extract_keywords(claim: str) -> list[str]:
    tokens = re.findall(r"[a-zA-Z][a-zA-Z-]*", claim.lower())
    keywords = [t for t in tokens if t not in STOPWORDS and len(t) >= 3]
    return list(dict.fromkeys(keywords))


def _extractive_answer(question: str, chunks: list[dict]) -> str:
    keywords = _extract_keywords(question)
    candidates = []
    for chunk in chunks:
        for raw_line in chunk["text"].splitlines():
            line = raw_line.strip()
            if _line_is_noise(line):
                continue
            candidates.append(line)

    scored = []
    for line in candidates:
        normalized = line.lower()
        score = sum(2 if len(kw) > 4 else 1 for kw in keywords if kw in normalized)
        scored.append((score, line))

    scored.sort(key=lambda x: x[0], reverse=True)
    selected = [line for score, line in scored if score > 0][:4]
    return " ".join(selected) if selected else ""


def _claim_supported_by_chunk(claim: str, chunk_text: str) -> bool:
    keywords = _extract_keywords(claim)
    if not keywords:
        return True
    chunk = chunk_text.lower()
    matched = sum(1 for kw in keywords if kw in chunk)
    needed = max(1, (len(keywords) * 2 + 2) // 3)
    return matched >= needed


def _filter_supported_claims(answer: str, chunks: list[dict]) -> str:
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", answer.strip()) if s.strip()]
    if not sentences:
        return REFUSAL_TEXT
    kept = [s for s in sentences if any(_claim_supported_by_chunk(s, c["text"]) for c in chunks)]
    return " ".join(kept) if kept else answer


def format_history(messages: list) -> str:
    if not messages:
        return "No previous conversation."
    lines = []
    for msg in messages[-6:]:
        role = "User" if msg.get("role") == "user" else "Assistant"
        lines.append(f"{role}: {msg.get('content', '')}")
    return "\n".join(lines)


def get_format_instruction(question: str) -> str:
    q = question.lower()
    if any(t in q for t in ("point wise", "point-wise", "numbered")):
        return "Reply only as a markdown numbered list. Put each point on its own line."
    if "bullet" in q:
        return "Reply only as a markdown bullet list. Put each bullet on its own line."
    if any(t in q for t in ("short", "brief")):
        return "Reply briefly in 2-4 short sentences."
    return "Reply in short factual sentences using only explicit facts from the context."


def build_context_sections(document_chunks: list[dict], datapilot_context: str) -> str:
    sections = []
    if document_chunks:
        doc_parts = []
        for i, chunk in enumerate(document_chunks):
            source = chunk["metadata"].get("source", "unknown")
            page = chunk["metadata"].get("page", "?")
            doc_parts.append(f"[Source: {source}, Page {page}]\n{chunk['text']}")
        sections.append("[DOCUMENT CONTEXT]\n" + "\n\n---\n\n".join(doc_parts))

    if datapilot_context:
        sections.append("[DATAPILOT CONTEXT]\n" + datapilot_context)

    return "\n\n".join(sections) if sections else "No context available."


async def generate_answer(question: str, document_chunks: list[dict],
                          datapilot_context: str, messages: list,
                          ollama_url: str, ollama_model: str) -> dict:
    extractive = _extractive_answer(question, document_chunks)
    if extractive and not datapilot_context:
        return {"answer": extractive, "sources": [], "method": "extractive"}

    context_sections = build_context_sections(document_chunks, datapilot_context)
    history = format_history(messages)
    format_instruction = get_format_instruction(question)

    prompt = SYSTEM_PROMPT.format(
        format_instruction=format_instruction,
        history=history,
        context_sections=context_sections,
        question=question,
    )

    sources = []
    for chunk in document_chunks:
        meta = chunk.get("metadata", {})
        src = {"document": meta.get("source", "unknown")}
        if meta.get("page"):
            src["page"] = meta["page"]
        if src not in sources:
            sources.append(src)

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(ollama_url, json={
                "model": ollama_model,
                "prompt": prompt,
                "stream": False,
            })
            response.raise_for_status()
            data = response.json()
            raw_answer = data.get("response", "").strip()
            if not raw_answer:
                return {"answer": REFUSAL_TEXT, "sources": sources, "method": "ollama_empty"}

            if document_chunks:
                filtered = _filter_supported_claims(raw_answer, document_chunks)
                return {"answer": filtered or raw_answer, "sources": sources, "method": "ollama_grounded"}

            return {"answer": raw_answer, "sources": sources, "method": "ollama"}
    except Exception as e:
        return {"answer": f"[Ollama unavailable: {e}]", "sources": sources, "method": "error"}
