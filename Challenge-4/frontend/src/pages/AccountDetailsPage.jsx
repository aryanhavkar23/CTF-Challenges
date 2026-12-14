import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { apiRequest } from '../services/api';
import StatusBadge from '../components/StatusBadge';
import { formatCurrency, formatDateTime } from '../utils/format';

export default function AccountDetailsPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest(`/accounts/${id}/summary`)
      .then(setSummary)
      .catch((err) => {
        if (err.status === 403) {
          navigate('/access-denied', { replace: true });
          return;
        }
        setError(err.message || 'Failed to load account details');
      });
  }, [id, navigate]);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!summary) return <div className="card">Loading account summary...</div>;

  const { account, ledger_entries: entries } = summary;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>{account.account_name}</h1>
          <p className="mono">{account.account_number}</p>
        </div>
        <Link to="/accounts" className="btn btn-secondary">
          Back to Accounts
        </Link>
      </div>

      <div className="grid-4" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="stat-label">Current Balance</div>
          <div className="stat-value">{formatCurrency(account.balance, account.currency)}</div>
        </div>
        <div className="card">
          <div className="stat-label">Account Type</div>
          <div className="stat-value" style={{ fontSize: 18, textTransform: 'capitalize' }}>
            {account.account_type}
          </div>
        </div>
        <div className="card">
          <div className="stat-label">Currency</div>
          <div className="stat-value mono" style={{ fontSize: 18 }}>
            {account.currency}
          </div>
        </div>
        <div className="card">
          <div className="stat-label">Status</div>
          <div style={{ marginTop: 10 }}>
            <StatusBadge status={account.status} />
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Ledger Entries</h2>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Entry ID</th>
                <th>Transaction</th>
                <th>Type</th>
                <th style={{ textAlign: 'right' }}>Amount</th>
                <th style={{ textAlign: 'right' }}>Balance After</th>
                <th>Note</th>
                <th>Timestamp</th>
              </tr>
            </thead>
            <tbody>
              {entries.length === 0 ? (
                <tr>
                  <td colSpan={7} style={{ color: 'var(--text-muted)', textAlign: 'center' }}>
                    No ledger entries recorded.
                  </td>
                </tr>
              ) : (
                entries.map((entry) => (
                  <tr key={entry.id}>
                    <td className="mono">#{entry.id}</td>
                    <td>
                      <Link to={`/transactions/${entry.transaction_id}`} className="mono" style={{ color: 'var(--accent)' }}>
                        TX-{entry.transaction_id}
                      </Link>
                    </td>
                    <td>
                      <StatusBadge status={entry.entry_type} />
                    </td>
                    <td className="mono" style={{ textAlign: 'right' }}>
                      {formatCurrency(entry.amount, account.currency)}
                    </td>
                    <td className="mono" style={{ textAlign: 'right' }}>
                      {formatCurrency(entry.balance_after, account.currency)}
                    </td>
                    <td style={{ color: 'var(--text-secondary)' }}>{entry.note || '—'}</td>
                    <td style={{ color: 'var(--text-muted)', fontSize: 12 }}>
                      {formatDateTime(entry.created_at)}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
