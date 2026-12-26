import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";

export default function TemplatesPage() {
  const { user } = useAuth();
  const isParticipant = user?.role?.name === "CTF_PARTICIPANT";
  const [presets, setPresets] = useState([]);
  const [recipientContext, setRecipientContext] = useState({});
  const [selectedPresetId, setSelectedPresetId] = useState("");
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/templates/presets")
      .then((res) => {
        setRecipientContext(res.data.recipient_context || {});
        const loadedPresets = res.data.presets || [];
        setPresets(loadedPresets);
        if (loadedPresets.length > 0) {
          setSelectedPresetId(loadedPresets[0].id);
          setSubject(loadedPresets[0].subject);
          setBody(loadedPresets[0].body);
        }
      })
      .catch((err) => {
        setError(err.response?.data?.detail || "Failed to load email template presets.");
      })
      .finally(() => setLoading(false));
  }, []);

  const handlePresetChange = (presetId) => {
    setSelectedPresetId(presetId);
    const chosen = presets.find((p) => p.id === presetId);
    if (chosen) {
      setSubject(chosen.subject);
      setBody(chosen.body);
      setPreview(null);
      setError("");
    }
  };

  const handlePreview = async (e) => {
    e.preventDefault();
    setPreviewLoading(true);
    setError("");
    try {
      const res = await api.post("/templates/preview", { subject, body });
      setPreview(res.data);
    } catch (err) {
      if (isParticipant && err.response?.status === 403) {
        setError("Template preview is currently unavailable for your account.");
      } else {
        setError(err.response?.data?.detail || "Template preview failed.");
      }
    } finally {
      setPreviewLoading(false);
    }
  };

  if (loading) {
    return <div className="card">Loading Email Template Preview...</div>;
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Email Template Preview</h1>
          <p>Draft customer outreach emails and preview server-rendered template output.</p>
        </div>
        {!isParticipant && (
          <Link to="/challenges" className="btn btn-secondary" style={{ textDecoration: "none" }}>
            Back to Challenge Center
          </Link>
        )}
      </div>

      {!isParticipant && (
        <div className="card" style={{ marginBottom: "20px" }}>
          <div className="card-title">
            <span>Stage 3 Objective — Server-Side Template Expression</span>
            <span className="badge badge-info">Medium</span>
          </div>
          <p style={{ fontSize: "13.5px", color: "#475569" }}>
            This editor renders <span className="code-inline">{"{{ ... }}"}</span> placeholders on the
            server using a restricted template simulator. Investigate how template expressions are
            evaluated to uncover the hidden internal context value.
          </p>
        </div>
      )}

      <div className="grid-2">
        <div className="card">
          <div className="card-title">
            <span>Template Editor</span>
          </div>
          <form onSubmit={handlePreview}>
            <div className="form-group">
              <label className="form-label" htmlFor="preset-select">
                Template Preset
              </label>
              <select
                id="preset-select"
                className="input"
                value={selectedPresetId}
                onChange={(e) => handlePresetChange(e.target.value)}
              >
                {presets.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="template-subject">
                Subject Line
              </label>
              <input
                id="template-subject"
                type="text"
                className="input"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="template-body">
                Email Body
              </label>
              <textarea
                id="template-body"
                className="input"
                rows={8}
                style={{ fontFamily: "monospace", fontSize: "13px" }}
                value={body}
                onChange={(e) => setBody(e.target.value)}
                required
              />
            </div>

            <button type="submit" className="btn btn-primary" disabled={previewLoading}>
              {previewLoading ? "Rendering..." : "Preview Email"}
            </button>
          </form>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "20px" }}>
          <div className="card">
            <div className="card-title">
              <span>{isParticipant ? "Recipient Context" : "Fictional Recipient Context"}</span>
            </div>
            <table>
              <tbody>
                {Object.entries(recipientContext).map(([key, val]) => (
                  <tr key={key}>
                    <th>
                      <span className="code-inline">{key}</span>
                    </th>
                    <td>{val}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="card">
            <div className="card-title">
              <span>Rendered Email Preview</span>
            </div>
            {error && <div className="alert alert-danger">{error}</div>}
            {!isParticipant && preview?.hidden_value_exposed && (
              <div className="alert alert-success">
                <strong>Internal Value Exposed!</strong> Submit the discovered Stage 3 flag below or
                in the Challenge Center.
              </div>
            )}
            {preview ? (
              <div>
                <div style={{ marginBottom: "10px", fontSize: "14px" }}>
                  <strong>Subject:</strong> {preview.rendered_subject}
                </div>
                <pre
                  style={{
                    whiteSpace: "pre-wrap",
                    backgroundColor: "#f8fafc",
                    border: "1px solid #e2e8f0",
                    borderRadius: "6px",
                    padding: "12px",
                    fontSize: "13px",
                    fontFamily: "inherit",
                  }}
                >
                  {preview.rendered_body}
                </pre>
              </div>
            ) : (
              <div style={{ color: "#64748b", fontSize: "13.5px" }}>
                Click <strong>Preview Email</strong> to render the template on the server.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
