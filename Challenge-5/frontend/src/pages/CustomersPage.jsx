import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";

export default function CustomersPage() {
  const { user } = useAuth();
  const isParticipant = user?.role?.name === "CTF_PARTICIPANT";
  const [customers, setCustomers] = useState([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [searchMeta, setSearchMeta] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadAssignedCustomers = async () => {
    if (isParticipant) {
      setCustomers([]);
      setSearchMeta(null);
      setError("");
      setLoading(false);
      return;
    }
    setLoading(true);
    setError("");
    setSearchMeta(null);
    try {
      const res = await api.get("/customers");
      setCustomers(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load customers.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAssignedCustomers();
  }, [isParticipant]);

  const handleSearch = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/customers/search", { params: { q: searchTerm } });
      setCustomers(res.data.results);
      setSearchMeta({
        query: res.data.query,
        total: res.data.total,
        hiddenDiscovered: res.data.hidden_record_discovered,
      });
    } catch (err) {
      setError(err.response?.data?.detail || "Search failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Customer Directory</h1>
          <p>Search and review customer accounts by name, email address, or company.</p>
        </div>
      </div>

      <div className="card" style={{ marginBottom: "20px" }}>
        <form onSubmit={handleSearch} className="search-bar" style={{ marginBottom: 0 }}>
          <input
            type="text"
            className="input"
            placeholder="Search customers by name, email, or company..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            aria-label="Search customers"
          />
          <button type="submit" className="btn btn-primary">
            Search
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              setSearchTerm("");
              loadAssignedCustomers();
            }}
          >
            Reset
          </button>
        </form>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      {!isParticipant && searchMeta?.hiddenDiscovered && (
        <div className="alert alert-success">
          <strong>Restricted Record Exposed!</strong> A hidden customer record was returned in the search
          results. Inspect the notes column and return to the{" "}
          <Link to="/challenges" style={{ color: "#15803d", fontWeight: 700 }}>
            Challenge Center
          </Link>{" "}
          to view your unlocked investigation clue.
        </div>
      )}

      <div className="card">
        <div className="card-title">
          <span>
            {searchMeta
              ? `Search Results (${searchMeta.total})`
              : `Customer Accounts (${customers.length})`}
          </span>
        </div>

        {loading ? (
          <div style={{ color: "#64748b", padding: "12px 0" }}>Loading customer records...</div>
        ) : customers.length === 0 ? (
          <div style={{ color: "#64748b", padding: "12px 0" }}>
            {isParticipant && !searchMeta
              ? "Use the search bar above to look up customer accounts."
              : "No matching customer records found."}
          </div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Customer</th>
                  <th>Company</th>
                  <th>Email</th>
                  <th>Tier</th>
                  <th>Status</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                {customers.map((c) => (
                  <tr key={c.id} style={c.is_hidden ? { backgroundColor: "#fefce8" } : undefined}>
                    <td>{c.id}</td>
                    <td>
                      <strong>{c.full_name}</strong>
                    </td>
                    <td>{c.company}</td>
                    <td>{c.email}</td>
                    <td>
                      <span className="badge badge-info">{c.account_tier}</span>
                    </td>
                    <td>
                      <span
                        className={`badge ${
                          c.status === "Active"
                            ? "badge-success"
                            : c.status === "Restricted"
                            ? "badge-danger"
                            : "badge-warning"
                        }`}
                      >
                        {c.status}
                      </span>
                    </td>
                    <td>{c.notes || "—"}</td>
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
