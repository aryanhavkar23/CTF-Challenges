import React from 'react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  ArrowLeftRight,
  Building2,
  GitCompareArrows,
  LayoutDashboard,
  ListOrdered,
  LogOut,
  Settings,
  Users,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const NAV_ITEMS = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/accounts', label: 'Accounts', icon: Building2 },
  { to: '/transfers', label: 'Transfers', icon: ArrowLeftRight },
  { to: '/transactions', label: 'Transactions', icon: ListOrdered },
  { to: '/beneficiaries', label: 'Beneficiaries', icon: Users },
  { to: '/reconciliation', label: 'Reconciliation', icon: GitCompareArrows },
  { to: '/settings', label: 'Settings', icon: Settings },
];

const TITLES = {
  '/': 'Overview',
  '/accounts': 'Accounts',
  '/transfers': 'Transfers',
  '/transfers/result': 'Transaction Result',
  '/transactions': 'Transactions',
  '/beneficiaries': 'Beneficiaries',
  '/reconciliation': 'Reconciliation',
  '/settings': 'Settings',
  '/access-denied': 'Access Denied',
};

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const currentTitle =
    TITLES[location.pathname] ||
    (location.pathname.startsWith('/accounts/')
      ? 'Account Details'
      : location.pathname.startsWith('/transactions/')
      ? 'Transaction Details'
      : 'BLACK LEDGER');

  async function handleLogout() {
    await logout();
    navigate('/login');
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">BL</div>
          <div>
            <div className="brand-title">BLACK LEDGER</div>
            <div className="brand-subtitle">Treasury Operations</div>
          </div>
        </div>

        <nav className="nav-list">
          {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) => `nav-link${isActive ? ' active' : ''}`}
            >
              <Icon size={16} />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div style={{ fontSize: 12, color: 'var(--text-muted)', padding: '0 6px' }}>
            {user?.full_name}
            <div style={{ fontSize: 11 }}>{user?.department || 'Corporate Finance'}</div>
          </div>
          <button type="button" className="btn btn-secondary btn-sm" onClick={handleLogout}>
            <LogOut size={14} />
            <span>Sign out</span>
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-title">{currentTitle}</div>
          <div className="topbar-user">
            <span className="mono">{user?.email}</span>
            <span className="badge badge-neutral">{user?.role}</span>
          </div>
        </header>

        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
