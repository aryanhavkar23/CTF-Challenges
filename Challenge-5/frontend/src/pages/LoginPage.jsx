import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const DEMO_USERS = [
  { label: "Sales Rep", email: "rep@example.com", pass: "RepPass!2026" },
  { label: "Sales Manager", email: "manager@example.com", pass: "ManagerPass!2026" },
  { label: "Admin", email: "admin@example.com", pass: "AdminPass!2026" },
];

export default function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("rep@example.com");
  const [password, setPassword] = useState("RepPass!2026");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
      navigate("/");
    } catch (err) {
      setError(err.response?.data?.detail || "Unable to sign in. Check credentials.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="login-wrapper">
      <div className="login-card">
        <div className="login-header">
          <div className="brand-title" style={{ color: "#0f172a", marginBottom: "8px" }}>
            <span className="brand-dot" />
            CRM
          </div>
          <h1>CRM Login</h1>
          <p>Enterprise Customer &amp; Revenue Management</p>
        </div>

        {error && <div className="alert alert-danger">{error}</div>}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label" htmlFor="email">
              Work Email
            </label>
            <input
              id="email"
              type="email"
              className="input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="password">
              Password
            </label>
            <input
              id="password"
              type="password"
              className="input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: "100%" }} disabled={submitting}>
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <div className="demo-accounts">
          <strong>Fictional Demo Accounts:</strong>
          <div className="demo-buttons">
            {DEMO_USERS.map((u) => (
              <button
                key={u.email}
                type="button"
                className="btn btn-secondary"
                style={{ fontSize: "12px", padding: "5px 10px" }}
                onClick={() => {
                  setEmail(u.email);
                  setPassword(u.pass);
                }}
              >
                {u.label}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
