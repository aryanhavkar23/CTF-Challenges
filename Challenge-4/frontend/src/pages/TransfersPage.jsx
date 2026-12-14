import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { apiRequest } from '../services/api';
import { formatCurrency } from '../utils/format';

export default function TransfersPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [accounts, setAccounts] = useState([]);
  const [beneficiaries, setBeneficiaries] = useState([]);
  const [sourceId, setSourceId] = useState('');
  const [destAccountNumber, setDestAccountNumber] = useState(searchParams.get('to') || '');
  const [amount, setAmount] = useState('');
  const [description, setDescription] = useState('');
  const [referenceId, setReferenceId] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    Promise.all([apiRequest('/accounts'), apiRequest('/beneficiaries')])
      .then(([accts, bens]) => {
        setAccounts(accts);
        if (accts.length > 0) {
          setSourceId(String(accts[0].id));
        }
        setBeneficiaries(bens);
      })
      .catch((err) => setError(err.message || 'Failed to load transfer prerequisites'));
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    setError('');
    const numericAmount = Number(amount);
    if (!Number.isFinite(numericAmount) || numericAmount <= 0) {
      setError('Amount must be greater than zero.');
      return;
    }

    setSubmitting(true);
    try {
      const result = await apiRequest('/transfers', {
        method: 'POST',
        body: JSON.stringify({
          source_account_id: Number(sourceId),
          destination_account_number: destAccountNumber.trim(),
          amount: numericAmount.toFixed(2),
          description: description.trim() || null,
          reference_id: referenceId.trim() || null,
        }),
      });
      navigate('/transfers/result', { state: { transaction: result } });
    } catch (err) {
      setError(err.message || 'Transfer failed');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Transfers</h1>
          <p>Execute simulated internal ledger transfers between Black Ledger accounts.</p>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">New Transfer Order</h2>
          </div>

          {error && <div className="alert alert-error">{error}</div>}

          <form onSubmit={handleSubmit}>
            <div className="form-group">
              <label className="form-label" htmlFor="sourceAccount">
                Source Account
              </label>
              <select
                id="sourceAccount"
                className="select"
                value={sourceId}
                onChange={(e) => setSourceId(e.target.value)}
                required
              >
                {accounts.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.account_name} ({a.account_number}) — {formatCurrency(a.balance, a.currency)}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="beneficiarySelect">
                Select Saved Beneficiary (Optional)
              </label>
              <select
                id="beneficiarySelect"
                className="select"
                value=""
                onChange={(e) => {
                  if (e.target.value) setDestAccountNumber(e.target.value);
                }}
              >
                <option value="">Choose beneficiary...</option>
                {beneficiaries.map((b) => (
                  <option key={b.id} value={b.account_number}>
                    {b.name} ({b.account_number})
                  </option>
                ))}
              </select>
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="destAccountNumber">
                Destination Account Number
              </label>
              <input
                id="destAccountNumber"
                type="text"
                className="input mono"
                value={destAccountNumber}
                onChange={(e) => setDestAccountNumber(e.target.value)}
                placeholder="BL-SAV-1003"
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="amount">
                Amount (USD)
              </label>
              <input
                id="amount"
                type="number"
                step="0.01"
                min="0.01"
                className="input mono"
                value={amount}
                onChange={(e) => setAmount(e.target.value)}
                placeholder="0.00"
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="referenceId">
                Reference ID (Optional)
              </label>
              <input
                id="referenceId"
                type="text"
                className="input mono"
                value={referenceId}
                onChange={(e) => setReferenceId(e.target.value)}
                placeholder="Auto-generated if blank"
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="description">
                Description
              </label>
              <input
                id="description"
                type="text"
                className="input"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Settlement or treasury allocation note"
              />
            </div>

            <button type="submit" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Submitting...' : 'Submit Transfer'}
            </button>
          </form>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Available Source Accounts</h2>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Account</th>
                  <th>Number</th>
                  <th style={{ textAlign: 'right' }}>Available</th>
                </tr>
              </thead>
              <tbody>
                {accounts.map((a) => (
                  <tr key={a.id}>
                    <td>{a.account_name}</td>
                    <td className="mono">{a.account_number}</td>
                    <td className="mono" style={{ textAlign: 'right', fontWeight: 600 }}>
                      {formatCurrency(a.balance, a.currency)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
