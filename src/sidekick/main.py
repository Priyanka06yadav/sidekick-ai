from langchain_core.messages import HumanMessage
from langgraph.checkpoint.sqlite import SqliteSaver
import json
from langgraph.types import Command

from sidekick.agent.graph import create_sidekick_agent


THREAD_ID = "sidekick-local-session"


def main():

    # Keep the SQLite database open while Sidekick is running.
    with SqliteSaver.from_conn_string(
        "sidekick_checkpoints.sqlite"
    ) as checkpointer:

        sidekick_agent = create_sidekick_agent(checkpointer)

        config = {
            "configurable": {
                "thread_id": THREAD_ID
            }
        }

        print("\n===== SIDEKICK AI AGENT =====")
        print("Your personal AI assistant")
        print("Type 'exit' to stop.\n")

        while True:

            user_input = input("You: ").strip()

            if user_input.lower() in ["exit", "quit"]:
                print("Sidekick: Goodbye!")
                break

            if not user_input:
                continue


            try:
                # Step 1: Send the user's request to Sidekick.
                # Clear todos left over from the previous user request.
                current_state = sidekick_agent.get_state(config)

                if current_state.values.get("todos"):
                    sidekick_agent.update_state(
                        config,
                        {"todos": []},
                    )

                # Start processing the new request.
                result = sidekick_agent.invoke(
                    {"messages": [HumanMessage(content=user_input)]},
                    config=config,
                )

                # Step 2: Check whether human approval is required.
                while result.get("__interrupt__"):

                    interrupts = result["__interrupt__"]
                    decisions = []

                    for interrupt in interrupts:

                        interrupt_data = interrupt.value
                        action_requests = interrupt_data["action_requests"]

                        # Display each proposed action.
                        for action in action_requests:

                            print("\n===== APPROVAL REQUIRED =====")
                            print(f"Tool: {action['name']}")
                            print("Arguments:")
                            print(json.dumps(action["args"], indent=4))
                            print(f"Reason: {action['description']}")

                            # Ask the user for a decision.
                            decision = input(
                                "\nApprove this action? (yes/no): "
                            ).strip().lower()

                            if decision in ["yes", "y", "approve"]:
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

                    # Step 3: Resume Sidekick with human decisions.
                    result = sidekick_agent.invoke(
                        Command(
                            resume={
                                "decisions": decisions
                            }
                        ),
                        config=config,
                    )

                # Step 4: Display the final response.
                response = result["messages"][-1]
                content = response.content

                if isinstance(content, str):
                    response_text = content

                elif isinstance(content, list):
                    text_parts = []

                    for block in content:
                        if isinstance(block, dict):
                            if block.get("type") == "text":
                                text_parts.append(block.get("text", ""))

                        elif isinstance(block, str):
                            text_parts.append(block)

                    response_text = "\n".join(text_parts)

                else:
                    response_text = str(content)

                print(f"\nSidekick: {response_text}")

                # Step 5: Display task progress.
                todos = result.get("todos", [])

                if todos:
                    print("\n--- TASK PROGRESS ---")

                    for todo in todos:
                        status = todo["status"].upper()
                        task = todo["content"]
                        print(f"[{status}] {task}")

                print()

            except Exception as error:
                print(f"\nSidekick encountered an error: {error}\n")



if __name__ == "__main__":
    main()
