from copy import deepcopy


class SessionMemory:
    """Общая память агентов в пределах одного сеанса."""

    def __init__(self):
        self.facts = {}
        self.history = []

    def remember(self, key: str, value):
        """Сохранение важного факта."""
        self.facts[key] = deepcopy(value)

    def recall(self, key: str, default=None):
        """Получение сохранённого факта."""
        return deepcopy(self.facts.get(key, default))

    def get_context(self):
        """Получение текущего контекста."""
        return deepcopy(self.facts)

    def add_turn(self, question: str, answer: str):
        """Сохранение истории диалога."""
        self.history.append({
            "question": question,
            "answer": answer
        })

    def clear(self):
        """Очистка памяти сеанса."""
        self.facts.clear()
        self.history.clear()


if __name__ == "__main__":
    memory = SessionMemory()

    memory.remember("room_number", "204")

    print("Сохранённые факты:", memory.get_context())
    print("Номер кабинета:", memory.recall("room_number"))

    memory.clear()

    print("После очистки:", memory.get_context())