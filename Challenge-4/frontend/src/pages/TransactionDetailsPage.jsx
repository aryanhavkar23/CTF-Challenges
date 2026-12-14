import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { apiRequest } from '../services/api';
import StatusBadge from '../components/StatusBadge';
import { formatCurrency, formatDateTime } from '../utils/format';

export default function TransactionDetailsPage() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [detail, setDetail] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest(`/transactions/${id}/detail`)
      .then(setDetail)
      .catch((err) => {
        if (err.status === 403) {
          navigate('/access-denied', { replace: true });
          return;
        }
        setError(err.message || 'Failed to load transaction');
      });
  }, [id, navigate]);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!detail) return <div className="card">Loading transaction record...</div>;

  const { transaction: tx, ledger_entries: entries } = detail;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Transaction #{tx.id}</h1>
          <p className="mono">{tx.reference_id}</p>
        </div>
        <Link to="/transactions" className="btn btn-secondary">
          Back to History
        </Link>
      </div>

      <div className="card" style={{ marginBottom: 20 }}>
        <div className="grid-4">
          <div>
            <div className="stat-label">Sender</div>
            <div className="mono" style={{ marginTop: 6 }}>
              {tx.source_account_number}
            </div>
          </div>
          <div>
            <div className="stat-label">Receiver</div>
            <div className="mono" style={{ marginTop: 6 }}>
              {tx.destination_account_number}
            </div>
          </div>
          <div>
            <div className="stat-label">Amount</div>
            <div className="stat-value" style={{ fontSize: 20 }}>
              {formatCurrency(tx.amount, tx.currency)}
            </div>
          </div>
          <div>
            <div className="stat-label">Status</div>
            <div style={{ marginTop: 8 }}>
              <StatusBadge status={tx.status} />
            </div>
          </div>
        </div>

        <div style={{ marginTop: 18, paddingTop: 16, borderTop: '1px solid var(--border-subtle)' }}>
          <div className="stat-label">Description</div>
          <div style={{ marginTop: 4 }}>{tx.description || '—'}</div>
          <div style={{ marginTop: 8, fontSize: 12, color: 'var(--text-muted)' }}>
            Created {formatDateTime(tx.created_at)} · Updated {formatDateTime(tx.updated_at)}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Associated Ledger Entries</h2>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Entry ID</th>
                <th>Account ID</th>
                <th>Entry Type</th>
                <th style={{ textAlign: 'right' }}>Amount</th>
                <th style={{ textAlign: 'right' }}>Balance After</th>
                <th>Note</th>
              </tr>
            </thead>
            <tbody>
              {entries.length === 0 ? (
                <tr>
                  <td colSpan={6} style={{ textAlign: 'center', color: 'var(--text-muted)' }}>
                    No ledger entries recorded for this transaction.
                  </td>
                </tr>
              ) : (
                entries.map((e) => (
                  <tr key={e.id}>
                    <td className="mono">#{e.id}</td>
                    <td className="mono">ACCT-{e.account_id}</td>
                    <td>
                      <StatusBadge status={e.entry_type} />
                    </td>
                    <td className="mono" style={{ textAlign: 'right' }}>
                      {formatCurrency(e.amount, tx.currency)}
                    </td>
                    <td className="mono" style={{ textAlign: 'right' }}>
                      {formatCurrency(e.balance_after, tx.currency)}
                    </td>
                    <td style={{ color: 'var(--text-secondary)' }}>{e.note || '—'}</td>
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
