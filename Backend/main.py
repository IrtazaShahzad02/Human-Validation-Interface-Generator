import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from generator import generate_ui_schema, enrich_with_llm

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BACKEND_DIR = Path(__file__).parent


@app.get("/api/agents")
def list_agents():
    """List all available agent definition files (without the .json extension)."""
    files = sorted(BACKEND_DIR.glob("*.json"))
    return [f.stem for f in files]


@app.get("/api/ui-schema")
def get_ui_schema(
    agent: str = "customer_support_agent",
    use_llm: bool = True,
    provider: str = "anthropic",
):
    """Load an agent definition file and return its generated UI schema.

    Query params:
      agent    — base filename of the agent definition (without .json)
      use_llm  — whether to run the LLM enrichment pass (default true)
      provider — 'anthropic' or 'openai' (default anthropic)
    """
    definition_path = BACKEND_DIR / f"{agent}.json"
    agent_def = json.loads(definition_path.read_text(encoding="utf-8"))
    schema = generate_ui_schema(agent_def)
    if use_llm:
        schema = enrich_with_llm(schema, agent_def, provider)
    return schema