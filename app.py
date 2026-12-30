
import json
from pathlib import Path

import gradio as gr

from agents.coordinator import CoordinatorAgent

BASE_DIR = Path(__file__).resolve().parent
CSS = (BASE_DIR / "assets" / "styles.css").read_text(
    encoding="utf-8"
)

WELCOME_MESSAGE = (
    "Здравствуйте! Я LUMÉA. "
    "Предоставьте распознанный текст и задайте вопрос. "
    "Я помогу вам разобраться в полученной информации."
)


def initial_history():
    return [
        {
            "role": "assistant",
            "content": WELCOME_MESSAGE
        }
    ]


def memory_summary(agent):
    facts = agent.memory.get_context()
    room = facts.get("room_number")
    hours = facts.get("working_hours")

    lines = []

    if room:
        lines.append(f"**Кабинет:** {room}")

    if hours:
        lines.append(
            f"**Часы работы:** "
            f"{hours['from']}–{hours['to']}"
        )

    return "\n\n".join(lines) or "Нет подтверждённых данных."


def respond(question, ocr_text, history, agent):
    question = (question or "").strip()
    ocr_text = (ocr_text or "").strip()
    history = list(history or initial_history())

    if not question:
        return (
            history, "", ocr_text,
            gr.skip(), gr.skip(),
            gr.skip(), agent
        )

    if agent is None:
        agent = CoordinatorAgent()

    history.append({
        "role": "user",
        "content": question
    })

    failed = False

    try:
        answer = agent.process(
            question=question,
            ocr_text=ocr_text
        )

    except Exception as error:
        print(
            f"[LUMÉA] {type(error).__name__}",
            flush=True
        )

        answer = (
            "Не удалось обработать запрос. "
            "Пожалуйста, попробуйте ещё раз."
        )

        failed = True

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
        question if failed else "",
        ocr_text if failed else "",
        trace,
        memory,
        memory_summary(agent),
        agent
    )


def reset_session():
    return (
        initial_history(),
        "",
        "",
        "[]",
        "{}",
        "Нет подтверждённых данных.",
        None
    )


with gr.Blocks(title="LUMÉA") as demo:

    agent_state = gr.State(value=None)

    gr.HTML(
        """
        <header class="lumea-header">
            <div class="brand-identity">
                <div class="brand-symbol" aria-hidden="true">
                    <svg viewBox="0 0 48 48">
                        <path d="M24 4 Q24 24 44 24
                                 Q24 24 24 44
                                 Q24 24 4 24
                                 Q24 24 24 4Z"
                              fill="currentColor"/>
                    </svg>
                </div>
                <div>
                    <h1>LUMÉA</h1>
                    <p>Perception beyond vision</p>
                </div>
            </div>
            <span class="header-caption">
                Интеллектуальный ассистент
            </span>
        </header>
        """,
        elem_id="brand"
    )

    with gr.Row(elem_id="workspace"):

        with gr.Column(
            scale=1,
            min_width=280,
            elem_id="sidebar"
        ):

            gr.Markdown(
                "## Исходные данные",
                elem_classes=["section-heading"]
            )

            gr.Markdown(
                "Добавьте текст, полученный в результате "
                "оптического распознавания.",
                elem_classes=["muted-text"]
            )

            ocr_input = gr.Textbox(
                label="Распознанный текст (OCR)",
                placeholder="Введите текст",
                lines=6,
                elem_id="ocr-input"
            )

            gr.Markdown(
                "Для уточняющего вопроса оставьте "
                "поле пустым.",
                elem_classes=["muted-text"]
            )

            with gr.Group(elem_id="memory-card"):

                gr.Markdown("### Память сеанса")

                memory_preview = gr.Markdown(
                    "Нет подтверждённых данных.",
                    elem_id="memory-preview"
                )

            reset_button = gr.Button(
                "Начать новый сеанс",
                variant="secondary",
                elem_id="reset-button"
            )

        with gr.Column(
            scale=2,
            min_width=320,
            elem_id="chat-panel"
        ):

            gr.HTML(
                """
                <div class="assistant-header">
                    <div class="assistant-avatar"
                         aria-hidden="true">✦</div>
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
                height=410,
                elem_id="lumea-chat"
            )

            with gr.Row(elem_id="question-row"):

                question_input = gr.Textbox(
                    label="Ваш вопрос",
                    placeholder="Задайте ваш вопрос",
                    lines=1,
                    scale=4,
                    elem_id="question-input"
                )

                send_button = gr.Button(
                    "Отправить",
                    variant="primary",
                    scale=1,
                    elem_id="send-button"
                )

            gr.Markdown(
                "LUMÉA использует предоставленные данные "
                "и не определяет безопасность маршрута.",
                elem_id="assistant-notice"
            )

    with gr.Accordion(
        "Журнал взаимодействия агентов",
        open=False,
        elem_id="agent-journal"
    ):

        with gr.Row():

            trace_output = gr.Code(
                value="[]",
                label="Обмен сообщениями",
                language="json",
                interactive=False
            )

            memory_output = gr.Code(
                value="{}",
                label="Память сеанса",
                language="json",
                interactive=False
            )

    gr.HTML(
        """
        <div class="lumea-footer">
            <span>LUMÉA</span>
            <span>Intelligent Multi-Agent Assistant</span>
        </div>
        """,
        elem_id="footer"
    )

    inputs = [
        question_input,
        ocr_input,
        chatbot,
        agent_state
    ]

    outputs = [
        chatbot,
        question_input,
        ocr_input,
        trace_output,
        memory_output,
        memory_preview,
        agent_state
    ]

    send_button.click(
        fn=respond,
        inputs=inputs,
        outputs=outputs,
        show_progress="full"
    )

    question_input.submit(
        fn=respond,
        inputs=inputs,
        outputs=outputs,
        show_progress="full"
    )

    reset_button.click(
        fn=reset_session,
        inputs=None,
        outputs=outputs
    )


if __name__ == "__main__":

    demo.launch(
        theme=gr.themes.Soft(
            primary_hue="violet",
            secondary_hue="purple",
            neutral_hue="slate",
            font=["Arial", "sans-serif"]
        ),
        css=CSS,
        inbrowser=True,
        share=False
    )
