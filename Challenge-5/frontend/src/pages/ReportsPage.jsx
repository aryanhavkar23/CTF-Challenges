import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";

export default function ReportsPage() {
  const { user } = useAuth();
  const isParticipant = user?.role?.name === "CTF_PARTICIPANT";
  const [reportTypes, setReportTypes] = useState([]);
  const [selectedType, setSelectedType] = useState("revenue");
  const [quarter, setQuarter] = useState("Q4");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    const optionsUrl = isParticipant ? "/challenges/stage4/options" : "/reports/options";
    api
      .get(optionsUrl)
      .then((res) => {
        const types = res.data.report_types || [];
        setReportTypes(types);
        if (types.length > 0) {
          setSelectedType(types[0].id);
        }
        if (res.data.default_quarter) {
          setQuarter(res.data.default_quarter);
        }
      })
      .catch((err) => {
        if (isParticipant && err.response?.status === 403) {
          setError("Reports are currently unavailable for your account.");
        } else {
          setError(err.response?.data?.detail || "Failed to load report options.");
        }
      })
      .finally(() => setLoading(false));
  }, [isParticipant]);

  const handleGenerate = async (e) => {
    e.preventDefault();
    setGenerating(true);
    setError("");
    const generateUrl = isParticipant ? "/challenges/stage4/simulate" : "/reports/generate";
    try {
      const res = await api.post(generateUrl, {
        report_type: selectedType,
        quarter,
      });
      setResult(res.data);
    } catch (err) {
      if (isParticipant && err.response?.status === 403) {
        setError("Reports are currently unavailable for your account.");
      } else {
        setError(err.response?.data?.detail || "Report generation failed.");
      }
    } finally {
      setGenerating(false);
    }
  };

  if (loading) {
    return <div className="card">Loading Report Generator...</div>;
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Report Generator</h1>
          <p>Generate quarterly sales, pipeline, and account SLA reports.</p>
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
            <span>Stage 4 Objective — Simulated Command Interpreter</span>
            <span className="badge badge-info">Medium</span>
          </div>
          <p style={{ fontSize: "13.5px", color: "#475569" }}>
            The backend builds a simulated report command from your selected report type and quarter
            parameter. Investigate how command arguments are parsed to uncover the restricted internal
            report operation.
          </p>
        </div>
      )}

      {isParticipant && error && reportTypes.length === 0 ? (
        <div className="card">
          <div style={{ color: "#64748b", fontSize: "14px" }}>{error}</div>
        </div>
      ) : (
        <div className="grid-2">
          <div className="card">
            <div className="card-title">
              <span>Report Parameters</span>
            </div>
            <form onSubmit={handleGenerate}>
              <div className="form-group">
                <label className="form-label" htmlFor="report-type">
                  Report Type
                </label>
                <select
                  id="report-type"
                  className="input"
                  value={selectedType}
                  onChange={(e) => setSelectedType(e.target.value)}
                >
                  {reportTypes.map((rt) => (
                    <option key={rt.id} value={rt.id}>
                      {rt.name}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="report-quarter">
                  Quarter (Q1–Q4)
                </label>
                <input
                  id="report-quarter"
                  type="text"
                  className="input"
                  placeholder="e.g., Q4"
                  value={quarter}
                  onChange={(e) => setQuarter(e.target.value)}
                  required
                />
              </div>

              <button type="submit" className="btn btn-primary" disabled={generating}>
                {generating ? "Generating..." : "Generate Report"}
              </button>
            </form>
          </div>

          <div className="card">
            <div className="card-title">
              <span>Report Output</span>
            </div>
            {error && <div className="alert alert-danger">{error}</div>}
            {!isParticipant && result?.audit_exposed && (
              <div className="alert alert-success">
                <strong>Restricted Audit Output Exposed!</strong> Submit the discovered Stage 4 flag
                below or in the Challenge Center.
              </div>
            )}
            {result ? (
              <div>
                {!isParticipant && (
                  <div style={{ fontSize: "12.5px", color: "#64748b", marginBottom: "8px" }}>
                    <strong>Simulated Operations:</strong>{" "}
                    <span className="code-inline">{result.executed_operations.join(", ")}</span>
                  </div>
                )}
                <pre
                  style={{
                    whiteSpace: "pre-wrap",
                    backgroundColor: "#f8fafc",
                    border: "1px solid #e2e8f0",
                    borderRadius: "6px",
                    padding: "12px",
                    fontSize: "13px",
                    fontFamily: "monospace",
                  }}
                >
                  {result.output}
                </pre>
              </div>
            ) : (
              <div style={{ color: "#64748b", fontSize: "13.5px" }}>
                Select a report type and quarter, then click <strong>Generate Report</strong>.
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
