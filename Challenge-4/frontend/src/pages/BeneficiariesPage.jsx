import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiRequest } from '../services/api';

export default function BeneficiariesPage() {
  const [beneficiaries, setBeneficiaries] = useState([]);
  const [name, setName] = useState('');
  const [accountNumber, setAccountNumber] = useState('');
  const [bankLabel, setBankLabel] = useState('Black Ledger Internal');
  const [nickname, setNickname] = useState('');
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  async function loadBeneficiaries() {
    const rows = await apiRequest('/beneficiaries');
    setBeneficiaries(rows);
  }

  useEffect(() => {
    loadBeneficiaries().catch((err) => setError(err.message || 'Failed to load beneficiaries'));
  }, []);

  async function handleAdd(e) {
    e.preventDefault();
    setError('');
    setSuccess('');
    try {
      await apiRequest('/beneficiaries', {
        method: 'POST',
        body: JSON.stringify({
          name,
          account_number: accountNumber,
          bank_label: bankLabel,
          nickname: nickname || null,
        }),
      });
      setName('');
      setAccountNumber('');
      setNickname('');
      setSuccess('Beneficiary added.');
      await loadBeneficiaries();
    } catch (err) {
      setError(err.message || 'Could not add beneficiary');
    }
  }

  async function handleDelete(id) {
    setError('');
    setSuccess('');
    try {
      await apiRequest(`/beneficiaries/${id}`, { method: 'DELETE' });
      await loadBeneficiaries();
    } catch (err) {
      setError(err.message || 'Could not remove beneficiary');
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Beneficiaries</h1>
          <p>Manage trusted recipient accounts for recurring treasury transfers.</p>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {success && <div className="alert alert-success">{success}</div>}

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Saved Beneficiaries</h2>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Account Number</th>
                  <th>Institution</th>
                  <th style={{ textAlign: 'right' }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {beneficiaries.map((b) => (
                  <tr key={b.id}>
                    <td>
                      <div style={{ fontWeight: 500 }}>{b.name}</div>
                      {b.nickname && (
                        <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{b.nickname}</div>
                      )}
                    </td>
                    <td className="mono">{b.account_number}</td>
                    <td style={{ color: 'var(--text-secondary)' }}>{b.bank_label}</td>
                    <td style={{ textAlign: 'right', whiteSpace: 'nowrap' }}>
                      <Link
                        to={`/transfers?to=${encodeURIComponent(b.account_number)}`}
                        className="btn btn-secondary btn-sm"
                        style={{ marginRight: 6 }}
                      >
                        Transfer
                      </Link>
                      <button
                        type="button"
                        className="btn btn-danger btn-sm"
                        onClick={() => handleDelete(b.id)}
                      >
                        Remove
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Add Beneficiary</h2>
          </div>
          <form onSubmit={handleAdd}>
            <div className="form-group">
              <label className="form-label" htmlFor="benName">
                Recipient Name
              </label>
              <input
                id="benName"
                type="text"
                className="input"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="benAccount">
                Account Number
              </label>
              <input
                id="benAccount"
                type="text"
                className="input mono"
                value={accountNumber}
                onChange={(e) => setAccountNumber(e.target.value)}
                placeholder="BL-OPS-0001"
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="benBank">
                Institution Label
              </label>
              <input
                id="benBank"
                type="text"
                className="input"
                value={bankLabel}
                onChange={(e) => setBankLabel(e.target.value)}
                required
              />
            </div>
            <div className="form-group">
              <label className="form-label" htmlFor="benNick">
                Nickname (Optional)
              </label>
              <input
                id="benNick"
                type="text"
                className="input"
                value={nickname}
                onChange={(e) => setNickname(e.target.value)}
              />
            </div>
            <button type="submit" className="btn btn-primary">
              Save Beneficiary
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
