# 🚀 Quick Start - AI Agent Implementation

## ✨ What's New

Your YakshaAI platform now has an **AI Assistant** powered by Llama! 

### Features:
- 💬 Floating chatbot widget (bottom-right corner)
- 🎭 Answers about Yakshagana art form
- 📖 Guides users on platform usage
- 🤖 Runs locally (free, private, fast)

---

## ⚡ Quick Setup (5 minutes)

### Step 1: Install Ollama (2 min)
Download and install from **https://ollama.ai**

### Step 2: Download Llama Model
Open a terminal and run:
```bash
ollama pull llama2
```

Or use a faster model:
```bash
ollama pull mistral
```

### Step 3: Start Ollama
```bash
ollama serve
```
Leave this running in a terminal.

### Step 4: Restart Your Servers

You already have the backend and frontend code! Just restart them:

**Terminal 1 (Ollama):**
```bash
ollama serve
```

**Terminal 2 (Backend - Backend already running):**
```bash
# If not running, start it:
cd backend
python -X utf8 -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 3 (Frontend - Frontend already running):**
```bash
# If not running, start it:
cd frontend
npm run dev
```

---

## 🎯 Try It Out

1. Open http://localhost:5173
2. Click the **💬** button (bottom-right corner)
3. Ask a question!

### Try these:
- "What is Yakshagana?"
- "How do I book an artist?"
- "Tell me about Badagu Tittu"
- "What roles are there in Yakshagana?"

---

## 📋 Files Added/Modified

### Backend
```
✅ app/services/ai_service.py          (NEW - AI service logic)
✅ app/routers/ai.py                   (NEW - API endpoints)
✅ app/main.py                         (MODIFIED - added AI router)
✅ app/services/__init__.py            (NEW - package marker)
```

### Frontend
```
✅ src/components/ChatbotWidget.jsx    (NEW - chat widget)
✅ src/components/ChatbotWidget.css    (NEW - widget styles)
✅ src/App.jsx                         (MODIFIED - added widget)
```

### Documentation
```
✅ AI_AGENT_SETUP.md                   (Detailed setup guide)
✅ QUICK_START.md                      (This file)
```

---

## 🔧 API Endpoints

Your backend now has these new endpoints:

- `POST /ai/chat` - Send a message, get AI response
- `GET /ai/health` - Check if AI is working
- `POST /ai/suggestions` - Get helpful suggestions

Test in API Docs: http://127.0.0.1:8000/docs

---

## ❓ Troubleshooting

### Widget not showing?
- Check browser console (F12)
- Make sure backend is running
- Clear browser cache

### "AI service unavailable"?
- Run `ollama serve` in a terminal
- Download model: `ollama pull llama2`

### Slow responses?
- Use faster model: `ollama pull mistral`
- Or: `ollama pull neural-chat`

---

## 📚 More Info

See **AI_AGENT_SETUP.md** for:
- Detailed configuration
- Customizing the AI personality
- Performance optimization
- Advanced usage

---

## 🎉 Ready?

1. Install Ollama: https://ollama.ai
2. Run: `ollama serve`
3. Run: `ollama pull llama2`
4. Refresh your browser
5. Click 💬 and start chatting!

**Enjoy your AI-powered Yakshagana platform!** 🎭✨
