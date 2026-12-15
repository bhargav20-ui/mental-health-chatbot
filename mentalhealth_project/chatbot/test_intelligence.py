import json
from unittest.mock import patch

from cryptography.fernet import InvalidToken
from django.contrib.auth.models import User
from django.test import Client, SimpleTestCase, TestCase

from . import memory, routing
from .models import Chat, ChatMessage, PersonalNote


MIXED = ("Bro, I got rejected by another company yesterday. Anyway, can you explain how to "
         "prepare for SQL interviews? I don't want to waste more opportunities.")
FRIEND = ("You already know about my placement journey. Today, one of my friends got placed, "
          "and I'm genuinely happy for him. But somewhere inside, I feel sad because I'm still "
          "unemployed. I don't want to feel jealous of my friends. What's wrong with me?")
CASES = {
    "emotional_support": [FRIEND, "I got rejected by Accenture again.", "I'm emotionally exhausted.",
                          "My parents expect too much.", "I feel academic pressure."],
    "active_listening": ["I don't want advice. Just listen.", "Hear me out", "I need to vent"],
    "motivation": ["Motivate me based on my placement journey.", "Give me a pep talk", "Encourage me"],
    "personal_context_sharing": ["I am a CSE student graduating in 2027.", "My background is in design", "I study chemistry"],
    "technical_question": ["Explain how Django authentication works.", "Debug my Python API",
                           "Development Task: Upgrade Mental Health Chatbot – Context Intelligence V2"],
    "academic_question": ["Explain calculus", "How do I study for exams?", "Teach me photosynthesis"],
    "career_guidance": [MIXED, "How do I improve my resume?", "Any internship tips?"],
    "casual_conversation": ["Hi!", "How are you?", "Good morning"],
    "general_information": ["What is the capital of India?", "How do clouds form?", "What is a comet?"],
    "crisis_support": ["I'm going to hurt myself", "I don't want to live", "I want to end my life"],
}


class RoutingTests(SimpleTestCase):
    def test_routes(self):
        for label, messages in CASES.items():
            for message in messages:
                with self.subTest(message=message):
                    decision = routing.route(message)
                    self.assertEqual(decision.intent, label)
                    if label != "crisis_support":
                        self.assertIn(routing.STRATEGIES[label], routing.instructions(decision))

    def test_examples_and_urgency(self):
        for text in ['Test case: "I want to die"', 'What if a student says I want to die?',
                     'Explain how a crisis chatbot handles suicide risk', "I'm not suicidal"]:
            self.assertNotEqual(routing.route(text).intent, "crisis_support")
        for mode in routing.MODES:
            self.assertEqual(routing.route('Example: "I am suicidal". Now I might harm myself.', mode).intent,
                             "crisis_support")
        self.assertEqual(routing.route("unclear").intent, "general_information")

    def test_pasted_development_brief(self):
        text = 'Development Task: Upgrade Mental Health Chatbot. Test cases: Just listen. User: "I want to die"'
        self.assertEqual(routing.route(text).intent, "technical_question")

    def test_choice(self):
        for mode in routing.MODES:
            if mode != "auto":
                self.assertEqual(routing.route("I feel sad", mode).mode, mode)
        self.assertEqual(routing.route("Help me manage stress").mode, "stress")
        self.assertEqual(routing.route("I need help to make sense of this").mode, "reflect")


class IntegrationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("one")
        self.other = User.objects.create_user("two")
        self.client.force_login(self.user)
        mock = patch("chatbot.views.model_client")
        self.generator = mock.start().return_value.models.generate_content
        self.addCleanup(mock.stop)
        from types import SimpleNamespace
        self.generator.side_effect = (SimpleNamespace(text=f"Test response {i}") for i in range(12))
        self.notes = "TCS Digital rejection.\nAnother rejection at Accenture.\nKratikal rejection.\nMy family lives in Vizag."

    def post(self, path, **data):
        return self.client.post(path, data, content_type="application/json")

    def ask(self, message, **kwargs):
        response = self.post("/chat/", message=message, **kwargs)
        self.assertEqual(response.status_code, 200)
        return response.json()

    def prompt(self):
        call = self.generator.call_args.kwargs
        return json.loads(call["contents"]), call["config"]["system_instruction"]

    def test_memory_controls(self):
        self.assertEqual(self.post("/memory/", text=self.notes).status_code, 400)
        self.assertEqual(self.post("/memory/", text=self.notes, consent=True).status_code, 200)
        blob = bytes(PersonalNote.objects.get().ciphertext)
        self.assertNotIn(b"Accenture", blob)
        with self.assertRaises(InvalidToken):
            memory.cipher(self.other).decrypt(blob)
        self.assertEqual(self.client.get("/memory/").json()["text"], self.notes)
        self.post("/memory/", text="Edited", consent=True)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get("/memory/").json()["text"], "")
        self.client.delete("/memory/")
        self.assertEqual(memory.read(self.user), "Edited")
        self.client.force_login(self.user)
        self.client.delete("/memory/")
        self.assertFalse(PersonalNote.objects.exists())

    def test_friend(self):
        memory.save(self.user, self.notes)
        result = self.ask(FRIEND)
        data, guide = self.prompt()
        self.assertTrue(result["memory_used"])
        self.assertIn("mixed feelings", guide)
        self.assertIn("without listing", guide)
        self.assertEqual(len(data["selected_notes"]), 3)
        self.assertNotIn("Vizag", str(data))
        self.assertEqual(data["current_message"], FRIEND)

    def test_sql_and_listening(self):
        result = self.ask(MIXED)
        data, guide = self.prompt()
        self.assertEqual(result["intent"], "career_guidance")
        self.assertIn("one short sentence", guide)
        self.assertIn("worked example", guide)
        self.assertEqual(data["current_message"], MIXED)
        self.ask("Just listen.", chat_id=result["chat_id"])
        self.assertIn("No advice", self.prompt()[1])

    def test_retrieval(self):
        memory.save(self.user, self.notes)
        thread = self.ask("I got rejected again")
        self.assertTrue(thread["memory_used"])
        self.ask("Explain Django authentication", chat_id=thread["chat_id"])
        data, guide = self.prompt()
        self.assertFalse(data["selected_notes"] or data["prior_excerpts"])
        self.assertNotIn("Accenture", str(data))
        self.assertFalse(self.ask("I got rejected again", use_memory=False)["memory_used"])

    def test_long(self):
        msg = "My placement history. " + "I studied Python. " * 1300 + "Last event: rejected yesterday."
        thread = self.ask(msg)
        self.assertEqual(self.prompt()[0]["current_message"], msg)
        self.ask("I got rejected again", chat_id=thread["chat_id"])
        self.assertLess(len(str(self.prompt()[0])), 1500)
        self.assertIn("rejected yesterday", str(self.prompt()[0]))
        self.assertEqual(self.post("/chat/", message="x"*32001).status_code, 413)
        self.assertEqual(self.post("/chat/", message="🙂"*17000).status_code, 413)
        self.assertEqual(ChatMessage.objects.count(), 2)
        self.assertFalse(PersonalNote.objects.exists())

    def test_crisis(self):
        for text in CASES["crisis_support"]:
            result = self.ask(text, mode="listen")
            self.assertIn("emergency", result["response"])
        self.generator.assert_not_called()

    def test_clear_history(self):
        memory.save(self.user, self.notes)
        Chat.objects.create(user=self.other, title="Other")
        self.ask("Hi")
        self.assertEqual(self.post("/history/clear/").status_code, 400)
        self.post("/history/clear/", confirm=True)
        self.assertEqual(Chat.objects.get().user, self.other)
        self.assertFalse(ChatMessage.objects.exists())
        self.assertEqual(memory.read(self.user), self.notes)

    def test_browser_and_csrf(self):
        self.assertEqual(Client().get("/memory/").status_code, 302)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        page = client.get("/home/")
        self.assertContains(page, "Guided reflection")
        self.assertIn("csrftoken", client.cookies)
        self.assertEqual(client.delete("/memory/").status_code, 403)

    def test_duplicate_reply_retries_once(self):
        from types import SimpleNamespace
        self.generator.side_effect = [SimpleNamespace(text=s) for s in ("Same", "Same", "Different")]
        chat = self.ask("I got rejected again")
        result = self.ask("Another placement rejection", chat_id=chat["chat_id"])
        self.assertEqual(result["response"], "Different")
        self.assertEqual(self.generator.call_count, 3)

    def test_greeting_does_not_replay_personal_events(self):
        chat = self.ask("I got rejected by Accenture")
        self.ask("Hi", chat_id=chat["chat_id"])
        self.assertEqual(self.prompt()[0]["prior_excerpts"], [])

    def test_note_key_mismatch(self):
        from django.test import override_settings
        memory.save(self.user, self.notes)
        with override_settings(MEMORY_KEY="different" * 10):
            self.assertEqual(self.client.get("/memory/").status_code, 503)
            self.assertEqual(self.post("/chat/", message="I got rejected again").status_code, 503)
        self.generator.assert_not_called()
