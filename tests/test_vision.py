import os
import base64
import requests

from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("OPENROUTER_API_KEY")

MODEL = os.getenv(
    "OPENROUTER_VISION_MODEL",
    "google/gemma-4-26b-a4b-it:free"
)

IMAGE_PATH = BASE_DIR / "tests" / "sample.jpg"

if not API_KEY:
    raise RuntimeError("API-ключ не настроен.")

image_data = base64.b64encode(
    IMAGE_PATH.read_bytes()
).decode("utf-8")

response = requests.post(
    "https://openrouter.ai/api/v1/chat/completions",
    headers={
        "Authorization": f"Bearer {API_KEY}"
    },
    json={
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            "Определи, какой предмет изображён. "
                            "Распознай название продукта, бренд и жирность. "
                            "Ответь кратко на русском языке, не более трёх предложений. "
                            "Не выдумывай информацию, которой нет на изображении."
                        )
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": (
                                "data:image/jpeg;base64,"
                                + image_data
                            )
                        }
                    }
                ]
            }
        ],
        "max_tokens": 2048
    },
    timeout=120
)

print("LUMÉA | Vision Model Test")
print("Модель:", MODEL)
print("HTTP:", response.status_code)

if response.ok:
    data = response.json()
    answer = data["choices"][0]["message"].get("content")
    print("Ответ:", answer)
    print("Finish reason:", data["choices"][0].get("finish_reason"))
else:
    error = response.json().get("error", {})
    metadata = error.get("metadata") or {}

    print("Ошибка:", error.get("message"))
    print("Код:", error.get("code"))
    print("Провайдер:", metadata.get("provider_name"))
    print("Подробности:", metadata.get("raw"))
    print("Retry-After:", response.headers.get("Retry-After"))
