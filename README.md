# Human Validation Interface Generator

This project automatically generates a human validation interface from an AI agent's
definition. You describe an agent (its system prompt, the inputs it expects, and the
tools it can call) in a JSON file, and the system produces a review screen where a
human can inspect the agent's context, approve or reject each proposed action, and
edit the suggested reply before anything goes live.

The important idea is that the UI is not hand built for one agent. It is generated
from the agent definition itself, so the same code produces a different, correct
screen for any agent you describe. Two example agents are included (a customer
support agent and a restaurant booking agent) to show this.

## How it works (in one paragraph)

An agent definition is just structured data: a system prompt, a user prompt template
with placeholders like `{{customer_mail}}`, and a list of tools with typed parameters.
The backend reads this and maps each part to a piece of UI. Prompt placeholders become
read only information panels. Each tool becomes an action card with one editable field
per parameter (the parameter type decides the input type, so a float becomes a number
field and a string becomes a text field). The agent's free text output becomes an
editable reply box. The result is a normalized "UI schema" (plain JSON) that the React
frontend renders into the three column validation screen.

## Project structure

```
UI-GENERATOR/
├── Backend/
│   ├── main.py                       FastAPI app and API endpoints
│   ├── generator.py                  Core generation logic (deterministic + LLM)
│   ├── customer_support_agent.json   Example agent definition
│   ├── booking_agent.json            Second example agent definition
│   ├── .env.example                  Template for API keys (copy to .env)
│   └── .env                          Your API keys (not committed)
├── Frontend/
│   └── src/
│       ├── App.jsx                   The renderer (turns a UI schema into the screen)
│       └── App.css                   Styling
└── README.md
```

## Requirements

You need Python 3.10 or newer and Node.js 18 or newer installed.

## Setup and running

The project has two parts that run at the same time, so you will use two terminals.

### 1. Backend

```
cd Backend
python -m venv venv
.\venv\Scripts\Activate.ps1        (on Windows PowerShell)
pip install fastapi uvicorn anthropic openai python-dotenv
uvicorn main:app --reload
```

The backend will start on http://localhost:8000

### 2. Frontend

In a second terminal:

```
cd Frontend
npm install
npm run dev
```

The frontend will start on http://localhost:5173. Open that link in your browser.

## Configuration

API keys go in a file called `.env` inside the `Backend` folder. It is not committed
to the repository for security reasons. Copy the provided `.env.example` to `.env`
and fill in your key:

```
ANTHROPIC_API_KEY=your_anthropic_key_here
OPENAI_API_KEY=your_openai_key_here
```

You only need one of the two. The system also runs with no key at all, in which case
the optional LLM enrichment is skipped and you see the deterministic output.

## Using the app

When the page loads you will see a small toolbar at the top with two controls:

* An agent dropdown. Switching it regenerates the whole UI from the other agent
  definition, with no code changes. This is the core point of the project.
* An "Enrich labels with LLM" checkbox. When off, you see the raw deterministic
  output (labels like "New Bbp"). When on, the backend asks an LLM to rewrite the
  labels into clean human language (like "New Billing Amount"), and you can watch
  the UI update.

## Adding a new agent

You do not touch any code. Create a new JSON file in the `Backend` folder following
the same shape as the existing examples, then refresh the page. The new agent appears
in the dropdown automatically.

A definition looks like this:

```json
{
  "agent_name": "My Agent",
  "system_prompt": "You are ...",
  "user_prompt_template": "Input one:\n{{some_input}}\n\nReply:",
  "tools": [
    {
      "name": "do_something",
      "description": "What this tool does.",
      "parameters": [
        { "name": "amount", "type": "float", "required": true }
      ]
    }
  ]
}
```

## A note on the LLM step

The label cleanup is the only part that calls an LLM, and it is optional. The system
is designed to degrade gracefully: if no valid API key is present, or the LLM call
fails for any reason, the backend logs the issue and falls back to the deterministic
schema, so the app keeps working. This keeps the core generation reliable and free of
any hard dependency on an external service.
