import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiRequest } from '../services/api';
import StatusBadge from '../components/StatusBadge';
import { formatCurrency, formatDateTime } from '../utils/format';

export default function TransactionHistoryPage() {
  const [transactions, setTransactions] = useState([]);
  const [statusFilter, setStatusFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [search, setSearch] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const loadTransactions = useCallback(() => {
    setLoading(true);
    const params = new URLSearchParams();
    if (statusFilter) params.set('status', statusFilter);
    if (typeFilter) params.set('transaction_type', typeFilter);
    if (search.trim()) params.set('search', search.trim());
    const qs = params.toString() ? `?${params.toString()}` : '';

    apiRequest(`/transactions${qs}`)
      .then(setTransactions)
      .catch((err) => setError(err.message || 'Failed to load transactions'))
      .finally(() => setLoading(false));
  }, [statusFilter, typeFilter, search]);

  useEffect(() => {
    loadTransactions();
  }, [loadTransactions]);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Transaction History</h1>
          <p>Complete ledger of incoming and outgoing simulated transfers.</p>
        </div>
      </div>

      <div className="card" style={{ marginBottom: 18 }}>
        <div className="grid-4" style={{ alignItems: 'end' }}>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="txSearch">
              Search Reference / Description
            </label>
            <input
              id="txSearch"
              type="text"
              className="input"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="TX-2026..."
            />
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="txStatus">
              Status
            </label>
            <select
              id="txStatus"
              className="select"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All statuses</option>
              <option value="completed">Completed</option>
              <option value="pending">Pending</option>
              <option value="processing">Processing</option>
              <option value="failed">Failed</option>
              <option value="reversed">Reversed</option>
            </select>
          </div>
          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="txType">
              Type
            </label>
            <select
              id="txType"
              className="select"
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
            >
              <option value="">All types</option>
              <option value="transfer">Transfer</option>
              <option value="funding">Funding</option>
              <option value="payment">Payment</option>
              <option value="adjustment">Adjustment</option>
            </select>
          </div>
          <div>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                setSearch('');
                setStatusFilter('');
                setTypeFilter('');
              }}
            >
              Reset Filters
            </button>
          </div>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        {loading ? (
          <div>Loading transactions...</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Date &amp; Time</th>
                  <th>Sender</th>
                  <th>Receiver</th>
                  <th style={{ textAlign: 'right' }}>Amount</th>
                  <th>Type</th>
                  <th>Status</th>
                  <th>Reference</th>
                  <th style={{ textAlign: 'right' }}>Action</th>
                </tr>
              </thead>
              <tbody>
                {transactions.length === 0 ? (
                  <tr>
                    <td colSpan={9} style={{ textAlign: 'center', color: 'var(--text-muted)' }}>
                      No matching transactions found.
                    </td>
                  </tr>
                ) : (
                  transactions.map((tx) => (
                    <tr key={tx.id}>
                      <td className="mono">#{tx.id}</td>
                      <td style={{ fontSize: 12, color: 'var(--text-muted)', whiteSpace: 'nowrap' }}>
                        {formatDateTime(tx.created_at)}
                      </td>
                      <td className="mono">{tx.source_account_number}</td>
                      <td className="mono">{tx.destination_account_number}</td>
                      <td className="mono" style={{ textAlign: 'right', fontWeight: 600 }}>
                        {formatCurrency(tx.amount, tx.currency)}
                      </td>
                      <td style={{ textTransform: 'capitalize' }}>{tx.transaction_type}</td>
                      <td>
                        <StatusBadge status={tx.status} />
                      </td>
                      <td className="mono">{tx.reference_id}</td>
                      <td style={{ textAlign: 'right' }}>
                        <Link to={`/transactions/${tx.id}`} className="btn btn-secondary btn-sm">
                          Inspect
                        </Link>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
