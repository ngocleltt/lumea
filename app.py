import json
import gradio as gr

from agents.coordinator import CoordinatorAgent


CSS = """
.gradio-container {
    max-width: 1000px !important;
    margin: auto !important;
}

#brand {
    text-align: center;
    padding: 28px 16px;
}

#brand h1 {
    font-size: 42px;
    letter-spacing: 8px;
    color: #7955AA;
    margin-bottom: 4px;
}

#brand p {
    font-size: 16px;
    color: #7955AA;
}

#footer {
    text-align: center;
    opacity: 0.8;
    padding: 16px;
}
"""


def respond(question, ocr_text, history, agent):

    if not question.strip():
        return history, "", ocr_text, "", "", agent

    if agent is None:
        agent = CoordinatorAgent()

    history = list(history or [])

    history.append({
        "role": "user",
        "content": question
    })

    try:
        answer = agent.process(
            question=question,
            ocr_text=ocr_text or ""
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

        history.append({
            "role": "assistant",
            "content": answer
        })

        return (
            history,
            question,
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

    return history, "", "", trace, memory, agent


def reset_session():
    return [], "", "", "", "", None


with gr.Blocks(title="LUMÉA") as demo:

    agent_state = gr.State(value=None)

    gr.Markdown(
        """
# L U M É A
*Perception beyond vision*
        """,
        elem_id="brand"
    )

    gr.Markdown(
        """
## Ваш интеллектуальный помощник

Мультиагентный ассистент для людей
с нарушениями зрения.
        """
    )

    ocr_input = gr.Textbox(
        label="Исходные данные OCR",
        placeholder=(
            "Кабинет 204. "
            "Часы работы: 10:00–16:00"
        ),
        lines=3,
        info=(
            "Введите распознанный текст. "
            "Для уточняющего вопроса "
            "оставьте это поле пустым."
        )
    )

    chatbot = gr.Chatbot(
        label="Диалог с LUMÉA",
        height=360
    )

    with gr.Row():

        question_input = gr.Textbox(
            label="Ваш вопрос",
            placeholder="Какой номер кабинета?",
            scale=5
        )

        send_button = gr.Button(
            "Отправить",
            variant="primary",
            scale=1
        )

    reset_button = gr.Button(
        "Начать новый сеанс"
    )

    with gr.Accordion(
        "Журнал взаимодействия агентов",
        open=False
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

    gr.Markdown(
        "LUMÉA · Intelligent Multi-Agent Assistant",
        elem_id="footer"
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