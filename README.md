# Sidekick — Your Personal AI Assistant

Sidekick is a personal AI assistant built with **LangChain, LangGraph, and Gemini**. It can help with everyday tasks, manage files inside a dedicated workspace, research information on the web, and maintain conversation state across interactions.

It combines an AI agent with task planning, human approval workflows, browser assistance, and a Gradio interface to create an interactive personal assistant.

<img width="884" height="326" alt="Screenshot 2026-11-29 014946" src="https://github.com/user-attachments/assets/d67fc3ef-5409-40b4-bd27-745e56abe1ed" />
<img width="880" height="319" alt="Screenshot 2026-11-29 014932" src="https://github.com/user-attachments/assets/9a014530-4284-4dc1-b0a8-2a0358f93c4b" />
<img width="880" height="286" alt="Screenshot 2026-11-29 020450" src="https://github.com/user-attachments/assets/a6e8a61a-c377-4bd6-87f0-e444965d8cf6" />

## Features

- **AI Agent:** Built using LangChain's `create_agent()` with Google Gemini.
- **Task Planning:** Uses `TodoListMiddleware` to break complex requests into manageable steps.
- **File Management:** Create, read, append, list, and delete files and folders inside a restricted workspace.
- **Human-in-the-Loop:** Uses `HumanInTheLoopMiddleware` to request approval before sensitive file operations.
- **Browser Assistance:** Uses Playwright to open webpages, extract content, and inspect page elements.
- **Human Browser Interaction:** Can pause and request human assistance when a website requires manual interaction.
- **Persistent Conversations:** Uses LangGraph checkpointing with SQLite to preserve conversation state.
- **Gradio Interface:** Provides a chat-based interface with approval controls.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| LangChain | Agent creation and tool integration |
| LangGraph | Agent execution and checkpointing |
| Google Gemini | LLM powering the assistant |
| SQLite | Persistent conversation state |
| Playwright | Browser interaction and webpage inspection |
| Gradio | Interactive user interface |
| uv | Python dependency management |

## Project Structure

```text
sidekick/
│
├── src/
│   └── sidekick/
│       ├── agent/
│       │   └── graph.py
│       │
│       ├── tools/
│       │   ├── browser.py
│       │   └── filesystem.py
│       │
│       ├── workspace/
│       │
│       ├── config.py
│       ├── main.py
│       └── app.py
│
├── .env.example
├── .gitignore
├── pyproject.toml
├── uv.lock
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/Priyanka06yadav/sidekick.git
cd sidekick
```

### 2. Install dependencies

Make sure Python and [uv](https://docs.astral.sh/uv/) are installed.

```bash
uv sync
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_api_key
MODEL_NAME=gemini-2.5-flash
```

Replace `your_google_api_key` with your Google AI API key.

**Never commit your `.env` file or expose your API key.**

### 4. Install Playwright browser

```bash
uv run playwright install
```

### 5. Run Sidekick

**Option A: Command-line interface**

In PowerShell:

```powershell
$env:PYTHONPATH = "$PWD\src"
uv run python -m sidekick.main
```

**Option B: Gradio web interface**

```powershell
$env:PYTHONPATH = "$PWD\src"
uv run python -m sidekick.app
```

Open the local URL displayed in the terminal to interact with Sidekick.

## How It Works

The overall workflow follows this architecture:

```text
              User
                |
                v
        Gradio / CLI Interface
                |
                v
         LangChain Agent
          (create_agent)
                |
       +--------+---------+
       |        |         |
       v        v         v
    Planning  Filesystem Browser
     Tool       Tools     Tools
       |        |         |
       |        v         v
       |    Approval   Playwright
       |     Required   Browser
       |        |
       +--------+
                |
                v
       LangGraph Execution
                |
                v
         SQLite Checkpoint
```

### Human-in-the-Loop Workflow

Sidekick does not execute sensitive filesystem operations without approval.

For example, when a user requests a file deletion:

1. The agent identifies the requested operation.
2. The operation triggers an approval request.
3. The user reviews the action.
4. The user approves or rejects it.
5. LangGraph resumes execution based on the decision.

### Workspace Safety

Filesystem operations are restricted to Sidekick's designated workspace.

This prevents tools from accessing or modifying arbitrary paths outside the permitted workspace.

### Browser Assistance

Sidekick uses Playwright to navigate webpages, extract webpage content, and inspect interactive elements.

When a website requires manual interaction, Sidekick can pause and ask the user to complete the action before continuing.

## Example Tasks

Try asking Sidekick:

- "What can you do?"
- "Create a folder named reports inside the workspace."
- "Create a notes.txt file and write a summary of LangGraph."
- "List all files available in the workspace."
- "Research AI Engineer job openings in India and save the findings in a Markdown file."
- "Open Python.org and summarize the webpage."

## Key Learnings

Building Sidekick provided hands-on experience with:

- Building AI agents using LangChain's `create_agent()`.
- Integrating custom tools into an agent.
- Using middleware for task planning and human approvals.
- Understanding LangGraph execution, interrupts, and resumption.
- Implementing persistent conversations using SQLite checkpointing.
- Building browser tools using Playwright.
- Connecting an AI agent to a Gradio application.
- Implementing workspace-level filesystem restrictions.

## Future Improvements

- Add more browser automation capabilities.
- Improve error handling and tool execution.
- Introduce long-term semantic memory.
- Support multiple independent user sessions.
- Add more integrations and productivity tools.

