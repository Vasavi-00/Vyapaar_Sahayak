import { Routes, Route, Navigate } from "react-router-dom";

import LandingPage from "./pages/LandingPage";
import AuthPage from "./pages/AuthPage";
import Dashboard from "./pages/Dashboard";
import BusinessProfile from "./pages/BusinessProfile";
import GovernmentServices from "./pages/GovernmentServices";
import ServiceDetails from "./pages/ServiceDetails";
import EligibilityResults from "./pages/EligibilityResults";
import DocumentChecklist from "./pages/DocumentChecklist";
import Applications from "./pages/Applications";
import AssistantPage from "./pages/AssistantPage";
import ConversationHistory from "./pages/ConversationHistory";
import Notifications from "./pages/Notifications";
import Settings from "./pages/Settings";
import AdminDashboard from "./pages/AdminDashboard";

import ProtectedRoute from "./components/ProtectedRoute";

function App() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/login" element={<AuthPage initialMode="login" />} />
      <Route path="/register" element={<AuthPage initialMode="register" />} />

      <Route element={<ProtectedRoute />}>
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/assistant" element={<AssistantPage />} />
        <Route path="/conversations" element={<ConversationHistory />} />
        <Route path="/business-profile" element={<BusinessProfile />} />
        <Route path="/government-services" element={<GovernmentServices />} />
        <Route path="/government-services/:slug" element={<ServiceDetails />} />
        <Route path="/eligibility" element={<EligibilityResults />} />
        <Route path="/documents" element={<DocumentChecklist />} />
        <Route path="/applications" element={<Applications />} />
        <Route path="/notifications" element={<Notifications />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="/admin-dashboard" element={<AdminDashboard />} />
      </Route>

      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  );
}

export default App;
