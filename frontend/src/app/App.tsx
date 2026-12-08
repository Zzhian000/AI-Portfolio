import { lazy, Suspense } from "react";
import { Navigate, Route, Routes } from "react-router-dom";

const V2LoginPage = lazy(() =>
  import("../features/auth/V2LoginPage").then((module) => ({
    default: module.V2LoginPage,
  })),
);
const AppLayout = lazy(() =>
  import("../features/app/AppLayout").then((module) => ({ default: module.AppLayout })),
);
const V2HomePage = lazy(() =>
  import("../features/home/V2HomePage").then((module) => ({ default: module.V2HomePage })),
);
const JDPage = lazy(() =>
  import("../features/jd/JDPage").then((module) => ({ default: module.JDPage })),
);
const V2InterviewPage = lazy(() =>
  import("../features/interview/V2InterviewPage").then((module) => ({
    default: module.V2InterviewPage,
  })),
);
const V2DeepDivePage = lazy(() =>
  import("../features/deep-dive/V2DeepDivePage").then((module) => ({
    default: module.V2DeepDivePage,
  })),
);
const V2JobsPage = lazy(() =>
  import("../features/job-catalog/V2JobsPage").then((module) => ({
    default: module.V2JobsPage,
  })),
);
const V2SettingsPage = lazy(() =>
  import("../features/settings/V2SettingsPage").then((module) => ({
    default: module.V2SettingsPage,
  })),
);
const PrivacyPage = lazy(() =>
  import("../features/legal/LegalPage").then((module) => ({
    default: module.PrivacyPage,
  })),
);
const TermsPage = lazy(() =>
  import("../features/legal/LegalPage").then((module) => ({
    default: module.TermsPage,
  })),
);
const ProtectedRoute = lazy(() =>
  import("./auth").then((module) => ({ default: module.ProtectedRoute })),
);

function RouteFallback() {
  return (
    <div className="route-loading" role="status" aria-live="polite">
      <span />
      <p>正在加载页面…</p>
    </div>
  );
}

export function App() {
  return (
    <Suspense fallback={<RouteFallback />}>
      <Routes>
        <Route path="/" element={<V2LoginPage />} />
        <Route path="/login" element={<V2LoginPage />} />
        <Route path="/privacy" element={<PrivacyPage />} />
        <Route path="/terms" element={<TermsPage />} />
        <Route
          path="/app"
          element={
            <ProtectedRoute>
              <AppLayout />
            </ProtectedRoute>
          }
        >
          <Route index element={<V2HomePage />} />
          <Route path="jd" element={<JDPage />} />
          <Route path="interview" element={<V2InterviewPage />} />
          <Route path="interview/:id" element={<V2InterviewPage />} />
          <Route path="deep-dive" element={<V2DeepDivePage />} />
          <Route path="jobs" element={<V2JobsPage />} />
          <Route path="settings" element={<V2SettingsPage />} />
          <Route path="*" element={<Navigate to="/app" replace />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}
