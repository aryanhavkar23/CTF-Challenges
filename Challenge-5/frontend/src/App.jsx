import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider, useAuth } from "./context/AuthContext";
import ChallengeCenterPage from "./pages/ChallengeCenterPage";
import CustomersPage from "./pages/CustomersPage";
import DashboardPage from "./pages/DashboardPage";
import DirectoryPage from "./pages/DirectoryPage";
import LeadsPage from "./pages/LeadsPage";
import LoginPage from "./pages/LoginPage";
import ReportsPage from "./pages/ReportsPage";
import SettingsPage from "./pages/SettingsPage";
import TemplatesPage from "./pages/TemplatesPage";
import UpcomingModulePage from "./pages/UpcomingModulePage";

function ProtectedLayout({ children }) {
  return (
    <ProtectedRoute>
      <Layout>{children}</Layout>
    </ProtectedRoute>
  );
}

function RoleHomePage() {
  const { user } = useAuth();
  if (user?.role?.name === "CTF_PARTICIPANT") {
    return <Navigate to="/customers" replace />;
  }
  return <DashboardPage />;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/"
            element={
              <ProtectedLayout>
                <RoleHomePage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/customers"
            element={
              <ProtectedLayout>
                <CustomersPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/challenges"
            element={
              <ProtectedLayout>
                <ChallengeCenterPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/settings"
            element={
              <ProtectedLayout>
                <SettingsPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/leads"
            element={
              <ProtectedLayout>
                <LeadsPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/pipeline"
            element={
              <ProtectedLayout>
                <UpcomingModulePage
                  title="Sales Pipeline"
                  stageLabel="Upcoming"
                  description="Track deal stages and revenue forecasting."
                />
              </ProtectedLayout>
            }
          />
          <Route
            path="/templates"
            element={
              <ProtectedLayout>
                <TemplatesPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/reports"
            element={
              <ProtectedLayout>
                <ReportsPage />
              </ProtectedLayout>
            }
          />
          <Route
            path="/directory"
            element={
              <ProtectedLayout>
                <DirectoryPage />
              </ProtectedLayout>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
