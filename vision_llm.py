
import os
import time
import base64
import mimetypes
import requests

from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("OPENROUTER_API_KEY")

MODEL = os.getenv(
    "OPENROUTER_VISION_MODEL",
    "particle-ai/particle-1:free"
)

URL = "https://openrouter.ai/api/v1/chat/completions"


def ask_vision(image_path, prompt: str) -> str:
    if not API_KEY:
        raise RuntimeError("API-ключ не настроен.")

    path = Path(image_path)

    if not path.is_file():
        raise FileNotFoundError("Изображение не найдено.")

    mime_type = mimetypes.guess_type(path.name)[0]

    if mime_type not in {
        "image/jpeg",
        "image/png",
        "image/webp"
    }:
        raise ValueError(
            "Неподдерживаемый формат изображения."
        )

    image_data = base64.b64encode(
        path.read_bytes()
    ).decode("utf-8")

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": prompt
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": (
                                f"data:{mime_type};base64,"
                                f"{image_data}"
                            )
                        }
                    }
                ]
            }
        ],
        "max_tokens": 2048
    }

    for attempt in range(3):
        response = requests.post(
            URL,
            headers={
                "Authorization": f"Bearer {API_KEY}"
            },
            json=payload,
            timeout=120
        )

        if response.ok:
            break

        if response.status_code not in {
            429, 502, 503, 504
        }:
            break

        if attempt < 2:
            delay = 15 * (2 ** attempt)

            retry_after = response.headers.get(
                "Retry-After"
            )

            if retry_after and retry_after.isdigit():
                delay = max(delay, int(retry_after))

            if delay > 60:
                break

            print(
                f"HTTP {response.status_code}. "
                f"Повтор через {delay} сек.",
                flush=True
            )

            time.sleep(delay)

    if not response.ok:
        raise RuntimeError(
            f"Ошибка Vision API: HTTP {response.status_code}"
        )

    data = response.json()

    if data.get("error"):
        raise RuntimeError("Ошибка визуальной модели.")

    choice = data["choices"][0]
    answer = choice["message"].get("content")

    if not answer or not answer.strip():
        raise RuntimeError("Модель вернула пустой ответ.")

    if choice.get("finish_reason") == "length":
        raise RuntimeError("Ответ модели не завершён.")

    return answer.strip()


if __name__ == "__main__":
    image_path = (
        Path(__file__).parent / "tests" / "sample.jpg"
    )

    print("LUMÉA | Vision Module", flush=True)
    print("Модель:", MODEL, flush=True)

    try:
        answer = ask_vision(
            image_path,
            "Кратко опиши изображение "
            "и распознай основной текст."
        )

        print("Ответ:", answer)

    except (RuntimeError, ValueError, OSError,
            requests.exceptions.RequestException) as error:
        print("Ошибка:", error)
