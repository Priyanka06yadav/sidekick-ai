
import gradio as gr
import json

from langchain_core.messages import HumanMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

from sidekick.agent.graph import create_sidekick_agent


# --------------------------------------------------
# 1. Initialize Sidekick
# --------------------------------------------------

THREAD_ID = "sidekick-local-session"

checkpointer_context = SqliteSaver.from_conn_string(
    "sidekick_checkpoints.sqlite"
)

checkpointer = checkpointer_context.__enter__()

sidekick_agent = create_sidekick_agent(checkpointer)

config = {
    "configurable": {
        "thread_id": THREAD_ID
    }
}


# --------------------------------------------------
# 2. Extract agent response
# --------------------------------------------------

def extract_response(result):

    content = result["messages"][-1].content

    if isinstance(content, str):
        return content

    if isinstance(content, list):

        text_parts = []

        for block in content:

            if isinstance(block, dict):
                if block.get("type") == "text":
                    text_parts.append(block.get("text", ""))

            elif isinstance(block, str):
                text_parts.append(block)

        return "\n".join(text_parts)

    return str(content)


# --------------------------------------------------
# 3. Display pending approval information
# --------------------------------------------------

def get_approval_message(result):

    messages = []

    for interrupt in result["__interrupt__"]:

        interrupt_data = interrupt.value

        for action in interrupt_data["action_requests"]:

            message = (
                "### Approval required\n\n"
                f"**Tool:** {action['name']}\n\n"
                "**Arguments:**\n"
                f"```json\n{json.dumps(action['args'], indent=2)}\n```\n\n"
                f"**Reason:** {action['description']}"
            )

            messages.append(message)

    return "\n\n---\n\n".join(messages)


def get_pending_count(result):

    return sum(
        len(interrupt.value["action_requests"])
        for interrupt in result["__interrupt__"]
    )


# --------------------------------------------------
# 4. Handle normal user messages
# --------------------------------------------------

def submit_message(message, history, pending_count):

    history = list(history or [])

    if not message or not message.strip():

        return (
            history,
            "",
            pending_count,
            gr.update(visible=bool(pending_count)),
            gr.update(visible=bool(pending_count))
        )

    if pending_count:

        history.append({
            "role": "assistant",
            "content": "Please approve or reject the pending action first."
        })

        return (
            history,
            "",
            pending_count,
            gr.update(visible=True),
            gr.update(visible=True)
        )

    try:

        # Clear todos left over from the previous request.
        current_state = sidekick_agent.get_state(config)

        if current_state.values.get("todos"):

            sidekick_agent.update_state(
                config,
                {"todos": []}
            )

        # Send the user's message to Sidekick.
        result = sidekick_agent.invoke(
            {
                "messages": [
                    HumanMessage(content=message)
                ]
            },
            config=config
        )

        history.append({
            "role": "user",
            "content": message
        })

        # Check whether human approval is required.
        if result.get("__interrupt__"):

            pending_count = get_pending_count(result)

            history.append({
                "role": "assistant",
                "content": get_approval_message(result)
            })

            return (
                history,
                "",
                pending_count,
                gr.update(visible=True),
                gr.update(visible=True)
            )

        # Normal response.
        history.append({
            "role": "assistant",
            "content": extract_response(result)
        })

        return (
            history,
            "",
            0,
            gr.update(visible=False),
            gr.update(visible=False)
        )

    except Exception as error:

        print("MESSAGE ERROR:", repr(error))

        history.append({
            "role": "assistant",
            "content": f"An error occurred: {error}"
        })

        return (
            history,
            "",
            0,
            gr.update(visible=False),
            gr.update(visible=False)
        )


# --------------------------------------------------
# 5. Handle approval or rejection
# --------------------------------------------------

def handle_decision(decision, history, pending_count):

    history = list(history or [])

    print("\n===== APPROVAL DEBUG =====")
    print("Button clicked:", decision)
    print("Pending actions:", pending_count)

    if not pending_count:

        return (
            history,
            0,
            gr.update(visible=False),
            gr.update(visible=False)
        )

    # Create one decision for every pending action.
    decisions = []

    for _ in range(pending_count):

        if decision == "approve":

            decisions.append({
                "type": "approve"
            })

        else:

            decisions.append({
                "type": "reject",
                "message": (
                    "The user rejected this action. "
                    "Do not retry it."
                )
            })

    print("Decisions sent to LangGraph:", decisions)

    try:

        # Resume the interrupted agent.
        result = sidekick_agent.invoke(
            Command(
                resume={
                    "decisions": decisions
                }
            ),
            config=config
        )

        print(
            "Interrupt returned:",
            bool(result.get("__interrupt__"))
        )

        # Another approval may be required.
        if result.get("__interrupt__"):

            pending_count = get_pending_count(result)

            history.append({
                "role": "assistant",
                "content": get_approval_message(result)
            })

            return (
                history,
                pending_count,
                gr.update(visible=True),
                gr.update(visible=True)
            )

        # Agent completed the operation.
        response = extract_response(result)

        print("Agent response:", response)

        history.append({
            "role": "assistant",
            "content": response
        })

        return (
            history,
            0,
            gr.update(visible=False),
            gr.update(visible=False)
        )

    except Exception as error:

        print("APPROVAL ERROR:", repr(error))

        history.append({
            "role": "assistant",
            "content": f"Approval processing failed: {error}"
        })

        return (
            history,
            pending_count,
            gr.update(visible=True),
            gr.update(visible=True)
        )


# --------------------------------------------------
# 6. Explicit button callbacks
# --------------------------------------------------

def approve_action(history, pending_count):

    return handle_decision(
        "approve",
        history,
        pending_count
    )


def reject_action(history, pending_count):

    return handle_decision(
        "reject",
        history,
        pending_count
    )


# --------------------------------------------------
# 7. Gradio interface
# --------------------------------------------------

with gr.Blocks() as demo:

    gr.Markdown("# Sidekick AI")
    gr.Markdown("Your personal AI assistant")

    chatbot = gr.Chatbot(
        height=500
    )

    pending_count = gr.State(0)

    message = gr.Textbox(
        placeholder="Ask Sidekick something...",
        show_label=False
    )

    with gr.Row():

        approve_button = gr.Button(
            "Approve",
            variant="primary",
            visible=False
        )

        reject_button = gr.Button(
            "Reject",
            variant="stop",
            visible=False
        )

    # Submit a normal message.
    message.submit(
        fn=submit_message,
        inputs=[
            message,
            chatbot,
            pending_count
        ],
        outputs=[
            chatbot,
            message,
            pending_count,
            approve_button,
            reject_button
        ]
    )

    # Approve the pending action.
    approve_button.click(
        fn=approve_action,
        inputs=[
            chatbot,
            pending_count
        ],
        outputs=[
            chatbot,
            pending_count,
            approve_button,
            reject_button
        ]
    )

    # Reject the pending action.
    reject_button.click(
        fn=reject_action,
        inputs=[
            chatbot,
            pending_count
        ],
        outputs=[
            chatbot,
            pending_count,
            approve_button,
            reject_button
        ]
    )


# --------------------------------------------------
# 8. Launch application
# --------------------------------------------------

if __name__ == "__main__":

    demo.queue()

    demo.launch()
