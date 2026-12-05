import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Navbar } from './components/Navbar';
import { Sidebar } from './components/Sidebar';
import { Login } from './pages/Login';
import { Dashboard } from './pages/Dashboard';
import { Shipments } from './pages/Shipments';
import { RescueCenter } from './pages/RescueCenter';
import { DatasetAnalyzer } from './pages/DatasetAnalyzer';
import { EsgLedger } from './pages/EsgLedger';

const ProtectedLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, isLoading } = useAuth();
  if (isLoading) {
    return (
      <div className="min-h-screen bg-[#070B14] flex items-center justify-center font-mono text-xs text-cyan-300">
        INITIALIZING COLDGUARD AI CONTROL ROOM...
      </div>
    );
  }
  if (!user) return <Navigate to="/login" replace />;
  return (
    <div className="min-h-screen bg-[#070B14] text-slate-100 flex flex-col">
      <Navbar />
      <div className="flex flex-1 min-h-0">
        <Sidebar />
        <main className="flex-1 p-5 overflow-y-auto">{children}</main>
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
          <Route path="/shipments/:id" element={<ProtectedLayout><Shipments /></ProtectedLayout>} />
          <Route path="/rescue" element={<ProtectedLayout><RescueCenter /></ProtectedLayout>} />
          <Route path="/analytics" element={<ProtectedLayout><DatasetAnalyzer /></ProtectedLayout>} />
          <Route path="/esg" element={<ProtectedLayout><EsgLedger /></ProtectedLayout>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
