import os
import re
import json

from anthropic import Anthropic
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

anthropic_client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

ANTHROPIC_MODEL = "claude-sonnet-4-6"
OPENAI_MODEL = "gpt-4o"


def call_llm(prompt: str, provider: str) -> str:
    """Send a prompt to the chosen provider, return the raw text response."""
    if provider == "openai":
        resp = openai_client.chat.completions.create(
            model=OPENAI_MODEL,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.choices[0].message.content.strip()
    else:  #default is anthropic
        resp = anthropic_client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return resp.content[0].text.strip()


def prettify(name: str) -> str:
    """Turn a raw identifier like 'customer_mail' into 'Customer Mail'."""
    return name.replace("_", " ").strip().title()


def type_to_widget(param_type: str) -> str:
    """Map an agent parameter type to a UI input widget."""
    mapping = {
        "float": "number", "int": "number", "integer": "number", "number": "number",
        "bool": "checkbox", "boolean": "checkbox",
        "string": "text", "str": "text",
    }
    return mapping.get(param_type.lower(), "text")


def extract_placeholders(template: str) -> list[str]:
    """Find all {{placeholder}} names in the user prompt template, in order."""
    found = re.findall(r"\{\{\s*(\w+)\s*\}\}", template)
    seen = []
    for name in found:
        if name not in seen:
            seen.append(name)
    return seen


def generate_ui_schema(agent: dict) -> dict:
    """Deterministic pass: structure straight from the definition."""
    placeholders = extract_placeholders(agent.get("user_prompt_template", ""))
    panels = [{"id": ph, "label": prettify(ph), "content": ""} for ph in placeholders]

    actions = []
    for tool in agent.get("tools", []):
        fields = []
        for param in tool.get("parameters", []):
            fields.append({
                "name": param["name"],
                "label": prettify(param["name"]),
                "widget": type_to_widget(param.get("type", "string")),
                "required": param.get("required", False),
                "value": "",
            })
        actions.append({
            "id": tool["name"],
            "label": prettify(tool["name"]),
            "description": tool.get("description", ""),
            "fields": fields,
        })

    return {
        "title": f"{agent.get('agent_name', 'Agent')} Validation",
        "panels": panels,
        "actions": actions,
        "reply": {"label": "Suggested Reply", "editable": True, "content": ""},
    }


def enrich_with_llm(schema: dict, agent: dict, provider: str = "anthropic") -> dict:
    """LLM pass: rewrite labels/descriptions into clean human language.
    Only touches wording and never structure, types, or field names.
    Falls back to the deterministic schema if the LLM call fails."""

    to_improve = {
        "panels": [{"id": p["id"], "current_label": p["label"]} for p in schema["panels"]],
        "actions": [
            {
                "id": a["id"],
                "current_label": a["label"],
                "fields": [{"name": f["name"], "current_label": f["label"]} for f in a["fields"]],
            }
            for a in schema["actions"]
        ],
    }

    prompt = (
        "You are improving the labels of a human-validation UI generated from an AI agent "
        "definition. Rewrite each label into clear, concise, human-friendly English for a "
        "business reviewer. Where a field is a monetary amount, add the unit if obvious from "
        "context. Keep labels short (a few words). DO NOT invent new fields or change any "
        "'id' or 'name'. Return ONLY valid JSON with the same structure, replacing "
        "'current_label' values with an 'label' key.\n\n"
        f"Agent system prompt (for context):\n{agent.get('system_prompt','')}\n\n"
        f"Items to relabel (JSON):\n{json.dumps(to_improve, indent=2)}\n\n"
        "Return JSON of the form: "
        '{"panels":[{"id":"...","label":"..."}],'
        '"actions":[{"id":"...","label":"...","fields":[{"name":"...","label":"..."}]}]}'
    )

    try:
        text = call_llm(prompt, provider)
        text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.MULTILINE).strip()
        improved = json.loads(text)
    except Exception as e:
        print(f"[LLM enrichment skipped: {e}]")
        return schema

    #Merge improved labels back by id/name. Structure stays from deterministic pass.
    panel_labels = {p["id"]: p["label"] for p in improved.get("panels", [])}
    for p in schema["panels"]:
        if p["id"] in panel_labels:
            p["label"] = panel_labels[p["id"]]

    action_map = {a["id"]: a for a in improved.get("actions", [])}
    for a in schema["actions"]:
        if a["id"] in action_map:
            imp = action_map[a["id"]]
            a["label"] = imp.get("label", a["label"])
            field_labels = {f["name"]: f["label"] for f in imp.get("fields", [])}
            for f in a["fields"]:
                if f["name"] in field_labels:
                    f["label"] = field_labels[f["name"]]

    return schema