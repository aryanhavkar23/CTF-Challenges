import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { apiRequest } from '../services/api';
import StatusBadge from '../components/StatusBadge';
import { formatCurrency } from '../utils/format';

export default function AccountsPage() {
  const [accounts, setAccounts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest('/accounts')
      .then(setAccounts)
      .catch((err) => setError(err.message || 'Failed to load accounts'))
      .finally(() => setLoading(false));
  }, []);

  if (error) return <div className="alert alert-error">{error}</div>;
  if (loading) return <div className="card">Loading accounts...</div>;

  return (
    <div>
      <div className="page-header">
        <div>
          <h1>Accounts</h1>
          <p>Managed corporate accounts, currency balances, and operational status.</p>
        </div>
        <Link to="/transfers" className="btn btn-primary">
          Initiate Transfer
        </Link>
      </div>

      <div className="card">
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Account Number</th>
                <th>Account Name</th>
                <th>Type</th>
                <th>Currency</th>
                <th>Status</th>
                <th style={{ textAlign: 'right' }}>Current Balance</th>
                <th style={{ textAlign: 'right' }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {accounts.map((acct) => (
                <tr key={acct.id}>
                  <td className="mono">{acct.account_number}</td>
                  <td style={{ fontWeight: 500 }}>{acct.account_name}</td>
                  <td style={{ textTransform: 'capitalize' }}>{acct.account_type}</td>
                  <td className="mono">{acct.currency}</td>
                  <td>
                    <StatusBadge status={acct.status} />
                  </td>
                  <td className="mono" style={{ textAlign: 'right', fontWeight: 600 }}>
                    {formatCurrency(acct.balance, acct.currency)}
                  </td>
                  <td style={{ textAlign: 'right' }}>
                    <Link to={`/accounts/${acct.id}`} className="btn btn-secondary btn-sm">
                      Details
                    </Link>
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
