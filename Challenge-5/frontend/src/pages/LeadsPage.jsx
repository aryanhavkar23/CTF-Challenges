import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";

export default function LeadsPage() {
  const { user } = useAuth();
  const isParticipant = user?.role?.name === "CTF_PARTICIPANT";
  const [leads, setLeads] = useState([]);
  const [companyFilter, setCompanyFilter] = useState("");
  const [stageFilter, setStageFilter] = useState("");
  const [useJsonMode, setUseJsonMode] = useState(false);
  const [rawJsonFilter, setRawJsonFilter] = useState('{\n  "company": "Kestrel"\n}');
  const [searchMeta, setSearchMeta] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadVisibleLeads = async () => {
    setLoading(true);
    setError("");
    setSearchMeta(null);
    try {
      const res = await api.get("/leads");
      setLeads(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load leads.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadVisibleLeads();
  }, []);

  const handleSearch = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      let filters = {};
      if (useJsonMode) {
        try {
          filters = JSON.parse(rawJsonFilter);
        } catch {
          setError("Invalid JSON syntax in filter object.");
          setLoading(false);
          return;
        }
      } else {
        if (companyFilter.trim()) filters.company = companyFilter.trim();
        if (stageFilter.trim()) filters.stage = stageFilter.trim();
      }

      const res = await api.post("/leads/search", { filters });
      setLeads(res.data.results);
      setSearchMeta({
        total: res.data.total,
        hiddenDiscovered: res.data.hidden_record_discovered,
      });
    } catch (err) {
      if (isParticipant && err.response?.status === 403) {
        setError("Lead search is currently unavailable for your account.");
      } else {
        setError(err.response?.data?.detail || "Lead search failed.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Lead Portal</h1>
          <p>Search inbound and outbound sales leads by company, stage, or structured filter.</p>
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
            <span>Stage 2 Objective — Simulated NoSQL Filter</span>
            <span className="badge badge-info">Easy-Medium</span>
          </div>
          <p style={{ fontSize: "13.5px", color: "#475569" }}>
            The Lead Portal backend processes JSON filter objects against fictional lead records. Standard
            searches exclude confidential leads. Investigate how structured filter expressions are handled
            to locate the restricted lead record.
          </p>
        </div>
      )}

      <div className="card" style={{ marginBottom: "20px" }}>
        <div className="card-title">
          <span>Lead Search</span>
          <button
            type="button"
            className="btn btn-secondary"
            style={{ fontSize: "12px", padding: "4px 10px" }}
            onClick={() => setUseJsonMode((prev) => !prev)}
          >
            {useJsonMode ? "Switch to Form Search" : "Switch to JSON Filter"}
          </button>
        </div>

        <form onSubmit={handleSearch}>
          {!useJsonMode ? (
            <div className="search-bar" style={{ marginBottom: 0 }}>
              <input
                type="text"
                className="input"
                placeholder="Filter by company (e.g., Kestrel)..."
                value={companyFilter}
                onChange={(e) => setCompanyFilter(e.target.value)}
                aria-label="Filter by company"
              />
              <input
                type="text"
                className="input"
                placeholder="Filter by stage (e.g., Proposal)..."
                value={stageFilter}
                onChange={(e) => setStageFilter(e.target.value)}
                aria-label="Filter by stage"
              />
              <button type="submit" className="btn btn-primary">
                Search
              </button>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setCompanyFilter("");
                  setStageFilter("");
                  loadVisibleLeads();
                }}
              >
                Reset
              </button>
            </div>
          ) : (
            <div>
              <textarea
                className="input"
                rows={4}
                style={{ fontFamily: "monospace", fontSize: "13px", marginBottom: "10px" }}
                value={rawJsonFilter}
                onChange={(e) => setRawJsonFilter(e.target.value)}
                aria-label="JSON filter input"
              />
              <div style={{ display: "flex", gap: "10px" }}>
                <button type="submit" className="btn btn-primary">
                  Run Filter Query
                </button>
                <button type="button" className="btn btn-secondary" onClick={loadVisibleLeads}>
                  Reset
                </button>
              </div>
            </div>
          )}
        </form>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      {!isParticipant && searchMeta?.hiddenDiscovered && (
        <div className="alert alert-success">
          <strong>Restricted Lead Exposed!</strong> Inspect the notes column below and verify the flag
          using the Stage 2 form below or in the Challenge Center.
        </div>
      )}

      <div className="card" style={{ marginBottom: "20px" }}>
        <div className="card-title">
          <span>{searchMeta ? `Search Results (${searchMeta.total})` : `Active Leads (${leads.length})`}</span>
        </div>

        {loading ? (
          <div style={{ color: "#64748b", padding: "12px 0" }}>Loading leads...</div>
        ) : leads.length === 0 ? (
          <div style={{ color: "#64748b", padding: "12px 0" }}>No matching lead records found.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Lead Name</th>
                  <th>Company</th>
                  <th>Email</th>
                  <th>Source</th>
                  <th>Stage</th>
                  <th>Est. Value</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                {leads.map((l) => (
                  <tr key={l.id} style={l.is_hidden ? { backgroundColor: "#fefce8" } : undefined}>
                    <td>{l.id}</td>
                    <td>
                      <strong>{l.full_name}</strong>
                    </td>
                    <td>{l.company}</td>
                    <td>{l.email}</td>
                    <td>{l.source}</td>
                    <td>
                      <span
                        className={`badge ${
                          l.stage === "Closed-Restricted" ? "badge-danger" : "badge-info"
                        }`}
                      >
                        {l.stage}
                      </span>
                    </td>
                    <td>${Number(l.estimated_value).toLocaleString()}</td>
                    <td>{l.notes || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
