import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api from "../services/api";

const QUARTERLY_PIPELINE = [
  { label: "Q1", value: 145 },
  { label: "Q2", value: 198 },
  { label: "Q3", value: 242 },
  { label: "Q4", value: 311 },
];

export default function DashboardPage() {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/customers/dashboard")
      .then((res) => setSummary(res.data))
      .catch((err) => setError(err.response?.data?.detail || "Failed to load dashboard."));
  }, []);

  if (error) {
    return <div className="alert alert-danger">{error}</div>;
  }

  if (!summary) {
    return <div className="card">Loading CRM dashboard metrics...</div>;
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Revenue & Account Overview</h1>
          <p>Real-time summary of active customer accounts, pipeline, and CTF progress.</p>
        </div>
        <Link to="/customers" className="btn btn-primary" style={{ textDecoration: "none" }}>
          Open Customer Search
        </Link>
      </div>

      <div className="kpi-grid">
        <div className="card">
          <div className="kpi-label">Visible Customers</div>
          <div className="kpi-value">{summary.total_customers}</div>
          <div className="kpi-sub">{summary.active_customers} currently active</div>
        </div>
        <div className="card">
          <div className="kpi-label">Enterprise Accounts</div>
          <div className="kpi-value">{summary.enterprise_accounts}</div>
          <div className="kpi-sub">High-value SLA tier</div>
        </div>
        <div className="card">
          <div className="kpi-label">Open Pipeline</div>
          <div className="kpi-value">${summary.pipeline_value.toLocaleString()}</div>
          <div className="kpi-sub">{summary.open_leads} active leads</div>
        </div>
        <div className="card">
          <div className="kpi-label">CTF Progress</div>
          <div className="kpi-value">
            {summary.stages_completed} / {summary.total_stages}
          </div>
          <div className="kpi-sub">
            <Link to="/challenges" style={{ color: "#2563eb", textDecoration: "none", fontWeight: 600 }}>
              View Challenge Center
            </Link>
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-title">
            <span>Recent Customer Accounts</span>
            <Link to="/customers" style={{ fontSize: "13px", color: "#2563eb", textDecoration: "none" }}>
              View all
            </Link>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Company</th>
                  <th>Tier</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {summary.recent_customers.map((c) => (
                  <tr key={c.id}>
                    <td>{c.full_name}</td>
                    <td>{c.company}</td>
                    <td>
                      <span className="badge badge-info">{c.account_tier}</span>
                    </td>
                    <td>
                      <span className={`badge ${c.status === "Active" ? "badge-success" : "badge-warning"}`}>
                        {c.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="card-title">
            <span>Quarterly Pipeline Trend ($K)</span>
          </div>
          <svg viewBox="0 0 360 190" style={{ width: "100%", height: "190px" }} aria-label="Quarterly Pipeline Chart">
            {QUARTERLY_PIPELINE.map((item, idx) => {
              const barHeight = Math.round((item.value / 340) * 130);
              const x = 35 + idx * 80;
              const y = 150 - barHeight;
              return (
                <g key={item.label}>
                  <rect x={x} y={y} width="44" height={barHeight} rx="4" fill="#2563eb" />
                  <text x={x + 22} y={y - 6} textAnchor="middle" fontSize="11" fill="#475569" fontWeight="600">
                    ${item.value}k
                  </text>
                  <text x={x + 22} y="172" textAnchor="middle" fontSize="12" fill="#64748b">
                    {item.label}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>
      </div>
    </div>
  );
}
