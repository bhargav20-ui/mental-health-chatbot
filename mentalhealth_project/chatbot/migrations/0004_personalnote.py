from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("chatbot", "0003_chat_title"), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="PersonalNote", fields=[
            ("user", models.OneToOneField(to=settings.AUTH_USER_MODEL, primary_key=True,
                                          serialize=False, on_delete=models.CASCADE)),
            ("ciphertext", models.BinaryField()),
        ]),
    ]
