from unittest.mock import patch
from django.test import TestCase, RequestFactory
from django.contrib.auth.models import User
from . import views
from .models import Chat, ChatMessage


class ChatTests(TestCase):
    def setUp(self):
        self.user = User.objects.create(username="reader")
        self.thread = Chat.objects.create(user=self.user, title="Personal")
        self.factory = RequestFactory()

    def call(self, view, data):
        request = self.factory.post("/", data=data, content_type="application/json")
        request.user = self.user
        return view(request)

    def test_bad_inputs(self):
        for data in ("{", [], {"message": "  "}, {"message": 3}):
            self.assertEqual(self.call(views.chat, data).status_code, 400)
        for view in (views.chat, views.rename_chat, views.delete_chat):
            req = self.factory.get("/")
            req.user = self.user
            self.assertEqual(view(req).status_code, 405)

    @patch.object(views, "model_client")
    def test_other_user(self, client):
        other = Chat.objects.create(user=User.objects.create(username="other"), title="private")
        for view in (views.chat, views.rename_chat, views.delete_chat):
            self.assertEqual(self.call(view, dict(chat_id=other.pk, message="hello", title="x")).status_code, 404)
        other.refresh_from_db()
        self.assertEqual(other.title, "private")
        self.assertEqual(Chat.objects.count(), 2)
        client.assert_not_called()

    @patch.object(views, "model_client", side_effect=RuntimeError("private detail"))
    def test_failure(self, client):
        response = self.call(views.chat, {"message": "hello"})
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"private detail", response.content)
        self.assertFalse(ChatMessage.objects.exists())
        self.assertEqual(Chat.objects.count(), 1)

    @patch.object(views, "model_client")
    def test_recent_history(self, client):
        for i in range(12):
            ChatMessage.objects.create(user=self.user, chat=self.thread, message=f"placement turn-{i:02}", response="ok")
        generate = client.return_value.models.generate_content
        generate.return_value.text = "hello"
        result = self.call(views.chat, dict(chat_id=str(self.thread.pk), message="placement stress"))
        self.assertEqual(result.status_code, 200)
        prompt = generate.call_args.kwargs["contents"]
        self.assertNotIn("turn-01", prompt)
        self.assertLess(prompt.index("turn-02"), prompt.index("turn-11"))
        self.assertEqual(ChatMessage.objects.count(), 13)
