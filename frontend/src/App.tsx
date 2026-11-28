import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import * as NavbarMod from './components/Navbar';
import * as SidebarMod from './components/Sidebar';
import * as LoginMod from './pages/Login';
import * as DashboardMod from './pages/Dashboard';
import * as ShipmentsMod from './pages/Shipments';

const Navbar = (NavbarMod as any).Navbar || (NavbarMod as any).default;
const Sidebar = (SidebarMod as any).Sidebar || (SidebarMod as any).default;
const Login = (LoginMod as any).Login || (LoginMod as any).default;
const Dashboard = (DashboardMod as any).Dashboard || (DashboardMod as any).default;
const Shipments = (ShipmentsMod as any).Shipments || (ShipmentsMod as any).default;

const ProtectedLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, isLoading } = useAuth();
  if (isLoading) return <div className="p-8 text-slate-600">Loading ColdGuard AI...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return (
    <div className="min-h-screen bg-slate-50 flex flex-col">
      <Navbar />
      <div className="flex flex-1">
        <Sidebar />
        <main className="flex-1 p-6 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
};

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/" element={<ProtectedLayout><Dashboard /></ProtectedLayout>} />
          <Route path="/shipments" element={<ProtectedLayout><Shipments /></ProtectedLayout>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}


