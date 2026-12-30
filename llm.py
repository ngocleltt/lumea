import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL = os.getenv(
    "OPENROUTER_MODEL",
    "nvidia/nemotron-3.5-super-vl:free"
)

URL = "https://openrouter.ai/api/v1/chat/completions"


def ask(prompt: str, system: str = "") -> str:
    """Отправляет запрос к языковой модели."""

    if not API_KEY:
        raise RuntimeError("API-ключ не настроен.")

    messages = []

    if system:
        messages.append({
            "role": "system",
            "content": system
        })

    messages.append({
        "role": "user",
        "content": prompt
    })

    response = requests.post(
        URL,
        headers={
            "Authorization": f"Bearer {API_KEY}"
        },
        json={
            "model": MODEL,
            "messages": messages
        },
        timeout=120
    )

    if not response.ok:
        raise RuntimeError(
            f"Ошибка OpenRouter: HTTP {response.status_code}\n"
            f"Подробности: {response.text}\n"
            f"Retry-After: {response.headers.get('Retry-After', 'N/A')}"
        )

    data = response.json()

    if data.get("error"):
        raise RuntimeError("Ошибка языковой модели.")

    answer = data["choices"][0]["message"].get("content")

    if not answer or not answer.strip():
        raise RuntimeError("Модель вернула пустой ответ.")

    return answer.strip()


if __name__ == "__main__":
    print("LUMÉA | Проверка подключения")
    print(f"Модель: {MODEL}")

    answer = ask(
        prompt="Представься одним коротким предложением.",
        system="Ты LUMÉA, интеллектуальный ассистент "
               "для людей с нарушениями зрения."
    )

    print(f"Ответ: {answer}")