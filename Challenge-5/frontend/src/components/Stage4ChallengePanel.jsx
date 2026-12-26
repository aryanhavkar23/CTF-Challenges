import React, { useEffect, useState } from "react";
import api from "../services/api";

export default function Stage4ChallengePanel({ onCompleted }) {
  const [reportTypes, setReportTypes] = useState([]);
  const [selectedType, setSelectedType] = useState("revenue");
  const [quarter, setQuarter] = useState("Q4");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    api
      .get("/challenges/stage4/options")
      .then((res) => {
        const types = res.data.report_types || [];
        setReportTypes(types);
        if (types.length > 0) setSelectedType(types[0].id);
        if (res.data.default_quarter) setQuarter(res.data.default_quarter);
      })
      .catch((err) => {
        setError(err.response?.data?.detail || "Unable to load Stage 4 simulator options.");
      })
      .finally(() => setLoading(false));
  }, []);

  const handleSimulate = async (e) => {
    e.preventDefault();
    setRunning(true);
    setError("");
    try {
      const res = await api.post("/challenges/stage4/simulate", {
        report_type: selectedType,
        quarter,
      });
      setResult(res.data);
      if (res.data.audit_exposed && onCompleted) {
        onCompleted();
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Stage 4 simulation failed.");
    } finally {
      setRunning(false);
    }
  };

  if (loading) {
    return <div style={{ marginTop: "12px", fontSize: "13px", color: "#64748b" }}>Loading Stage 4 simulator...</div>;
  }

  return (
    <div style={{ marginTop: "14px", paddingTop: "14px", borderTop: "1px solid #e2e8f0" }}>
      <div style={{ fontSize: "13px", fontWeight: 600, marginBottom: "8px" }}>
        Report Generator
      </div>
      <form onSubmit={handleSimulate} style={{ display: "flex", gap: "10px", flexWrap: "wrap", alignItems: "center" }}>
        <select
          className="input"
          style={{ maxWidth: "240px" }}
          value={selectedType}
          onChange={(e) => setSelectedType(e.target.value)}
          aria-label="Stage 4 Report Type"
        >
          {reportTypes.map((rt) => (
            <option key={rt.id} value={rt.id}>
              {rt.name}
            </option>
          ))}
        </select>
        <input
          type="text"
          className="input"
          style={{ maxWidth: "220px" }}
          placeholder="Quarter (e.g., Q4)"
          value={quarter}
          onChange={(e) => setQuarter(e.target.value)}
          required
          aria-label="Stage 4 Quarter"
        />
        <button type="submit" className="btn btn-primary" disabled={running}>
          {running ? "Running..." : "Run Report Simulator"}
        </button>
      </form>

      {error && (
        <div className="alert alert-danger" style={{ marginTop: "10px", marginBottom: 0 }}>
          {error}
        </div>
      )}

      {result && (
        <pre
          style={{
            marginTop: "10px",
            whiteSpace: "pre-wrap",
            backgroundColor: "#f8fafc",
            border: "1px solid #e2e8f0",
            borderRadius: "6px",
            padding: "10px",
            fontSize: "12.5px",
            fontFamily: "monospace",
          }}
        >
          {result.output}
        </pre>
      )}
    </div>
  );
}
