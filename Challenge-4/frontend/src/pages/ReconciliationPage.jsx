import React, { useEffect, useState } from 'react';
import { apiRequest } from '../services/api';
import StatusBadge from '../components/StatusBadge';
import { formatCurrency, formatDateTime } from '../utils/format';

export default function ReconciliationPage() {
  const [records, setRecords] = useState([]);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiRequest('/reconciliation')
      .then(setRecords)
      .catch((err) => setError(err.message || 'Failed to load reconciliation records'))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Reconciliation</h1>
          <p>
            Internal ledger integrity monitor comparing account balances against double-entry ledger
            records and transaction states.
          </p>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="card">
        {loading ? (
          <div>Loading reconciliation ledger...</div>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Record</th>
                  <th>Account</th>
                  <th>Transaction</th>
                  <th style={{ textAlign: 'right' }}>Account Balance</th>
                  <th style={{ textAlign: 'right' }}>Ledger Computed</th>
                  <th style={{ textAlign: 'right' }}>Discrepancy</th>
                  <th>Status</th>
                  <th>Notes</th>
                  <th>Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {records.length === 0 ? (
                  <tr>
                    <td colSpan={9} style={{ textAlign: 'center', color: 'var(--text-muted)' }}>
                      No reconciliation records found.
                    </td>
                  </tr>
                ) : (
                  records.map((r) => (
                    <tr key={r.id}>
                      <td className="mono">#{r.id}</td>
                      <td className="mono">{r.account_number || `ACCT-${r.account_id}`}</td>
                      <td className="mono">{r.transaction_id ? `TX-${r.transaction_id}` : '—'}</td>
                      <td className="mono" style={{ textAlign: 'right' }}>
                        {formatCurrency(r.expected_balance)}
                      </td>
                      <td className="mono" style={{ textAlign: 'right' }}>
                        {formatCurrency(r.ledger_computed_balance)}
                      </td>
                      <td
                        className="mono"
                        style={{
                          textAlign: 'right',
                          color:
                            Number(r.discrepancy_amount) !== 0
                              ? 'var(--danger)'
                              : 'var(--text-secondary)',
                        }}
                      >
                        {formatCurrency(r.discrepancy_amount)}
                      </td>
                      <td>
                        <StatusBadge status={r.status} />
                      </td>
                      <td style={{ color: 'var(--text-secondary)', fontSize: 12 }}>
                        {r.notes || '—'}
                      </td>
                      <td style={{ color: 'var(--text-muted)', fontSize: 12 }}>
                        {formatDateTime(r.created_at)}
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
