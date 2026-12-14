import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import ProtectedRoute from './components/ProtectedRoute';
import Layout from './components/Layout';
import LoginPage from './pages/LoginPage';
import DashboardPage from './pages/DashboardPage';
import AccountsPage from './pages/AccountsPage';
import AccountDetailsPage from './pages/AccountDetailsPage';
import TransfersPage from './pages/TransfersPage';
import TransactionResultPage from './pages/TransactionResultPage';
import TransactionHistoryPage from './pages/TransactionHistoryPage';
import TransactionDetailsPage from './pages/TransactionDetailsPage';
import BeneficiariesPage from './pages/BeneficiariesPage';
import ReconciliationPage from './pages/ReconciliationPage';
import SettingsPage from './pages/SettingsPage';
import AccessDeniedPage from './pages/AccessDeniedPage';

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/"
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DashboardPage />} />
            <Route path="accounts" element={<AccountsPage />} />
            <Route path="accounts/:id" element={<AccountDetailsPage />} />
            <Route path="transfers" element={<TransfersPage />} />
            <Route path="transfers/result" element={<TransactionResultPage />} />
            <Route path="transactions" element={<TransactionHistoryPage />} />
            <Route path="transactions/:id" element={<TransactionDetailsPage />} />
            <Route path="beneficiaries" element={<BeneficiariesPage />} />
            <Route path="reconciliation" element={<ReconciliationPage />} />
            <Route path="settings" element={<SettingsPage />} />
            <Route path="access-denied" element={<AccessDeniedPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
