
import json
import gradio as gr

from pathlib import Path
from agents.coordinator import CoordinatorAgent


BASE_DIR = Path(__file__).resolve().parent

CSS = (BASE_DIR / "assets" / "styles.css").read_text(
    encoding="utf-8"
)

GREETING = (
    "Здравствуйте! Я LUMÉA — ваш интеллектуальный "
    "помощник. Загрузите изображение, сделайте фотографию "
    "или предоставьте текст и задайте вопрос."
)


def initial_history():
    return [
        {
            "role": "assistant",
            "content": GREETING
        }
    ]


def format_memory(agent):
    context = agent.memory.get_context()

    if not context:
        return "Нет данных."

    lines = []

    if context.get("image_path"):
        lines.append("Изображение сохранено в контексте сеанса.")

    if context.get("ocr_text"):
        lines.append("Исходный текст сохранён.")

    if context.get("room_number"):
        lines.append(
            f"Кабинет: {context['room_number']}"
        )

    if context.get("working_hours"):
        hours = context["working_hours"]

        lines.append(
            f"Часы работы: {hours['from']}–{hours['to']}"
        )

    if context.get("visual_result"):
        lines.append(
            "Результат визуального анализа сохранён. "
            "Независимая проверка не выполнена."
        )

    return "\n\n".join(lines) or "Контекст сохранён."


def respond(question, image, ocr_text, history, agent):
    history = list(history or initial_history())

    if not question or not question.strip():
        return (
            history, question, image, ocr_text,
            gr.skip(), gr.skip(), gr.skip(),
            gr.skip(), agent
        )

    if agent is None:
        agent = CoordinatorAgent()

    history.append({
        "role": "user",
        "content": question
    })

    try:
        answer = agent.process(
            question=question,
            ocr_text=ocr_text or "",
            image_path=image
        )

    except Exception as error:
        print(
            f"LUMÉA: {type(error).__name__}",
            flush=True
        )

        answer = (
            "Не удалось обработать запрос. "
            "Пожалуйста, попробуйте ещё раз."
        )

        history.append({
            "role": "assistant",
            "content": answer
        })

        return (
            history,
            question,
            image,
            ocr_text,
            json.dumps(
                agent.trace,
                ensure_ascii=False,
                indent=2
            ),
            json.dumps(
                agent.memory.get_context(),
                ensure_ascii=False,
                indent=2
            ),
            format_memory(agent),
            answer,
            agent
        )

    history.append({
        "role": "assistant",
        "content": answer
    })

    trace = json.dumps(
        agent.trace,
        ensure_ascii=False,
        indent=2
    )

    memory = json.dumps(
        agent.memory.get_context(),
        ensure_ascii=False,
        indent=2
    )

    return (
        history,
        "",
        None,
        "",
        trace,
        memory,
        format_memory(agent),
        answer,
        agent
    )


def reset_session():
    return (
        initial_history(),
        "",
        None,
        "",
        "",
        "",
        "Нет данных.",
        GREETING,
        None
    )


SPEAK_JS = """
(text) => {
    if (!text || !window.speechSynthesis) {
        return;
    }

    window.speechSynthesis.cancel();

    const cleanText = text.replace(/[*#_`]/g, "");

    const utterance = new SpeechSynthesisUtterance(
        cleanText
    );

    utterance.lang = "ru-RU";
    utterance.rate = 0.9;

    const voices = window.speechSynthesis.getVoices();

    const russianVoice = voices.find(
        voice => voice.lang.toLowerCase().startsWith("ru")
    );

    if (russianVoice) {
        utterance.voice = russianVoice;
    }

    window.speechSynthesis.speak(utterance);
}
"""


with gr.Blocks(title="LUMÉA") as demo:
    agent_state = gr.State(value=None)

    last_answer = gr.Textbox(
        value=GREETING,
        visible=False
    )

    gr.HTML(
        """
        <header class="brand-header">
            <h1>L U M É A</h1>
            <p>Perception beyond vision</p>
        </header>
        """
    )

    with gr.Row(elem_id="workspace"):
        with gr.Column(
            scale=1,
            min_width=300,
            elem_classes=["panel", "input-panel"]
        ):
            gr.Markdown("## Исходные данные")

            gr.Markdown(
                "Добавьте изображение или текст "
                "для анализа."
            )

            with gr.Tabs():
                with gr.Tab("Изображение"):
                    image_input = gr.Image(
                        label="Изображение для анализа",
                        sources=["upload", "webcam"],
                        type="filepath",
                        height=260
                    )

                    gr.Markdown(
                        "Загрузите файл или сделайте "
                        "фотографию с помощью камеры."
                    )

                with gr.Tab("Текст"):
                    ocr_input = gr.Textbox(
                        label="Распознанный текст (OCR)",
                        placeholder=(
                            "Кабинет 204. "
                            "Часы работы: 10:00–16:00"
                        ),
                        lines=7
                    )

            gr.Markdown(
                "Для уточняющего вопроса не нужно "
                "повторно добавлять исходные данные.",
                elem_classes=["helper-text"]
            )

            gr.Markdown(
                "### Память сеанса",
                elem_classes=["memory-heading"]
            )

            memory_summary = gr.Markdown(
                "Нет данных.",
                elem_id="memory-card"
            )

            reset_button = gr.Button(
                "Начать новый сеанс",
                elem_id="reset-button"
            )

        with gr.Column(
            scale=2,
            min_width=340,
            elem_classes=["panel", "chat-panel"]
        ):
            gr.HTML(
                """
                <div class="assistant-header">
                    <div class="assistant-icon">✦</div>
                    <div>
                        <h2>Ваш помощник</h2>
                        <p>Диалог с LUMÉA</p>
                    </div>
                </div>
                """
            )

            chatbot = gr.Chatbot(
                value=initial_history(),
                label="Диалог с LUMÉA",
                show_label=False,
                height=420,
                elem_id="chatbot"
            )

            with gr.Row():
                speak_button = gr.Button(
                    "🔊 Озвучить ответ",
                    elem_classes=["voice-button"]
                )

                stop_button = gr.Button(
                    "Остановить озвучивание",
                    elem_classes=["voice-button"]
                )

            with gr.Row(elem_id="question-row"):
                question_input = gr.Textbox(
                    label="Ваш вопрос",
                    placeholder="Задайте ваш вопрос",
                    lines=1,
                    scale=5
                )

                send_button = gr.Button(
                    "Отправить",
                    variant="primary",
                    scale=2,
                    elem_id="send-button"
                )

            gr.Markdown(
                "LUMÉA может ошибаться при анализе "
                "изображений и не определяет "
                "безопасность маршрута.",
                elem_id="safety-notice"
            )

    with gr.Accordion(
        "Журнал взаимодействия агентов",
        open=False,
        elem_id="agent-journal"
    ):
        trace_output = gr.Code(
            label="Обмен сообщениями",
            language="json",
            interactive=False
        )

        memory_output = gr.Code(
            label="Память сеанса",
            language="json",
            interactive=False
        )

    gr.HTML(
        """
        <footer class="footer">
            LUMÉA · Intelligent Multi-Agent Assistant
        </footer>
        """
    )

    inputs = [
        question_input,
        image_input,
        ocr_input,
        chatbot,
        agent_state
    ]

    outputs = [
        chatbot,
        question_input,
        image_input,
        ocr_input,
        trace_output,
        memory_output,
        memory_summary,
        last_answer,
        agent_state
    ]

    send_button.click(
        fn=respond,
        inputs=inputs,
        outputs=outputs
    )

    question_input.submit(
        fn=respond,
        inputs=inputs,
        outputs=outputs
    )

    reset_button.click(
        fn=reset_session,
        inputs=None,
        outputs=outputs
    )

    speak_button.click(
        fn=None,
        inputs=[last_answer],
        outputs=None,
        js=SPEAK_JS
    )

    stop_button.click(
        fn=None,
        inputs=None,
        outputs=None,
        js="() => window.speechSynthesis?.cancel()"
    )


if __name__ == "__main__":
    demo.launch(
        theme=gr.themes.Soft(
            primary_hue="violet",
            secondary_hue="purple",
            neutral_hue="slate"
        ),
        css=CSS,
        inbrowser=True,
        share=False
    )
