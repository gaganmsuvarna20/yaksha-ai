# 🤖 YakshaAI - AI Agent Setup Guide

## Overview
YakshaAI now includes an intelligent AI assistant powered by Llama (via Ollama) that:
- ✨ Answers questions about Yakshagana culture and traditions
- 🎯 Guides users on how to use the platform
- 💬 Provides artist recommendations and booking help
- 📱 Works as a floating chatbot widget on the website

## Prerequisites
- Python 3.8+
- Node.js 16+
- Ollama (free, local LLM runtime)

## Setup Instructions

### 1. Install Ollama
Ollama is a free, lightweight runtime for running large language models locally.

**Download:**
- Visit https://ollama.ai
- Download for your OS (Mac, Linux, or Windows)
- Install and run

**Start Ollama:**
```bash
ollama serve
```

This keeps Ollama running in the background on port 11434.

**Pull Llama Model:**
```bash
ollama pull llama2
```

Or choose a lighter model:
```bash
ollama pull mistral
# or
ollama pull neural-chat
```

> **Note:** First run downloads the model (~4-7GB). Subsequent runs are instant.

### 2. Backend Setup

The backend already includes AI service integration. Just ensure dependencies are installed:

```bash
cd backend
pip install -r requirements.txt
```

**Key files added:**
- `app/services/ai_service.py` - AI service handler
- `app/routers/ai.py` - API endpoints for chat

**API Endpoints:**
- `POST /ai/chat` - Send a message and get response
- `GET /ai/health` - Check if AI service is available
- `POST /ai/suggestions` - Get platform usage suggestions

### 3. Frontend Setup

The frontend chatbot widget is already integrated!

**Key files added:**
- `src/components/ChatbotWidget.jsx` - Chat widget component
- `src/components/ChatbotWidget.css` - Widget styling

The widget appears as a floating button in the bottom-right corner of all pages.

### 4. Run the Application

**Terminal 1 - Start Ollama:**
```bash
ollama serve
```

**Terminal 2 - Start Backend:**
```bash
cd backend
python -X utf8 -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 3 - Start Frontend:**
```bash
cd frontend
npm run dev
```

Then open http://localhost:5173 in your browser.

## Using the AI Agent

### Chat Widget
1. Click the **💬** button in the bottom-right corner
2. Type your question or request
3. Get instant responses about Yakshagana or platform usage

### Example Questions

**About Yakshagana:**
- "What is Yakshagana?"
- "What are the different performance styles?"
- "Tell me about Badagu Tittu vs Tenkutittu"
- "What roles exist in Yakshagana?"
- "Who are famous Yakshagana artists?"

**About the Platform:**
- "How do I book an artist?"
- "How can I find artists by specialization?"
- "What information is in artist profiles?"
- "How do reviews work?"
- "Can artists update their availability?"

### API Usage Example

```javascript
// Send a message to the AI
const response = await fetch('http://127.0.0.1:8000/ai/chat', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    message: "What is Yakshagana?",
    conversation_history: [
      { role: "user", content: "Hi" },
      { role: "assistant", content: "Hello! I'm your Yakshagana expert..." }
    ]
  })
});

const data = await response.json();
console.log(data.message);
```

## Troubleshooting

### "AI service is not available"
**Solution:** Make sure Ollama is running
```bash
ollama serve
```

### "Cannot connect to Ollama on localhost:11434"
**Solution:** 
1. Ensure Ollama is installed: https://ollama.ai
2. Run `ollama serve` in a terminal
3. Test: `curl http://localhost:11434/api/tags`

### Model not found error
**Solution:** Download a model
```bash
ollama pull llama2
# or a faster alternative:
ollama pull mistral
ollama pull neural-chat
```

### Slow responses
**Solution:** Use a faster model
```bash
# Llama 2 is more accurate but slower
ollama pull mistral  # Faster, good quality
ollama pull neural-chat  # Even faster for conversations
```

### Widget not appearing
**Solution:** 
1. Check browser console for errors (F12)
2. Verify backend is running
3. Clear browser cache

## Configuration

### Changing the AI Model

Edit `backend/app/services/ai_service.py`:
```python
DEFAULT_MODEL = "mistral"  # Change from "llama2"
```

Available models: `llama2`, `mistral`, `neural-chat`, `orca`

### Adjusting Response Temperature

Edit the temperature in `app/services/ai_service.py` (line ~60):
```python
"temperature": 0.7,  # Range: 0-1 (higher = more creative)
```

### System Prompt Customization

Modify `YAKSHAGANA_SYSTEM_PROMPT` in `app/services/ai_service.py` to adjust:
- AI personality
- Knowledge base
- Response style
- Context information

## Performance Tips

1. **Use lighter models for faster responses:**
   ```bash
   ollama pull mistral
   ```

2. **Run Ollama on GPU (if available):**
   - Ollama auto-detects NVIDIA/AMD GPUs
   - Significantly faster responses

3. **Keep conversations focused:**
   - Shorter chat history = faster responses
   - Widget auto-manages history

## Architecture

```
Frontend (React)
    ↓
ChatbotWidget Component
    ↓ (fetch POST /ai/chat)
Backend (FastAPI)
    ↓
AIService (app/services/ai_service.py)
    ↓ (HTTP requests)
Ollama (Local LLM Runtime)
    ↓ (loads model)
Llama Model
```

## Next Steps

1. ✅ Install & run Ollama
2. ✅ Start all three servers
3. ✅ Click the chat widget and start asking questions!
4. 🎓 Customize the system prompt for your needs
5. 🚀 Deploy to production

## Resources

- **Ollama:** https://ollama.ai
- **Llama Models:** https://ollama.ai/library
- **FastAPI OpenAPI Docs:** http://127.0.0.1:8000/docs (check `/ai/chat` endpoint)
- **Yakshagana Info:** Research classical Indian performing arts

---

**Enjoy your AI-powered Yakshagana platform!** 🎭✨
