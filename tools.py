import re


def analyze_ocr(text: str) -> dict:
    """Извлечение фактов из результатов OCR."""

    text = text.strip()

    result = {
        "source": "OCR",
        "raw_text": text,
        "room_number": None,
        "working_hours": None,
        "uncertain": False,
        "empty": not bool(text)
    }

    # Поиск номера кабинета
    room = re.search(
        r"(?:кабинет|каб\.|аудитория|ауд\.|room)"
        r"\s*[:№]?\s*([0-9?]+)",
        text,
        re.IGNORECASE
    )

    if room:
        number = room.group(1)

        if "?" not in number:
            result["room_number"] = number
        else:
            result["uncertain"] = True

    # Поиск часов работы
    hours = re.search(
        r"([01]?\d|2[0-3]):([0-5]\d)"
        r"\s*[-–—]\s*"
        r"([01]?\d|2[0-3]):([0-5]\d)",
        text
    )

    if hours:
        result["working_hours"] = {
            "from": f"{hours.group(1)}:{hours.group(2)}",
            "to": f"{hours.group(3)}:{hours.group(4)}"
        }

    # Проверка неопределённых символов
    if "?" in text or "�" in text:
        result["uncertain"] = True

    return result


if __name__ == "__main__":
    examples = [
        "Кабинет 204. Часы работы: 10:00–16:00",
        "Кабинет 2?4",
        ""
    ]

    for example in examples:
        print("Вход:", repr(example))
        print("Результат:", analyze_ocr(example))
        print("-" * 40)