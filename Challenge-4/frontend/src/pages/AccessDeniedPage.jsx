import React from 'react';
import { Link } from 'react-router-dom';

export default function AccessDeniedPage() {
  return (
    <div className="card" style={{ maxWidth: 520, margin: '40px auto' }}>
      <h1 style={{ marginTop: 0, fontSize: 20 }}>403 — Access Denied</h1>
      <p style={{ color: 'var(--text-secondary)', marginBottom: 20 }}>
        You do not have permission to view this financial resource. All access attempts are logged.
      </p>
      <Link to="/" className="btn btn-primary">
        Return to Overview
      </Link>
    </div>
  );
}
