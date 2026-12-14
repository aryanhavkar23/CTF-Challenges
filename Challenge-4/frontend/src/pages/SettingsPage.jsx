import React, { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { apiRequest } from '../services/api';
import StatusBadge from '../components/StatusBadge';
import { formatDateTime } from '../utils/format';

export default function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name || '');
  const [department, setDepartment] = useState(user?.department || '');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [sessions, setSessions] = useState([]);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');

  async function loadSessions() {
    const rows = await apiRequest('/auth/sessions');
    setSessions(rows);
  }

  useEffect(() => {
    loadSessions().catch(() => {});
  }, []);

  async function handleProfileSave(e) {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      await apiRequest('/users/me', {
        method: 'PATCH',
        body: JSON.stringify({ full_name: fullName, department }),
      });
      await refreshUser();
      setMessage('Profile updated.');
    } catch (err) {
      setError(err.message || 'Failed to update profile');
    }
  }

  async function handlePasswordSave(e) {
    e.preventDefault();
    setError('');
    setMessage('');
    try {
      await apiRequest('/auth/change-password', {
        method: 'POST',
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      });
      setCurrentPassword('');
      setNewPassword('');
      setMessage('Password updated.');
    } catch (err) {
      setError(err.message || 'Failed to update password');
    }
  }

  async function handleRevokeOthers() {
    setError('');
    setMessage('');
    try {
      const res = await apiRequest('/auth/sessions/revoke-others', { method: 'POST' });
      setMessage(`Revoked ${res.revoked_count} other session(s).`);
      await loadSessions();
    } catch (err) {
      setError(err.message || 'Failed to revoke sessions');
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Settings</h1>
          <p>Manage profile details, security credentials, and active JWT sessions.</p>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {message && <div className="alert alert-success">{message}</div>}

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Profile Preferences</h2>
          </div>
          <form onSubmit={handleProfileSave}>
            <div className="form-group">
              <label className="form-label" htmlFor="profEmail">
                Email
              </label>
              <input id="profEmail" className="input mono" value={user?.email || ''} disabled />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="profName">
                Full Name
              </label>
              <input
                id="profName"
                className="input"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="profDept">
                Department
              </label>
              <input
                id="profDept"
                className="input"
                value={department}
                onChange={(e) => setDepartment(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-primary">
              Save Profile
            </button>
          </form>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Security &amp; Password</h2>
          </div>
          <form onSubmit={handlePasswordSave}>
            <div className="form-group">
              <label className="form-label" htmlFor="curPw">
                Current Password
              </label>
              <input
                id="curPw"
                type="password"
                className="input"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="newPw">
                New Password (min 8 chars)
              </label>
              <input
                id="newPw"
                type="password"
                minLength={8}
                className="input"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
              />
            </div>
            <button type="submit" className="btn btn-primary">
              Update Password
            </button>
          </form>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Active &amp; Recent Sessions</h2>
          <button type="button" className="btn btn-secondary btn-sm" onClick={handleRevokeOthers}>
            Revoke Other Sessions
          </button>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Session ID</th>
                <th>Token JTI</th>
                <th>IP Address</th>
                <th>Status</th>
                <th>Created</th>
                <th>Expires</th>
              </tr>
            </thead>
            <tbody>
              {sessions.map((s) => (
                <tr key={s.id}>
                  <td className="mono">#{s.id}</td>
                  <td className="mono">{s.jti.slice(0, 14)}...</td>
                  <td className="mono">{s.ip_address || '127.0.0.1'}</td>
                  <td>
                    <StatusBadge status={s.is_revoked ? 'reversed' : 'active'} />
                  </td>
                  <td style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                    {formatDateTime(s.created_at)}
                  </td>
                  <td style={{ fontSize: 12, color: 'var(--text-muted)' }}>
                    {formatDateTime(s.expires_at)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
