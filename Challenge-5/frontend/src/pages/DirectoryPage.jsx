import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import api from "../services/api";

export default function DirectoryPage() {
  const { user } = useAuth();
  const isParticipant = user?.role?.name === "CTF_PARTICIPANT";
  const [employees, setEmployees] = useState([]);
  const [selectedEmployee, setSelectedEmployee] = useState(null);
  const [searchTerm, setSearchTerm] = useState("");
  const [searchMeta, setSearchMeta] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadDirectory = async () => {
    setLoading(true);
    setError("");
    setSearchMeta(null);
    try {
      const res = await api.get("/directory");
      setEmployees(res.data);
      setSelectedEmployee(res.data[0] || null);
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to load employee directory.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDirectory();
  }, []);

  const handleSearch = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/directory/search", { params: { q: searchTerm } });
      setEmployees(res.data.results);
      setSelectedEmployee(res.data.results[0] || null);
      setSearchMeta({
        total: res.data.total,
        restrictedDiscovered: res.data.restricted_record_discovered,
      });
    } catch (err) {
      if (isParticipant && err.response?.status === 403) {
        setError("Directory search is currently unavailable for your account.");
      } else {
        setError(err.response?.data?.detail || "Directory search failed.");
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Employee Directory</h1>
          <p>Search internal staff profiles by name or email address.</p>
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
            <span>Stage 5 Objective — Simulated LDAP Directory Filter</span>
            <span className="badge badge-info">Medium</span>
          </div>
          <p style={{ fontSize: "13.5px", color: "#475569" }}>
            The Employee Directory constructs an LDAP-like search filter from your query string to
            match public staff profiles. Investigate how filter syntax is handled to uncover the
            restricted internal employee record.
          </p>
        </div>
      )}

      <div className="card" style={{ marginBottom: "20px" }}>
        <form onSubmit={handleSearch} className="search-bar" style={{ marginBottom: 0 }}>
          <input
            type="text"
            className="input"
            placeholder="Search employees by name or email (e.g., Elena)..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            aria-label="Search employees"
          />
          <button type="submit" className="btn btn-primary">
            Search
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => {
              setSearchTerm("");
              loadDirectory();
            }}
          >
            Reset
          </button>
        </form>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      {!isParticipant && searchMeta?.restrictedDiscovered && (
        <div className="alert alert-success">
          <strong>Restricted Employee Profile Exposed!</strong> Inspect the employee details below
          and verify the Stage 5 flag.
        </div>
      )}

      <div className="grid-2">
        <div className="card">
          <div className="card-title">
            <span>
              {searchMeta
                ? `Search Results (${searchMeta.total})`
                : `Directory Profiles (${employees.length})`}
            </span>
          </div>
          {loading ? (
            <div style={{ color: "#64748b", padding: "12px 0" }}>Loading directory...</div>
          ) : employees.length === 0 ? (
            <div style={{ color: "#64748b", padding: "12px 0" }}>No matching employees found.</div>
          ) : (
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>ID</th>
                    <th>Name</th>
                    <th>Department</th>
                    <th>Visibility</th>
                  </tr>
                </thead>
                <tbody>
                  {employees.map((emp) => (
                    <tr
                      key={emp.employee_id}
                      onClick={() => setSelectedEmployee(emp)}
                      style={{
                        cursor: "pointer",
                        backgroundColor:
                          selectedEmployee?.employee_id === emp.employee_id
                            ? "#eff6ff"
                            : emp.visibility === "restricted"
                            ? "#fefce8"
                            : undefined,
                      }}
                    >
                      <td>{emp.employee_id}</td>
                      <td>
                        <strong>{emp.cn}</strong>
                      </td>
                      <td>{emp.department}</td>
                      <td>
                        <span
                          className={`badge ${
                            emp.visibility === "restricted" ? "badge-danger" : "badge-success"
                          }`}
                        >
                          {emp.visibility}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-title">
            <span>Employee Details</span>
          </div>
          {selectedEmployee ? (
            <table>
              <tbody>
                <tr>
                  <th>Employee ID</th>
                  <td>{selectedEmployee.employee_id}</td>
                </tr>
                <tr>
                  <th>Common Name (cn)</th>
                  <td>{selectedEmployee.cn}</td>
                </tr>
                <tr>
                  <th>Email (mail)</th>
                  <td>{selectedEmployee.mail}</td>
                </tr>
                <tr>
                  <th>Department</th>
                  <td>{selectedEmployee.department}</td>
                </tr>
                <tr>
                  <th>Title</th>
                  <td>{selectedEmployee.title}</td>
                </tr>
                <tr>
                  <th>Visibility</th>
                  <td>{selectedEmployee.visibility}</td>
                </tr>
                <tr>
                  <th>Notes</th>
                  <td>{selectedEmployee.notes || "—"}</td>
                </tr>
              </tbody>
            </table>
          ) : (
            <div style={{ color: "#64748b", fontSize: "13.5px" }}>
              Select an employee row to inspect profile details.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
