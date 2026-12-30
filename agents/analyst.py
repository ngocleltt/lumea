from tools import analyze_ocr


class AnalystAgent:
    """Агент анализа и проверки данных."""

    def __init__(self):
        self.name = "Analyst"

    def process(self, message: dict) -> dict:
        """Обработка сообщения от координатора."""

        task = message.get("task", "general")
        ocr_text = message.get("ocr_text", "")

        # Вызов инструмента
        result = analyze_ocr(ocr_text)

        facts = {
            "room_number": result["room_number"],
            "working_hours": result["working_hours"]
        }

        # Самостоятельный выбор действия
        if result["empty"]:
            action = "REQUEST_DATA"
            reason = "Данные OCR отсутствуют."

        elif result["uncertain"]:
            action = "CLARIFY"
            reason = "Обнаружены неопределённые символы."

        elif task == "room_number" and not facts["room_number"]:
            action = "REQUEST_DATA"
            reason = "Номер кабинета не найден."

        elif task == "working_hours" and not facts["working_hours"]:
            action = "REQUEST_DATA"
            reason = "Часы работы не найдены."

        elif not any(facts.values()):
            action = "REQUEST_DATA"
            reason = "Не удалось извлечь необходимые факты."

        else:
            action = "ANSWER"
            reason = "Необходимые данные найдены."

        # Сообщение второму агенту
        return {
            "sender": self.name,
            "receiver": "Coordinator",
            "action": action,
            "reason": reason,
            "facts": facts,
            "tool": "analyze_ocr",
            "tool_result": result
        }


if __name__ == "__main__":
    agent = AnalystAgent()

    examples = [
        "Кабинет 204. Часы работы: 10:00–16:00",
        "Кабинет 2?4",
        ""
    ]

    for text in examples:
        message = {
            "sender": "Coordinator",
            "receiver": "Analyst",
            "task": "room_number",
            "ocr_text": text
        }

        response = agent.process(message)

        print("Вход:", repr(text))
        print("Действие:", response["action"])
        print("Причина:", response["reason"])
        print("Факты:", response["facts"])
        print("-" * 40)