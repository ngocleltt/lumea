import json

from llm import ask
from memory import SessionMemory
from agents.analyst import AnalystAgent


class CoordinatorAgent:
    """Агент координации на основе LLM."""

    def __init__(self):
        self.name = "Coordinator"
        self.analyst = AnalystAgent()
        self.memory = SessionMemory()
        self.trace = []

    def choose_task(self, question: str) -> str:
        """Выбор задачи с помощью языковой модели."""

        system = """
Ты агент-координатор системы LUMÉA.
Определи тип запроса пользователя.

Допустимые задачи:
room_number — определение номера кабинета;
working_hours — определение часов работы;
general — общее описание данных.

Верни только одно название задачи.
Не добавляй пояснений.
"""

        prompt = json.dumps({
            "question": question,
            "context": self.memory.get_context()
        }, ensure_ascii=False)

        task = ask(prompt, system).strip().lower()

        if task not in {
            "room_number",
            "working_hours",
            "general"
        }:
            task = "general"

        return task

    def process(
        self,
        question: str,
        ocr_text: str = ""
    ) -> str:
        """Обработка запроса пользователя."""

        self.trace = []

        # Обновление контекста при поступлении новых данных
        if ocr_text.strip():
            self.memory.clear()
            self.memory.remember("ocr_text", ocr_text)

        # Выбор задачи с помощью LLM
        task = self.choose_task(question)

        # Получение данных из памяти
        current_text = self.memory.recall("ocr_text", "")

        # Сообщение агенту Analyst
        message = {
            "sender": self.name,
            "receiver": "Analyst",
            "task": task,
            "ocr_text": current_text
        }

        self.trace.append(message)

        # Получение результата анализа
        result = self.analyst.process(message)
        self.trace.append(result)

        # Выбор следующего действия
        if result["action"] == "ANSWER":

            for key, value in result["facts"].items():
                if value is not None:
                    self.memory.remember(key, value)

            system = """
Ты LUMÉA — ассистент для людей
с нарушениями зрения.

Ответь на вопрос пользователя кратко,
понятно и на русском языке.

Используй только подтверждённые факты.
Не выдумывай отсутствующие сведения.
Не давай указаний о безопасности движения.
"""

            prompt = json.dumps({
                "question": question,
                "facts": result["facts"]
            }, ensure_ascii=False)

            answer = ask(prompt, system)

        elif result["action"] == "CLARIFY":
            answer = (
                "Некоторые символы распознаны неясно. "
                "Пожалуйста, предоставьте более чёткие данные."
            )

        else:
            answer = (
                f"{result['reason']} "
                "Пожалуйста, предоставьте дополнительные данные."
            )

        # Сохранение истории диалога
        self.memory.add_turn(question, answer)

        return answer


if __name__ == "__main__":
    agent = CoordinatorAgent()

    print("LUMÉA | Проверка взаимодействия агентов")
    print("=" * 50)

    question = "Какой номер кабинета?"
    ocr = "Кабинет 204. Часы работы: 10:00–16:00"

    print("Запрос:", question)
    print("Ответ:", agent.process(question, ocr))

    print("\nОбмен сообщениями:")
    print(json.dumps(
        agent.trace,
        ensure_ascii=False,
        indent=2
    ))

    print("\nПамять:")
    print(agent.memory.get_context())

    print("\n" + "=" * 50)

    question = "До скольки он работает?"

    print("Повторный запрос:", question)
    print("Ответ:", agent.process(question))

    print("\nОбмен сообщениями:")
    print(json.dumps(
        agent.trace,
        ensure_ascii=False,
        indent=2
    ))