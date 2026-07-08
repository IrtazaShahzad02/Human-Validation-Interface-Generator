import { useState, useEffect } from "react";
import "./App.css";

function Panel({ panel }) {
  return (
    <div className="card">
      <div className="card-title">{panel.label}</div>
      <pre className="panel-content">{panel.content || "(no data for this run)"}</pre>
    </div>
  );
}

function ActionCard({ action }) {
  const [status, setStatus] = useState(null);
  const [fields, setFields] = useState(
    Object.fromEntries(action.fields.map((f) => [f.name, f.value ?? ""]))
  );

  return (
    <div className={`card action ${status || ""}`}>
      <div className="card-title">{action.label}</div>
      <div className="action-desc">{action.description}</div>
      {action.fields.map((f) => (
        <div key={f.name} className="field">
          <label>
            {f.label} {f.required && <span className="req">*</span>}
          </label>
          <input
            type={f.widget === "number" ? "number" : "text"}
            value={fields[f.name]}
            onChange={(e) => setFields({ ...fields, [f.name]: e.target.value })}
          />
        </div>
      ))}
      <div className="btn-row">
        <button className="approve" onClick={() => setStatus("approved")}>✓ Approve</button>
        <button className="reject" onClick={() => setStatus("rejected")}>✕ Reject</button>
      </div>
      {status && <div className="status-tag">{status.toUpperCase()}</div>}
    </div>
  );
}

function App() {
  const [agents, setAgents] = useState([]);
  const [selectedAgent, setSelectedAgent] = useState("customer_support_agent");
  const [useLlm, setUseLlm] = useState(false);
  const [schema, setSchema] = useState(null);
  const [reply, setReply] = useState("");
  const [error, setError] = useState(null);

  // Load the list of available agents once on startup.
  useEffect(() => {
    fetch("http://localhost:8000/api/agents")
      .then((res) => res.json())
      .then((list) => setAgents(list))
      .catch((err) => setError(err.message));
  }, []);

  // Load the schema whenever the selected agent or LLM toggle changes.
  useEffect(() => {
    setSchema(null);
    fetch(
      `http://localhost:8000/api/ui-schema?agent=${selectedAgent}&use_llm=${useLlm}`
    )
      .then((res) => res.json())
      .then((data) => {
        setSchema(data);
        setReply(data.reply.content || "");
      })
      .catch((err) => setError(err.message));
  }, [selectedAgent, useLlm]);

  if (error) return <div className="page">Error: {error}</div>;

  return (
    <div className="page">
      <div className="toolbar">
        <label>
          Agent:&nbsp;
          <select
            value={selectedAgent}
            onChange={(e) => setSelectedAgent(e.target.value)}
          >
            {agents.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </label>
        <label className="llm-toggle">
          <input
            type="checkbox"
            checked={useLlm}
            onChange={(e) => setUseLlm(e.target.checked)}
          />
          &nbsp;Enrich labels with LLM
        </label>
      </div>

      {!schema ? (
        <div>Loading…</div>
      ) : (
        <>
          <h1>{schema.title}</h1>
          <div className="columns">
            <section className="column">
              <h2>Information</h2>
              {schema.panels.map((p) => (
                <Panel key={p.id} panel={p} />
              ))}
            </section>

            <section className="column">
              <h2>Actions Performed by the Assistant</h2>
              {schema.actions.map((a) => (
                <ActionCard key={`${selectedAgent}-${a.id}`} action={a} />
              ))}
            </section>

            <section className="column">
              <h2>{schema.reply.label}</h2>
              <div className="card">
                <textarea
                  className="reply-box"
                  value={reply}
                  onChange={(e) => setReply(e.target.value)}
                />
              </div>
            </section>
          </div>
        </>
      )}
    </div>
  );
}

export default App;