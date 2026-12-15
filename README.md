# 🧠 Mental Health AI Chatbot
https://mental-health-chatbot-qk8w.onrender.com/

An AI-powered mental health support chatbot built with **Django** and the **Google Gemini API**. It is a student project and a supportive conversation tool, not a clinical service.
This application provides a safe, supportive, and interactive environment where users can express their thoughts and receive empathetic, human-like responses.

---

## 🌟 Project Overview

This project simulates a real-world conversational AI system similar to ChatGPT but focused specifically on **mental wellness support**.

Users can:

* Create multiple conversations
* Interact with an AI assistant
* Manage and organize chats
* Share conversations with others

The system uses **Large Language Models (LLMs)** to generate responses that are supportive, structured, and natural.

---

## 🚀 Features

### 🧑‍💻 User Features

* 🔐 User Authentication (Login / Signup / Logout)
* 💬 Chat with AI assistant
* 📂 Multiple chat sessions (like ChatGPT)
* ✏️ Rename chats
* 🗑️ Delete chats
* 🔗 Share chat via link
* 🎯 Clean and minimal UI (ChatGPT-inspired)
* ⌨️ Send message using Enter key

---

### 🤖 AI Features

* Empathetic mental health responses
* Human-like conversational tone
* Structured replies (not robotic)
* Safe fallback handling if API fails
* Clean response formatting (no markdown clutter)

---

## 🛠️ Tech Stack

| Layer      | Technology            |
| ---------- | --------------------- |
| Backend    | Django (Python)       |
| Frontend   | HTML, CSS, JavaScript |
| Database   | SQLite (default)      |
| AI API     | Google Gemini API     |
| Deployment | Render                |

---

## 📁 Project Structure

```
mental-health-chatbot/
│
├── mentalhealth_project/        # Main Django project
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│
├── chatbot/                    # Core application
│   ├── models.py
│   ├── views.py
│   ├── admin.py
│
├── templates/                  # Frontend templates
│   ├── home.html
│   ├── login.html
│   ├── signup.html
├── .env
├── manage.py
├── requirements.txt
├── .gitignore
├── README.md
```

---

## ⚙️ Installation Guide

### 1️⃣ Clone Repository

```
git clone https://github.com/bhargav20-ui/mental-health-chatbot.git
cd mental-health-chatbot
```

---

### 2️⃣ Create Virtual Environment

```
python -m venv venv
venv\Scripts\activate   # Windows
```

---

### 3️⃣ Configure environment

Copy `.env.example` to `.env`, then set `DJANGO_SECRET_KEY` and `GEMINI_API_KEY`. Never commit `.env` or a SQLite database.

### 4️⃣ Install Dependencies

```
pip install -r requirements.txt
```

---

### 5️⃣ Apply Migrations

```
python manage.py migrate
```

---

### 6️⃣ Run Server

```
python manage.py runserver
```

Open in browser:

```
http://127.0.0.1:8000/
```

---

## 🌍 Deployment (Render)

### Build Command

```
pip install -r requirements.txt
```

### Start Command

```
cd mentalhealth_project && gunicorn mentalhealth_project.wsgi:application
```

---

## Safety, privacy and limitations

- The chatbot is not a therapist, medical professional, diagnostic tool, or emergency service. It must not be used as a substitute for professional care.
- AI-generated responses can be inaccurate or unsuitable. Users should be encouraged to contact trusted people and qualified professionals when they need support.
- Do not enter highly sensitive personal information. Chat history is stored by the application and must be protected with a persistent, access-controlled database before production use.
- Crisis responses should direct users to locally verified emergency and crisis-support services. The chatbot must never claim that it can monitor or intervene in an emergency.

## 🔐 Security Notes

* Django's secret key and API keys are read from environment variables
* `.env` file is excluded via `.gitignore`
* Never expose API keys in code
* Always use environment variables in production

---

## ⚠️ Limitations

* No real-time streaming responses (currently reload-based)
* Limited conversation memory
* Basic mobile responsiveness
* Free hosting may sleep after inactivity

---

## 🔮 Future Enhancements

* ⚡ Real-time chat (no page reload)
* 🧠 Advanced conversation memory
* 📱 Fully responsive mobile UI
* 🔍 Chat search functionality
* 📊 User analytics dashboard
* 🌐 Multi-language support

---

## 🧠 Learning Outcomes

Through this project, I learned:

* Full-stack web development using Django
* Integrating Large Language Model APIs
* Designing user authentication systems
* Managing chat-based data models
* Building clean UI/UX inspired by real products
* Deploying applications using Render
* Handling API errors and fallbacks

---


## 👨‍💻 Author

**Vinay Venkata Bhargav**

GitHub: https://github.com/bhargav20-ui

---

## ⭐ Support

If you found this project useful:

* ⭐ Star this repository
* 🔗 Share it with others
* 💬 Give feedback

---

## 💬 Final Note

This project is a step towards building intelligent, human-centered AI applications that support mental well-being in a simple, accessible, and meaningful way.
