from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods
from cryptography.fernet import InvalidToken
from . import memory, routing


import json
import re
from .models import ChatMessage, Chat

# -----------------------------
# GEMINI SETUP
# -----------------------------
import os
from dotenv import load_dotenv
from django.views.decorators.http import require_POST
from django.db import transaction
from functools import lru_cache

# Load environment variables
load_dotenv()

@lru_cache(maxsize=1)
def model_client():
    from google import genai
    if os.getenv("MINDMATE_PRIVATE_PROVIDER") != "1":
        raise RuntimeError("Verify provider data-use terms before enabling inference.")
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"], http_options={"timeout": 20000})


def login_view(request):
    if request.method == 'POST':
        user = authenticate(
            request,
            username=request.POST['username'],
            password=request.POST['password']
        )

        if user:
            login(request, user)
            return redirect('home')

        return render(request, 'login.html', {'error': 'Invalid credentials'})

    return render(request, 'login.html')


# -----------------------------
# SIGNUP
# -----------------------------
def signup_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']

        if User.objects.filter(username=username).exists():
            return render(request, 'signup.html', {'error': 'User already exists'})

        user = User.objects.create_user(username=username, password=password)
        login(request, user)
        return redirect('home')

    return render(request, 'signup.html')


# -----------------------------
# HOME
# -----------------------------
@login_required
@ensure_csrf_cookie
@never_cache
def home(request):
    chats = Chat.objects.filter(user=request.user).order_by("-created_at")

    chat = None
    chat_id = request.GET.get("chat_id")

    if chat_id:
        try:
            chat = Chat.objects.get(
                id=chat_id,
                user=request.user
            )
        except (Chat.DoesNotExist, ValueError, OverflowError):
            chat = chats.first()
    else:
        chat = chats.first()

    messages = []

    if chat:
        messages = ChatMessage.objects.filter(
            chat=chat, user=request.user
        ).order_by("timestamp")

    return render(request, "home.html", {
        "messages": messages,
        "chats": chats,
        "current_chat": chat,
        "modes": routing.MODES,
    })
# -----------------------------
# LOGOUT
# -----------------------------
def logout_view(request):
    logout(request)
    return redirect('login')


# -----------------------------
# NEW CHAT
# -----------------------------
@login_required
def new_chat(request):
    chat = Chat.objects.create(
        user=request.user,
        title="New Chat"
    )

    return redirect(f"/home/?chat_id={chat.id}")


# -----------------------------
# CHAT API
# -----------------------------
def _payload(request):
    try:
        data = json.loads(request.body)
    except (ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def _owned_chat(user, pk):
    if type(pk) not in (int, str) or not re.fullmatch(r"[1-9][0-9]{0,18}", str(pk)):
        return None
    if int(pk) > 2**63 - 1:
        return None
    return Chat.objects.filter(id=pk, user=user).first()


def _error(status=400):
    return JsonResponse({"status": "error"}, status=status)


@login_required
@require_POST
@never_cache
def chat(request):
    data = _payload(request)
    message = data.get("message")
    mode = data.get("mode", "auto")
    if not isinstance(mode, str) or mode not in routing.MODES or not isinstance(message, str):
        return _error()
    if not message.strip() or not valid_text(message):
        return _error()
    if len(message) > 32000 or routing.cost(message) > 64000:
        if routing.danger(message.lower()):
            return JsonResponse({"response": routing.CRISIS, "unsaved": True, "intent": "crisis_support"})
        return JsonResponse({"error": "Message exceeds 32,000 characters or 64 KB. Split it into parts. Nothing was saved."}, status=413)
    message = message.strip()
    thread = None
    if data.get("chat_id") is not None:
        thread = _owned_chat(request.user, data["chat_id"])
        if thread is None:
            return _error(404)

    decision = routing.route(message, mode)
    used = False
    if decision.intent == "crisis_support":
        response = routing.CRISIS
    else:
        try:
            notes = ""
            if data.get("use_memory", True) is True and decision.intent not in (
                    "technical_question", "casual_conversation", "general_information"):
                notes = memory.read(request.user)
            turns = ChatMessage.objects.filter(chat=thread, user=request.user).order_by(
                "-timestamp", "-pk")[:30] if thread else []
            payload = routing.context(message, decision, turns, notes)
            used = bool(payload["selected_notes"])
            response = get_bot_response(payload, decision)
        except InvalidToken:
            return JsonResponse({"error": "Saved notes could not be opened. Turn memory off to continue."}, status=503)
        if not response or not response.strip():
            return JsonResponse({"error": "No reply was available. Your message was not saved. Please retry."}, status=503)

    # Never send a second copy of the first message to a title generator.
    title = None
    if not thread or thread.title == "New Chat":
        title = {
            "technical_question": "Technical help", "academic_question": "Study discussion",
            "career_guidance": "Career discussion", "casual_conversation": "Conversation",
        }.get(decision.intent, "Personal conversation")
    with transaction.atomic():
        if thread is None:
            thread = Chat.objects.create(user=request.user, title=title or "New Chat")
        else:
            thread = Chat.objects.select_for_update().filter(pk=thread.pk, user=request.user).first()
            if thread is None:
                return _error(404)
            if title and thread.title == "New Chat":
                thread.title = title
                thread.save(update_fields=["title"])
        ChatMessage.objects.create(chat=thread, user=request.user, message=message, response=response)
    return JsonResponse({"response": response, "chat_id": thread.id, "title": thread.title,
                         "intent": decision.intent, "mode": decision.mode, "memory_used": used})


@login_required
@require_POST
def rename_chat(request):
    data = _payload(request)
    title = data.get("title")
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 200:
        return _error()
    thread = _owned_chat(request.user, data.get("chat_id"))
    if not thread:
        return _error(404)
    thread.title = title.strip()
    thread.save(update_fields=["title"])
    return JsonResponse({"status": "success"})


@login_required
@require_POST
def delete_chat(request):
    thread = _owned_chat(request.user, _payload(request).get("chat_id"))
    if not thread:
        return _error(404)
    thread.delete()
    return JsonResponse({"status": "deleted"})


def valid_text(text):
    try:
        text.encode("utf-8")
        return chr(0) not in text
    except UnicodeError:
        return False


def get_bot_response(payload, decision):
    try:
        instructions = routing.instructions(decision)
        previous = {turn["reply"].strip().casefold() for turn in payload["prior_excerpts"]}
        for _ in range(2):
            result = model_client().models.generate_content(
                model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
                contents=json.dumps(payload, ensure_ascii=False),
                config={"system_instruction": instructions,
                        "max_output_tokens": 2048},
            )
            reply = (result.text or "").strip()
            if not reply:
                return None
            if reply.casefold() not in previous:
                return reply
            instructions += " Your last reply repeated a prior answer. Refer specifically to the latest message and respond differently."
        return None
    except Exception:
        return None


@login_required
@never_cache
@require_http_methods(["GET", "POST", "DELETE"])
def personal_memory(request):
    if request.method == "DELETE":
        memory.PersonalNote.objects.filter(user=request.user).delete()
        return JsonResponse({"deleted": True})
    if request.method == "POST":
        data = _payload(request)
        text = data.get("text")
        if (data.get("consent") is not True or not isinstance(text, str)
                or not text.strip() or len(text) > 12000 or not valid_text(text)):
            return _error()
        memory.save(request.user, text.strip())
        return JsonResponse({"saved": True})
    try:
        return JsonResponse({"text": memory.read(request.user)})
    except InvalidToken:
        return _error(503)


@login_required
@require_POST
@transaction.atomic
def clear_history(request):
    if _payload(request).get("confirm") is not True:
        return _error()
    ChatMessage.objects.filter(user=request.user).delete()
    Chat.objects.filter(user=request.user).delete()
    return JsonResponse({"deleted": True})
