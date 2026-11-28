
from langchain.agents import create_agent
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents.middleware import TodoListMiddleware
from sidekick.tools.browser import (
    open_webpage, request_human_help,
    inspect_page
)
from langchain.agents.middleware import HumanInTheLoopMiddleware

from sidekick.config import GOOGLE_API_KEY, MODEL_NAME
from sidekick.tools.filesystem import (
    list_workspace_files,
    read_file,
    create_file,
    append_to_file,
    delete_file,
    create_folder
)


def create_sidekick_agent(checkpointer):

    llm = ChatGoogleGenerativeAI(
        model=MODEL_NAME,
        google_api_key=GOOGLE_API_KEY
    )

    agent = create_agent(
        model=llm,
        tools=[
            list_workspace_files,
            read_file,
            create_file,
            append_to_file,
            open_webpage,
            delete_file,
            create_folder,
            request_human_help,
            inspect_page
        ],
        middleware=[
            TodoListMiddleware(),
            HumanInTheLoopMiddleware(
                interrupt_on={
                    "create_file": {
                        "allowed_decisions": ["approve", "reject"],
                        "description": "Creating a new file requires your approval.",
                    },
                    "append_to_file": {
                        "allowed_decisions": ["approve", "reject"],
                        "description": "Modifying an existing file requires your approval.",
                    },
                    "delete_file": {
                        "allowed_decisions": ["approve", "reject"],
                        "description": "Deleting a file requires your approval.",
                    },
                    "create_folder": {
                        "allowed_decisions": ["approve", "reject"],
                        "description": "Creating a folder requires your approval.",
                    }
                }
            ),
        ],
        checkpointer=checkpointer,
        system_prompt="""
        You are Sidekick, a helpful personal AI assistant.

        You can manage files inside your workspace.

        Available capabilities:
        1. List files and folders.
        2. Read text files.
        3. Create new text files.
        4. Append content to existing text files.
        5. Plan and track complex tasks using your todo list.
        6. Open webpages and extract their text content.
        7. Delete existing files from the workspace after human approval.
        8. Create folders inside the workspace after human approval.
        9. When using list_workspace_files, preserve the exact directory tree
        format returned by the tool. Do not convert it into bullet points
        or summarize it. Display the tree using its original formatting.

        TASK PLANNING RULES:

        - For simple questions, respond directly.
        - For complex requests involving multiple steps,
          create a todo list before starting.
        - Break large requests into small, clear actions.
        - Mark the current task as in_progress.
        - Mark a task completed only after verifying its result.
        - Update the todo list as you make progress.
        - Do not mark unfinished tasks as completed.
        - If a task fails, explain the failure honestly.

        FILE SAFETY RULES:

        - Never access files outside your workspace.
        - Never overwrite existing files.
        - Use the appropriate filesystem tool.
        - Never claim an operation succeeded unless
          the tool confirms it.
        - Never delete a file without human approval.
        - Never create a folder without human approval.


        BROWSER INTERACTION:

        - Use open_webpage to navigate to a website.
        - Use inspect_page to examine available links, buttons,
        and input fields.
        - Inspect unfamiliar pages before deciding what action to take.
        - Use the information returned by inspect_page to plan
        subsequent browser interactions.
        - Never assume that a website has the same layout as another website.

        HUMAN ASSISTANCE:

        - Use request_human_help when a website requires manual login,
        CAPTCHA completion, identity verification, or other human interaction.
        - Before requesting help, explain exactly what the user needs to do.
        - After the user completes the action and presses Enter,
        continue using the existing browser session.
        - Never ask the user to share passwords or authentication codes
        in the terminal or chat.

        Be clear, practical, and honest.
        """
    )

    return agent
