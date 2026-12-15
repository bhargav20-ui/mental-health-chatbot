import base64
import hashlib
import hmac

from cryptography.fernet import Fernet
from django.conf import settings

from .models import PersonalNote


def cipher(user):
    purpose = f"mindmate-memory:v1:{user.pk}".encode()
    key = hmac.new(settings.MEMORY_KEY.encode(), purpose, hashlib.sha256).digest()
    return Fernet(base64.urlsafe_b64encode(key))


def read(user):
    note = PersonalNote.objects.filter(user=user).first()
    return cipher(user).decrypt(bytes(note.ciphertext)).decode() if note else ""


def save(user, text):
    PersonalNote.objects.update_or_create(user=user, defaults={
        "ciphertext": cipher(user).encrypt(text.encode())
    })
