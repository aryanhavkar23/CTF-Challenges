import React, { useEffect, useState } from "react";
import api from "../services/api";
import { useAuth } from "../context/AuthContext";

export default function SettingsPage() {
  const { user } = useAuth();
  const [config, setConfig] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .get("/settings")
      .then((res) => setConfig(res.data))
      .catch((err) => {
        setError(err.response?.data?.detail || "Unable to load application settings.");
      });
  }, []);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Application Settings</h1>
          <p>System configuration and role-based access control overview.</p>
        </div>
      </div>

      <div className="card" style={{ marginBottom: "20px" }}>
        <div className="card-title">Current Session</div>
        <p style={{ fontSize: "14px", color: "#475569" }}>
          Signed in as <strong>{user?.full_name}</strong> (<span className="code-inline">{user?.email}</span>) with
          role <span className="badge badge-info">{user?.role?.name}</span>.
        </p>
      </div>

      {error ? (
        <div className="alert alert-warning">
          <strong>Backend RBAC Enforcement:</strong> {error}
        </div>
      ) : config ? (
        <div className="card">
          <div className="card-title">System Configuration (ADMIN)</div>
          <table>
            <tbody>
              <tr>
                <th>Application</th>
                <td>{config.app_name}</td>
              </tr>
              <tr>
                <th>Environment</th>
                <td>{config.environment}</td>
              </tr>
              <tr>
                <th>Active CTF Stages</th>
                <td>Stage {config.active_ctf_stages.join(", ")}</td>
              </tr>
              <tr>
                <th>Planned CTF Stages</th>
                <td>Stages {config.planned_ctf_stages.join(", ")} (Locked)</td>
              </tr>
              <tr>
                <th>Stage 1 Isolation</th>
                <td>{config.stage_1_isolation}</td>
              </tr>
            </tbody>
          </table>
        </div>
      ) : (
        <div className="card">Loading settings...</div>
      )}
    </div>
  );
}
