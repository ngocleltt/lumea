import os
import requests

from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")

MODEL = os.getenv(
    "OPENROUTER_MODEL",
    "nvidia/nemotron-3.5-super-vl:free"
)

MODELS = list(dict.fromkeys([
    MODEL,
    "particle-ai/particle-1:free",
    "liquid/lfm-3-1.7b:free",
    "google/gemma-4-26b-a4b-it:free"
]))

URL = "https://openrouter.ai/api/v1/chat/completions"


def ask(prompt: str, system: str = "") -> str:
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

    errors = []

    for model in MODELS:
        print("Запрос к модели:", model, flush=True)

        try:
            response = requests.post(
                URL,
                headers={
                    "Authorization": f"Bearer {API_KEY}"
                },
                json={
                    "model": model,
                    "messages": messages,
                    "max_tokens": 2048
                },
                timeout=60
            )

        except requests.exceptions.RequestException as error:
            errors.append(
                f"{model}: {type(error).__name__}"
            )
            print("Ошибка соединения.", flush=True)
            continue

        if not response.ok:
            status = response.status_code

            errors.append(f"{model}: HTTP {status}")

            print(f"HTTP {status}", flush=True)

            if status in {401, 402, 403}:
                raise RuntimeError(
                    f"Ошибка OpenRouter: HTTP {status}"
                )

            continue

        try:
            data = response.json()

            choice = data["choices"][0]

            answer = choice["message"].get("content")

            finish_reason = choice.get("finish_reason")

        except (ValueError, KeyError, IndexError, TypeError):
            errors.append(
                f"{model}: Некорректный ответ"
            )
            continue

        if not answer or not answer.strip():
            errors.append(f"{model}: Пустой ответ")
            continue

        if finish_reason in {
            "length", "error", "content_filter"
        }:
            errors.append(
                f"{model}: {finish_reason}"
            )
            continue

        print(
            "Используемая модель:",
            data.get("model", model),
            flush=True
        )

        return answer.strip()

    raise RuntimeError(
        "Языковые модели недоступны. "
        + "; ".join(errors)
    )


if __name__ == "__main__":
    print("LUMÉA | Проверка подключения", flush=True)

    try:
        answer = ask(
            prompt="Представься одним коротким предложением.",
            system=(
                "Ты LUMÉA, интеллектуальный ассистент "
                "для людей с нарушениями зрения."
            )
        )

        print("Ответ:", answer)

    except RuntimeError as error:
        print("Ошибка:", error)
