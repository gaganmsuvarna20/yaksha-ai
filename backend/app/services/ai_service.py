"""
AI Chat Service using Ollama Llama API
Provides Yakshagana Q&A and web guidance
"""
import logging
import httpx
from typing import Optional

from app.config import settings

logger = logging.getLogger("yakshagai")

# Ollama configuration
OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_MODEL = "mistral"  # switched from "llama2" to use a faster local model

# Gemini cloud fallback configuration
GEMINI_API_URL = settings.GEMINI_API_URL
GEMINI_API_KEY = settings.GEMINI_API_KEY
GEMINI_API_KEY_HEADER = settings.GEMINI_API_KEY_HEADER

YAKSHAGANA_SYSTEM_PROMPT = """You are an expert AI assistant specialized in Yakshagana, a classical Indian art form from coastal Karnataka.

YAKSHAGANA KNOWLEDGE:
- A vibrant form of musical theater combining elaborate costumes, makeup, music, and storytelling
- Two main styles: Badagu Tittu (Badagatittu) and Tenkutittu (Tenkutettu)
- Performed during temple festivals and cultural events
- Key roles: Bhagavata (narrator), Odeyata (primary actor), Veshadhara (supporting actor), musicians
- Traditional characters: Gods, demons, legendary heroes from Hindu epics
- Music features Chande (drum), Maddale (percussion), and vocal performances
- Primarily performed in Karnataka's coastal regions (Udupi, Mangaluru, Kundapur)

About YakshaAI Platform:
- YakshaAI connects clients with professional Yakshagana artists
- Users can browse, book, and review verified artists
- Features include artist profiles, availability calendar, pricing, and recommendations
- Supports artists in showcasing their skills and connecting with event organizers

Your responsibilities:
1. Answer questions about Yakshagana history, styles, roles, and traditions
2. Guide users on how to use the YakshaAI platform
3. Help users find artists and book performances
4. Provide detailed, accurate, and engaging responses
5. Be respectful of the art form and its cultural significance

When a user asks about the platform, guide them:
- To browse artists on the "Artists" page
- To book artists by viewing their profiles
- To check availability on artist calendars
- To read reviews from past events
- To get recommendations based on preferences

When a user asks about Yakshagana:
- Provide historical context and training information
- Explain the different roles and performance styles
- Share interesting facts about famous artists
- Suggest where to watch live performances
- Explain the cultural significance

Keep responses concise but detailed. Be friendly and helpful."""


class AIService:
    """Service for handling AI chat with Ollama"""

    def __init__(self, base_url: str = OLLAMA_BASE_URL, model: str = DEFAULT_MODEL):
        self.base_url = base_url
        self.model = model

    async def check_ollama_health(self) -> bool:
        """Check if Ollama service is running"""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except Exception as e:
            logger.warning(f"Ollama health check failed: {e}")
            return False

    async def chat(self, user_message: str, conversation_history: Optional[list] = None) -> str:
        """
        Send a message to the AI and get a response
        
        Args:
            user_message: The user's question/message
            conversation_history: List of previous messages for context
        
        Returns:
            AI response as a string
        """
        try:
            # Build the messages for the API
            messages = [
                {"role": "system", "content": YAKSHAGANA_SYSTEM_PROMPT}
            ]
            
            # Add conversation history if provided (limit to last 3 for speed)
            if conversation_history:
                # Only include last 3 messages for faster responses
                messages.extend(conversation_history[-6:])
            
            # Add current message
            messages.append({"role": "user", "content": user_message})

            async with httpx.AsyncClient(timeout=120.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json={
                        "model": self.model,
                        "messages": messages,
                        "stream": False,
                        "temperature": 0.7,
                    },
                )
                if response.status_code == 200:
                    data = response.json()
                    return data.get("message", {}).get("content", "I couldn't generate a response.")
                else:
                    error_text = response.text
                    logger.error(f"Ollama API error: {response.status_code} - {error_text}")
                    if GEMINI_API_URL and GEMINI_API_KEY:
                        logger.info("Ollama returned an error; attempting Gemini fallback.")
                        return await self._call_gemini(user_message)
                    if response.status_code == 404 and "model" in error_text and "not found" in error_text:
                        return (
                            "Ollama is running, but the requested model is not installed. "
                            f"Install it with `ollama pull {self.model}` or set GEMINI_API_URL and GEMINI_API_KEY to use a cloud fallback."
                        )
                    return "I'm temporarily unavailable. Please try again later."
        except httpx.ConnectError:
            logger.error("Cannot connect to Ollama. Make sure it's running on localhost:11434")
            # If Ollama not available, try Gemini fallback
            if GEMINI_API_URL and GEMINI_API_KEY:
                logger.info("Ollama unreachable; attempting Gemini fallback.")
                return await self._call_gemini(user_message)
            return (
                "AI service is not available. "
                "Please ensure Ollama is installed and running (`ollama serve`). "
                "Download from https://ollama.ai"
            )
        except Exception as e:
            logger.error(f"AI Service error: {e}")
            # Last-resort Gemini fallback
            if GEMINI_API_URL and GEMINI_API_KEY:
                logger.info("Primary AI service failed; attempting Gemini fallback.")
                return await self._call_gemini(user_message)
            return "An error occurred while processing your request. Please try again."

    async def chat_with_media(
        self,
        user_message: str,
        file_base64: str,
        mime_type: str,
        file_name: str = "uploaded_file",
        conversation_history: Optional[list] = None,
    ) -> str:
        """
        Send a message with an attached image or document to Gemini for analysis.
        Gemini's multimodal API is used directly (Ollama does not support inline media).
        """
        if not (GEMINI_API_URL and GEMINI_API_KEY):
            return (
                "Media analysis requires the Gemini cloud API. "
                "Please set GEMINI_API_URL and GEMINI_API_KEY in your .env file."
            )

        import asyncio
        import re

        # Build URL with API key
        url = GEMINI_API_URL
        if "?" in url:
            url += f"&key={GEMINI_API_KEY}"
        else:
            url += f"?key={GEMINI_API_KEY}"

        headers = {"Content-Type": "application/json"}
        if GEMINI_API_KEY_HEADER and GEMINI_API_KEY_HEADER.lower() == "x-goog-api-key":
            headers[GEMINI_API_KEY_HEADER] = GEMINI_API_KEY

        # Build multimodal payload
        user_parts = [
            {
                "inline_data": {
                    "mime_type": mime_type,
                    "data": file_base64,
                }
            },
            {"text": user_message},
        ]

        payload = {
            "system_instruction": {
                "parts": [{"text": YAKSHAGANA_SYSTEM_PROMPT}]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": user_parts,
                }
            ],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 1024,
            },
        }

        max_retries = 3
        for attempt in range(max_retries):
            try:
                logger.info(
                    f"Gemini media call (attempt {attempt + 1}/{max_retries}), "
                    f"file={file_name}, type={mime_type}"
                )
                async with httpx.AsyncClient(timeout=60.0) as client:
                    resp = await client.post(url, json=payload, headers=headers)
                    logger.info(f"Gemini media response status: {resp.status_code}")

                    if resp.status_code == 200:
                        data = resp.json()
                        if isinstance(data, dict):
                            candidates = data.get("candidates")
                            if isinstance(candidates, list) and candidates:
                                first = candidates[0]
                                if isinstance(first, dict):
                                    content = first.get("content")
                                    if isinstance(content, dict):
                                        parts = content.get("parts")
                                        if isinstance(parts, list) and parts:
                                            first_part = parts[0]
                                            if isinstance(first_part, dict) and "text" in first_part:
                                                return first_part["text"]
                        return resp.text

                    elif resp.status_code == 429:
                        error_body = resp.text
                        logger.warning(f"Gemini 429 rate limit (attempt {attempt + 1}): {error_body}")
                        retry_match = re.search(r"retry.*?(\d+)", error_body, re.IGNORECASE)
                        wait_seconds = int(retry_match.group(1)) if retry_match else (5 * (attempt + 1))
                        wait_seconds = min(wait_seconds, 45)
                        if attempt < max_retries - 1:
                            await asyncio.sleep(wait_seconds)
                            continue
                        return (
                            "The AI service is temporarily unavailable due to API rate limits. "
                            "Please try again in a few minutes."
                        )
                    else:
                        logger.error(f"Gemini media error: {resp.status_code} - {resp.text}")
                        return f"Gemini API error (HTTP {resp.status_code}). Please try again."

            except httpx.TimeoutException:
                logger.error("Gemini media request timed out")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2)
                    continue
                return "Request timed out. The file may be too large. Please try a smaller file."
            except Exception as e:
                logger.error(f"Gemini media error ({type(e).__name__}): {e}", exc_info=True)
                return f"Error analyzing media: {type(e).__name__}: {e}"

        return "AI service is temporarily unavailable. Please try again later."

    async def _call_gemini(self, user_message: str) -> str:
        """Call Google Gemini generateContent API as a fallback."""
        if not (GEMINI_API_URL and GEMINI_API_KEY):
            return "No Gemini fallback configured. Set GEMINI_API_URL and GEMINI_API_KEY in environment."

        import asyncio
        import re

        # Build the request URL — append ?key= for standard Google API auth
        url = GEMINI_API_URL
        if "?" in url:
            url += f"&key={GEMINI_API_KEY}"
        else:
            url += f"?key={GEMINI_API_KEY}"

        headers = {"Content-Type": "application/json"}

        # Also send via header if configured (belt-and-suspenders)
        if GEMINI_API_KEY_HEADER and GEMINI_API_KEY_HEADER.lower() == "x-goog-api-key":
            headers[GEMINI_API_KEY_HEADER] = GEMINI_API_KEY

        # Build Gemini-format payload with system instruction
        payload = {
            "system_instruction": {
                "parts": [{"text": YAKSHAGANA_SYSTEM_PROMPT}]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": user_message}]
                }
            ],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 1024,
            }
        }

        max_retries = 3
        for attempt in range(max_retries):
            try:
                logger.info(f"Calling Gemini API (attempt {attempt + 1}/{max_retries}) at: {GEMINI_API_URL}")
                async with httpx.AsyncClient(timeout=30.0) as client:
                    resp = await client.post(url, json=payload, headers=headers)
                    logger.info(f"Gemini response status: {resp.status_code}")

                    if resp.status_code == 200:
                        data = resp.json()
                        # Parse Google Gemini generateContent response
                        if isinstance(data, dict):
                            candidates = data.get('candidates')
                            if isinstance(candidates, list) and candidates:
                                first = candidates[0]
                                if isinstance(first, dict):
                                    content = first.get('content')
                                    if isinstance(content, dict):
                                        parts = content.get('parts')
                                        if isinstance(parts, list) and parts:
                                            first_part = parts[0]
                                            if isinstance(first_part, dict) and 'text' in first_part:
                                                return first_part['text']
                            # Fallback: try other common fields
                            if 'output' in data and isinstance(data['output'], str):
                                return data['output']
                            if 'message' in data and isinstance(data['message'], str):
                                return data['message']
                        return resp.text

                    elif resp.status_code == 429:
                        error_body = resp.text
                        logger.warning(f"Gemini 429 rate limit (attempt {attempt + 1}): {error_body}")
                        # Extract retry delay from response if available
                        retry_match = re.search(r'retry.*?(\d+)', error_body, re.IGNORECASE)
                        wait_seconds = int(retry_match.group(1)) if retry_match else (5 * (attempt + 1))
                        wait_seconds = min(wait_seconds, 45)  # cap at 45s
                        if attempt < max_retries - 1:
                            logger.info(f"Waiting {wait_seconds}s before retry...")
                            await asyncio.sleep(wait_seconds)
                            continue
                        else:
                            return (
                                "The AI service is temporarily unavailable due to API rate limits. "
                                "Your free-tier Gemini quota may be exhausted for today. "
                                "Please try again in a few minutes, or upgrade your API plan at "
                                "https://ai.google.dev/gemini-api/docs/rate-limits"
                            )
                    else:
                        error_body = resp.text
                        logger.error(f"Gemini API error: {resp.status_code} - {error_body}")
                        return (
                            f"Gemini fallback failed (HTTP {resp.status_code}). "
                            "Please check that your GEMINI_API_KEY is a valid Google AI API key "
                            "(get one at https://aistudio.google.com/app/apikey)."
                        )
            except httpx.ConnectError as e:
                logger.error(f"Gemini connection error: {e}")
                return "Could not connect to Gemini API. Please check your network and GEMINI_API_URL."
            except httpx.TimeoutException as e:
                logger.error(f"Gemini timeout error: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2)
                    continue
                return "Gemini API request timed out. Please try again."
            except Exception as e:
                logger.error(f"Gemini call error ({type(e).__name__}): {e}", exc_info=True)
                return f"Gemini fallback encountered an error: {type(e).__name__}: {e}"

        return "AI service is temporarily unavailable. Please try again later."

    async def stream_chat(self, user_message: str, conversation_history: Optional[list] = None):
        """
        Stream a response from the AI for real-time updates
        
        Yields chunks of the response as they arrive
        """
        try:
            messages = [
                {"role": "system", "content": YAKSHAGANA_SYSTEM_PROMPT}
            ]
            
            if conversation_history:
                messages.extend(conversation_history)
            
            messages.append({"role": "user", "content": user_message})

            async with httpx.AsyncClient(timeout=60.0) as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/api/chat",
                    json={
                        "model": self.model,
                        "messages": messages,
                        "stream": True,
                        "temperature": 0.7,
                    },
                ) as response:
                    if response.status_code == 200:
                        async for chunk in response.aiter_bytes():
                            if chunk:
                                yield chunk.decode("utf-8")
                    else:
                        yield "Error: Could not generate response"
        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield f"Error: {str(e)}"


# Global instance
ai_service = AIService()
