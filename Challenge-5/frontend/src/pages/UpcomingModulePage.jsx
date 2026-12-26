import React from "react";
import { Link } from "react-router-dom";

export default function UpcomingModulePage({ title, stageLabel, description }) {
  return (
    <div>
      <div className="page-header">
        <div>
          <h1>{title}</h1>
          <p>{description}</p>
        </div>
      </div>

      <div className="card">
        <div className="alert alert-info" style={{ marginBottom: "16px" }}>
          <strong>{stageLabel} — Upcoming Release:</strong> This CRM module will be unlocked in a future
          development phase.
        </div>
        <p style={{ fontSize: "14px", color: "#475569", marginBottom: "16px" }}>
          In Phase 1, focus on the <strong>Customer Directory</strong> module and complete{" "}
          <strong>Stage 1 (SQL Injection)</strong>.
        </p>
        <Link to="/customers" className="btn btn-primary" style={{ textDecoration: "none" }}>
          Go to Customers
        </Link>
      </div>
    </div>
  );
}
