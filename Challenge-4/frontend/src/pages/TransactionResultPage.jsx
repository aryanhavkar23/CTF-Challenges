import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import StatusBadge from '../components/StatusBadge';
import { formatCurrency, formatDateTime } from '../utils/format';

export default function TransactionResultPage() {
  const location = useLocation();
  const tx = location.state?.transaction;

  if (!tx) {
    return (
      <div className="card">
        <h2 className="card-title" style={{ marginBottom: 10 }}>
          No Transfer Receipt Available
        </h2>
        <p style={{ color: 'var(--text-secondary)', marginBottom: 16 }}>
          Submit a new transfer or inspect completed operations in Transaction History.
        </p>
        <Link to="/transfers" className="btn btn-primary">
          New Transfer
        </Link>
      </div>
    );
  }

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Transfer Confirmation</h1>
          <p className="mono">{tx.reference_id}</p>
        </div>
        <StatusBadge status={tx.status} />
      </div>

      <div className="card" style={{ maxWidth: 640 }}>
        <div className="grid-2" style={{ marginBottom: 18 }}>
          <div>
            <div className="stat-label">Source Account</div>
            <div className="mono" style={{ marginTop: 4 }}>
              {tx.source_account_number}
            </div>
          </div>
          <div>
            <div className="stat-label">Destination Account</div>
            <div className="mono" style={{ marginTop: 4 }}>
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
            <div className="stat-label">Timestamp</div>
            <div style={{ marginTop: 8, color: 'var(--text-secondary)' }}>
              {formatDateTime(tx.created_at)}
            </div>
          </div>
        </div>

        <div style={{ marginBottom: 20 }}>
          <div className="stat-label">Description</div>
          <div style={{ marginTop: 4 }}>{tx.description || '—'}</div>
        </div>

        <div style={{ display: 'flex', gap: 10 }}>
          <Link to={`/transactions/${tx.id}`} className="btn btn-primary">
            View Transaction Details
          </Link>
          <Link to="/transfers" className="btn btn-secondary">
            Another Transfer
          </Link>
        </div>
      </div>
    </div>
  );
}
