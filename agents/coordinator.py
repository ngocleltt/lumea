
import json

from llm import ask
from memory import SessionMemory
from agents.analyst import AnalystAgent
from agents.vision import VisionAgent


class CoordinatorAgent:
    def __init__(self):
        self.name = "Coordinator"
        self.analyst = AnalystAgent()
        self.vision = VisionAgent()
        self.memory = SessionMemory()
        self.trace = []

    def choose_task(self, question: str) -> str:
        context = self.memory.get_context()

        system = """
Ты агент-координатор системы LUMÉA.

Определи тип задачи пользователя.

Если доступно изображение:
ocr — распознавание текста;
description — описание изображения;
vqa — ответ на конкретный вопрос об изображении.

Если доступен только текст:
room_number — определение номера кабинета;
working_hours — определение часов работы;
general — общее описание текстовых данных.

Если пользователь задаёт уточняющий вопрос
об изображении, выбери vqa.

Верни только одно название задачи.
Не добавляй пояснений.
"""

        prompt = json.dumps(
            {
                "question": question,
                "image_available": bool(
                    context.get("image_path")
                ),
                "text_available": bool(
                    context.get("ocr_text")
                ),
                "context": {
                    key: value
                    for key, value in context.items()
                    if key != "image_path"
                }
            },
            ensure_ascii=False
        )

        task = ask(prompt, system).strip().lower()

        visual_tasks = {"ocr", "description", "vqa"}

        text_tasks = {
            "room_number",
            "working_hours",
            "general"
        }

        if context.get("image_path"):
            return task if task in visual_tasks else "vqa"

        if context.get("ocr_text"):
            return task if task in text_tasks else "general"

        if task in visual_tasks:
            return task

        return task if task in text_tasks else "general"

    def process(
        self,
        question: str,
        ocr_text: str = "",
        image_path=None
    ) -> str:
        self.trace = []

        if image_path:
            self.memory.clear()
            self.memory.remember(
                "image_path",
                str(image_path)
            )

        elif ocr_text.strip():
            self.memory.clear()
            self.memory.remember("ocr_text", ocr_text)

        task = self.choose_task(question)

        if task in {"ocr", "description", "vqa"}:
            answer = self.process_vision(question, task)
        else:
            answer = self.process_text(question, task)

        self.memory.add_turn(question, answer)

        return answer

    def process_vision(
        self,
        question: str,
        task: str
    ) -> str:
        message = {
            "sender": self.name,
            "receiver": "Vision",
            "task": task,
            "question": question,
            "image_path": self.memory.recall("image_path")
        }

        self.trace.append(message)

        result = self.vision.process(message)

        self.trace.append(result)

        if result["action"] == "REQUEST_IMAGE":
            return (
                "Пожалуйста, загрузите изображение "
                "или сделайте фотографию."
            )

        if result["action"] == "TOOL_ERROR":
            return (
                "Не удалось проанализировать изображение. "
                "Попробуйте ещё раз или предоставьте текст."
            )

        if result["action"] == "ANALYZE_RESULT":
            visual_result = result["facts"]["visual_result"]

            self.memory.remember(
                "visual_result",
                visual_result
            )

            self.memory.remember(
                "visual_verified",
                False
            )

            if task == "ocr":
                self.memory.remember(
                    "recognized_text",
                    visual_result
                )

            return visual_result

        return "Не удалось обработать изображение."

    def process_text(
        self,
        question: str,
        task: str
    ) -> str:
        current_text = self.memory.recall("ocr_text", "")

        message = {
            "sender": self.name,
            "receiver": "Analyst",
            "task": task,
            "ocr_text": current_text
        }

        self.trace.append(message)

        result = self.analyst.process(message)

        self.trace.append(result)

        if result["action"] == "ANSWER":
            for key, value in result["facts"].items():
                if value is not None:
                    self.memory.remember(key, value)

            system = """
Ты LUMÉA — интеллектуальный ассистент
для людей с нарушениями зрения.

Ответь кратко, понятно и на русском языке.
Используй только предоставленные факты.
Не выдумывай отсутствующие сведения.
Не давай указаний о безопасности движения.
"""

            prompt = json.dumps(
                {
                    "question": question,
                    "facts": result["facts"]
                },
                ensure_ascii=False
            )

            return ask(prompt, system)

        if result["action"] == "CLARIFY":
            return (
                "Некоторые символы распознаны неясно. "
                "Пожалуйста, предоставьте более чёткие данные."
            )

        return (
            f"{result['reason']} "
            "Пожалуйста, предоставьте дополнительные данные."
        )


if __name__ == "__main__":
    from pathlib import Path

    agent = CoordinatorAgent()

    image_path = (
        Path(__file__).resolve().parent.parent
        / "tests"
        / "sample.jpg"
    )

    print("LUMÉA | Multimodal Coordinator", flush=True)
    print("=" * 50)

    question = "Что изображено на фотографии?"

    print("Запрос:", question, flush=True)

    answer = agent.process(
        question=question,
        image_path=str(image_path)
    )

    print("Ответ:", answer)

    print("\nОбмен сообщениями:")
    print(json.dumps(
        agent.trace,
        ensure_ascii=False,
        indent=2
    ))

    print("\n" + "=" * 50)

    question = "Какая у него жирность?"

    print("Повторный запрос:", question, flush=True)

    answer = agent.process(question)

    print("Ответ:", answer)

    print("\nОбмен сообщениями:")
    print(json.dumps(
        agent.trace,
        ensure_ascii=False,
        indent=2
    ))

    print("\nПамять сеанса:")
    print(json.dumps(
        agent.memory.get_context(),
        ensure_ascii=False,
        indent=2
    ))
