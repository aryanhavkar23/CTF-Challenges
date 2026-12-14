import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowUpRight } from 'lucide-react';
import { apiRequest } from '../services/api';
import StatusBadge from '../components/StatusBadge';
import { formatCurrency, formatDateTime } from '../utils/format';

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest('/dashboard')
      .then(setData)
      .catch((err) => setError(err.message || 'Failed to load dashboard'));
  }, []);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (!data) return <div className="card">Loading treasury overview...</div>;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Treasury Overview</h1>
          <p>Real-time consolidated balances, ledger movements, and operational activity.</p>
        </div>
        <Link to="/transfers" className="btn btn-primary">
          <span>Quick Transfer</span>
          <ArrowUpRight size={16} />
        </Link>
      </div>

      <div className="grid-4" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="stat-label">Total Consolidated Balance</div>
          <div className="stat-value">{formatCurrency(data.total_balance, data.currency)}</div>
          <div className="stat-sub">{data.accounts.length} active accounts</div>
        </div>
        <div className="card">
          <div className="stat-label">Total Transactions</div>
          <div className="stat-value">{data.stats.total_transactions}</div>
          <div className="stat-sub">{data.stats.completed_count} completed</div>
        </div>
        <div className="card">
          <div className="stat-label">Pending Queue</div>
          <div className="stat-value">{data.stats.pending_count}</div>
          <div className="stat-sub">Awaiting settlement</div>
        </div>
        <div className="card">
          <div className="stat-label">Gross Volume</div>
          <div className="stat-value">{formatCurrency(data.stats.total_volume, data.currency)}</div>
          <div className="stat-sub">Simulated ledger volume</div>
        </div>
      </div>

      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Account Summary</h2>
            <Link to="/accounts" className="btn btn-secondary btn-sm">
              View all
            </Link>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Account</th>
                  <th>Type</th>
                  <th>Status</th>
                  <th style={{ textAlign: 'right' }}>Balance</th>
                </tr>
              </thead>
              <tbody>
                {data.accounts.map((acct) => (
                  <tr key={acct.id}>
                    <td>
                      <Link to={`/accounts/${acct.id}`} style={{ fontWeight: 500 }}>
                        {acct.account_name}
                      </Link>
                      <div className="mono" style={{ fontSize: 11, color: 'var(--text-muted)' }}>
                        {acct.account_number}
                      </div>
                    </td>
                    <td style={{ textTransform: 'capitalize' }}>{acct.account_type}</td>
                    <td>
                      <StatusBadge status={acct.status} />
                    </td>
                    <td className="mono" style={{ textAlign: 'right', fontWeight: 600 }}>
                      {formatCurrency(acct.balance, acct.currency)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <h2 className="card-title">Recent Activity</h2>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Event</th>
                  <th>Details</th>
                  <th>Time</th>
                </tr>
              </thead>
              <tbody>
                {data.recent_activity.map((ev) => (
                  <tr key={ev.id}>
                    <td className="mono" style={{ fontSize: 12 }}>
                      {ev.action}
                    </td>
                    <td style={{ color: 'var(--text-secondary)', fontSize: 12 }}>
                      {ev.details || '—'}
                    </td>
                    <td style={{ color: 'var(--text-muted)', fontSize: 12, whiteSpace: 'nowrap' }}>
                      {formatDateTime(ev.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="card">
        <div className="card-header">
          <h2 className="card-title">Recent Transactions</h2>
          <Link to="/transactions" className="btn btn-secondary btn-sm">
            Full ledger
          </Link>
        </div>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Reference</th>
                <th>From</th>
                <th>To</th>
                <th>Type</th>
                <th>Status</th>
                <th style={{ textAlign: 'right' }}>Amount</th>
                <th>Date</th>
              </tr>
            </thead>
            <tbody>
              {data.recent_transactions.map((tx) => (
                <tr key={tx.id}>
                  <td>
                    <Link to={`/transactions/${tx.id}`} className="mono" style={{ color: 'var(--accent)' }}>
                      {tx.reference_id}
                    </Link>
                  </td>
                  <td className="mono">{tx.source_account_number}</td>
                  <td className="mono">{tx.destination_account_number}</td>
                  <td style={{ textTransform: 'capitalize' }}>{tx.transaction_type}</td>
                  <td>
                    <StatusBadge status={tx.status} />
                  </td>
                  <td className="mono" style={{ textAlign: 'right' }}>
                    {formatCurrency(tx.amount, tx.currency)}
                  </td>
                  <td style={{ color: 'var(--text-muted)', fontSize: 12 }}>
                    {formatDateTime(tx.created_at)}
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
