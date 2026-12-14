import React from 'react';

const STATUS_CLASS = {
  active: 'badge-success',
  completed: 'badge-success',
  balanced: 'badge-success',
  pending: 'badge-warning',
  processing: 'badge-warning',
  restricted: 'badge-warning',
  mismatch: 'badge-danger',
  failed: 'badge-danger',
  reversed: 'badge-danger',
  frozen: 'badge-danger',
};

export default function StatusBadge({ status }) {
  const normalized = (status || 'unknown').toLowerCase();
  const cls = STATUS_CLASS[normalized] || 'badge-neutral';
  return <span className={`badge ${cls}`}>{normalized.replace(/_/g, ' ')}</span>;
}
