import json

from pathlib import Path
from vision_llm import ask_vision


class VisionAgent:
    def __init__(self):
        self.name = "Vision"

        self.prompts = {
            "ocr": (
                "Распознай видимый текст на изображении. "
                "Сохрани названия, числа и единицы измерения. "
                "Укажи неразборчивые фрагменты. "
                "Не выдумывай отсутствующий текст."
            ),
            "description": (
                "Опиши изображение для человека "
                "с нарушениями зрения. "
                "Сначала сообщи наиболее важную информацию. "
                "Укажи основные объекты и их расположение. "
                "Не выдумывай отсутствующие детали."
            ),
            "vqa": (
                "Ответь на вопрос пользователя "
                "на основе изображения. "
                "Используй только видимую информацию. "
                "Если ответ определить невозможно, "
                "сообщи об этом."
            )
        }

    def process(self, message: dict) -> dict:
        task = message.get("task", "description")
        question = message.get("question", "")
        image_path = message.get("image_path")

        response = {
            "sender": self.name,
            "receiver": "Coordinator",
            "task": task,
            "action": None,
            "reason": None,
            "facts": {},
            "tool": None,
            "tool_result": None
        }

        if not image_path or not Path(image_path).is_file():
            response["action"] = "REQUEST_IMAGE"
            response["reason"] = "Изображение отсутствует."
            return response

        if task not in self.prompts:
            task = "description"

        response["task"] = task

        prompt = (
            f"{self.prompts[task]}\n"
            f"Вопрос пользователя: {question}\n"
            "Ответь кратко и понятно на русском языке. "
            "Не давай указаний о безопасности движения."
        )

        response["tool"] = "ask_vision"

        try:
            result = ask_vision(image_path, prompt)

        except Exception as error:
            response["action"] = "TOOL_ERROR"
            response["reason"] = (
                "Не удалось выполнить анализ изображения."
            )
            response["tool_result"] = {
                "status": "error",
                "error_type": type(error).__name__
            }
            return response

        response["action"] = "ANALYZE_RESULT"
        response["reason"] = (
            "Результат визуального анализа получен."
        )
        response["facts"] = {
            "visual_result": result,
            "source": "Vision LLM",
            "verified": False
        }
        response["tool_result"] = {
            "status": "success",
            "content": result
        }

        return response


if __name__ == "__main__":
    agent = VisionAgent()

    image_path = (
        Path(__file__).resolve().parent.parent
        / "tests"
        / "sample.jpg"
    )

    message = {
        "sender": "Coordinator",
        "receiver": "Vision",
        "task": "vqa",
        "question": "Что это за продукт и какая у него жирность?",
        "image_path": str(image_path)
    }

    result = agent.process(message)

    print("LUMÉA | Vision Agent")
    print(json.dumps(result, ensure_ascii=False, indent=2))
