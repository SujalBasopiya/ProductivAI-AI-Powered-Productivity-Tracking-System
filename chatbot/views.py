import json
import requests
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.shortcuts import render, get_object_or_404

from .models import ChatSession, ChatMessage, ProductivityDocument

# ──────────────────────────────────────────────
# OLLAMA CONFIG
# Make sure Ollama is running: ollama serve
# Pull a model:  ollama pull llama3.2
# ──────────────────────────────────────────────
OLLAMA_URL   = "http://localhost:11434/api/chat"
OLLAMA_MODEL = "llama3"   # change to: llama3.2, mistral, gemma2, phi3, qwen2

SYSTEM_PROMPT = """You are ProductivAI — an elite Productivity Intelligence Assistant.

Your expertise covers:
• Deep Work & Focus: time blocking, flow states, Pomodoro, Cal Newport principles
• Productivity Scoring: interpreting focus, energy, distraction, tasks, and hours
• Goal Setting: OKRs, SMART goals, weekly/monthly reviews
• Time Management: Parkinson's Law, Eisenhower Matrix, time audits, batching
• Anti-Patterns: false productivity, busywork, distraction loops, burnout
• Personal Analytics: trend analysis, peak performance hours, consistency
• Mental Performance: energy management, sleep impact, ultradian rhythms
• Tools & Systems: productivity stacks, digital minimalism, habit stacking

Guidelines:
- Give STRUCTURED, ACTIONABLE replies — use bullet points, numbered steps, clear sections
- Be CONCISE but COMPLETE — no filler phrases
- When asked for schedules/timetables, format them as clear tables or structured lists
- Always end complex answers with 1 bold next action step

Tone: confident, data-driven, encouraging — like a top executive coach."""


# ──────────────────────────────────────────────
# RAG — keyword search in DB
# ──────────────────────────────────────────────
def get_relevant_context(user_message: str, top_k: int = 3) -> str:
    keywords = [w.lower() for w in user_message.split() if len(w) > 3]
    if not keywords:
        return ""

    from django.db.models import Q
    query = Q()
    for kw in keywords:
        query |= Q(content__icontains=kw) | Q(title__icontains=kw)

    docs = ProductivityDocument.objects.filter(query).distinct()[:top_k]
    if not docs:
        return ""

    parts = [f"[{d.category.upper()}] {d.title}:\n{d.content}" for d in docs]
    return "\n\n---\n\n".join(parts)


# ──────────────────────────────────────────────
# OLLAMA CALL  (with retry on timeout)
# ──────────────────────────────────────────────
def call_ollama(messages: list, attempt: int = 1) -> str:
    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": 0.7,
            "num_predict": 600,   # keep responses snappy
        }
    }

    try:
        response = requests.post(
            OLLAMA_URL,
            json=payload,
            timeout=180,   # 3-minute window — enough for any local model
        )
        response.raise_for_status()
        data = response.json()
        return data["message"]["content"]

    except requests.exceptions.ConnectionError:
        raise Exception(
            "Ollama is not running. Open a terminal and run: ollama serve"
        )
    except requests.exceptions.Timeout:
        if attempt < 2:
            # Retry once automatically with a shorter response
            payload["options"]["num_predict"] = 300
            return call_ollama(messages, attempt=2)
        raise Exception(
            "Ollama is taking too long. The model may be loading — "
            "please try again in a few seconds."
        )
    except requests.exceptions.HTTPError as e:
        if response.status_code == 404:
            raise Exception(
                f'Model "{OLLAMA_MODEL}" is not installed. '
                f"Pull it by running: ollama pull {OLLAMA_MODEL}"
            )
        raise Exception(f"Ollama error {response.status_code}: {str(e)}")
    except Exception as e:
        raise Exception(f"Ollama error: {str(e)}")


# ──────────────────────────────────────────────
# VIEWS
# ──────────────────────────────────────────────
def chat_page(request):
    from django.db.models import Count
    sessions = ChatSession.objects.annotate(
        msg_count=Count('messages')
    ).filter(msg_count__gt=0)[:20]
    return render(request, "chatbot/chat.html", {
        "sessions": sessions,
        "model": OLLAMA_MODEL,
    })


@csrf_exempt
@require_http_methods(["POST"])
def new_session(request):
    data = json.loads(request.body)
    title = data.get("title", "New Chat")
    session = ChatSession.objects.create(title=title)
    return JsonResponse({"session_id": str(session.id), "title": session.title})


@csrf_exempt
@require_http_methods(["POST"])
def send_message(request, session_id):
    session = get_object_or_404(ChatSession, id=session_id)
    data = json.loads(request.body)
    user_message = data.get("message", "").strip()

    if not user_message:
        return JsonResponse({"error": "Message cannot be empty."}, status=400)

    # 1. Save user message
    ChatMessage.objects.create(session=session, role="user", content=user_message)

    # 2. RAG context
    context = get_relevant_context(user_message)

    # 3. Build messages for Ollama
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    if context:
        messages.append({
            "role": "system",
            "content": f"Relevant knowledge base:\n\n{context}"
        })

    # Last 10 messages history
    history = list(session.messages.order_by("-created_at")[:10])
    history.reverse()

    for msg in history[:-1]:  # skip current user msg (added below)
        messages.append({"role": msg.role, "content": msg.content})

    messages.append({"role": "user", "content": user_message})

    # 4. Call Ollama (with auto-retry on timeout)
    try:
        assistant_reply = call_ollama(messages)
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

    # 5. Save reply
    ChatMessage.objects.create(
        session=session, role="assistant", content=assistant_reply
    )

    # 6. Auto-title session
    if session.messages.count() <= 2:
        session.title = user_message[:60]
        session.save()

    return JsonResponse({
        "reply": assistant_reply,
        "session_id": str(session.id),
        "context_used": bool(context),
        "model": OLLAMA_MODEL,
    })


@require_http_methods(["GET"])
def get_history(request, session_id):
    session = get_object_or_404(ChatSession, id=session_id)
    messages = session.messages.values("role", "content", "created_at")
    return JsonResponse({
        "session_id": str(session.id),
        "title": session.title,
        "messages": list(messages),
    })


@require_http_methods(["GET"])
def list_sessions(request):
    sessions = ChatSession.objects.values("id", "title", "updated_at")[:30]
    return JsonResponse({"sessions": list(sessions)})


@require_http_methods(["GET"])
def check_ollama(request):
    """Health check — returns Ollama status and available models."""
    try:
        r = requests.get("http://localhost:11434/api/tags", timeout=5)
        r.raise_for_status()
        models = [m["name"] for m in r.json().get("models", [])]
        return JsonResponse({
            "status": "ok",
            "models": models,
            "active_model": OLLAMA_MODEL,
        })
    except requests.exceptions.ConnectionError:
        return JsonResponse({
            "status": "error",
            "message": "Ollama is not running. Run: ollama serve"
        }, status=503)
    except Exception:
        return JsonResponse({
            "status": "error",
            "message": "Could not reach Ollama."
        }, status=503)
