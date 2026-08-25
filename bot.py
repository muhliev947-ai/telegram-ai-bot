import os
import logging

# Чтение системного прокси (если задан)
PROXY_URL = os.getenv("PROXY_URL", "")
if PROXY_URL:
    os.environ["HTTP_PROXY"] = PROXY_URL
    os.environ["HTTPS_PROXY"] = PROXY_URL
    os.environ["http_proxy"] = PROXY_URL
    os.environ["https_proxy"] = PROXY_URL

from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from telegram.request import HTTPXRequest

# Провайдеры и клиенты
from google import genai
from openai import OpenAI

# Настройка логирования
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# ================= TOKEN & KEYS (ENV) =================
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GEMINI_KEY = os.getenv("GEMINI_KEY")
GROQ_KEY = os.getenv("GROQ_KEY")
OPENROUTER_KEY = os.getenv("OPENROUTER_KEY")

# ================= CLIENT INITIALIZATION =================
gemini_client = genai.Client(api_key=GEMINI_KEY) if GEMINI_KEY else None

groq_client = OpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=GROQ_KEY
) if GROQ_KEY else None

openrouter_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_KEY
) if OPENROUTER_KEY else None

# ================= UPDATED MODELS PIPELINE =================
MODELS_PIPELINE = [
    ("gemini", "gemini-3.5-flash"),
    ("gemini", "gemini-3.5-flash-lite"),
    ("groq", "openai/gpt-oss-120b"),
    ("groq", "groq/compound-mini"),
    ("openrouter", "google/gemini-3.7-flash"),
    ("openrouter", "liquid/lfm-2.5-2.6b:free"),
]

# ================= AI RESPONSE GENERATOR =================
def ask_ai(prompt: str) -> str:
    for provider, model_name in MODELS_PIPELINE:
        try:
            logger.info(f"Пробуем {provider} -> {model_name}...")
            
            if provider == "gemini" and gemini_client:
                response = gemini_client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )
                if response and response.text:
                    return response.text

            elif provider == "groq" and groq_client:
                response = groq_client.chat.completions.create(
                    model=model_name,
                    messages=[{"role": "user", "content": prompt}]
                )
                if response.choices and response.choices[0].message.content:
                    return response.choices[0].message.content

            elif provider == "openrouter" and openrouter_client:
                response = openrouter_client.chat.completions.create(
                    model=model_name,
                    messages=[{"role": "user", "content": prompt}]
                )
                if response.choices and response.choices[0].message.content:
                    return response.choices[0].message.content

        except Exception as e:
            logger.warning(f"Сбой модели {model_name}: {e}")
            continue

    return "Все провайдеры временно недоступны. Попробуйте позже."

# ================= TELEGRAM HANDLERS =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Привет! Я бот с фолбэк-системой ИИ. Напиши мне что-нибудь!")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    await update.message.chat.send_action(action="typing")
    
    reply = ask_ai(user_text)
    await update.message.reply_text(reply)

# ================= MAIN RUNNER =================
def main():
    if PROXY_URL:
        request = HTTPXRequest(proxy=PROXY_URL, connect_timeout=15.0, read_timeout=15.0)
        app = Application.builder().token(TELEGRAM_TOKEN).request(request).build()
    else:
        app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Бот успешно запущен!")
    app.run_polling()

if __name__ == "__main__":
    main()
