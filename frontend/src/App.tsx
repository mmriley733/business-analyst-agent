import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './hooks';
import { Layout } from './components/layout';
import { Spinner } from './components/ui';

// Lazy load pages for better performance
const Dashboard = React.lazy(() => import('./pages/Dashboard'));
const Agents = React.lazy(() => import('./pages/Agents'));
const Workflows = React.lazy(() => import('./pages/Workflows'));
const WorkflowBuilder = React.lazy(() => import('./pages/WorkflowBuilder'));
const Executions = React.lazy(() => import('./pages/Executions'));
const Tasks = React.lazy(() => import('./pages/Tasks'));
const Metrics = React.lazy(() => import('./pages/Metrics'));
const Settings = React.lazy(() => import('./pages/Settings'));
const Login = React.lazy(() => import('./pages/Login'));

// Loading fallback component
const PageLoader: React.FC = () => (
  <div className="flex items-center justify-center h-screen">
    <Spinner size="lg" />
  </div>
);

// Protected route wrapper
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return <PageLoader />;
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <>{children}</>;
};

// Public route wrapper (redirects to dashboard if already authenticated)
const PublicRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return <PageLoader />;
  }

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  return <>{children}</>;
};

const AppRoutes: React.FC = () => {
  return (
    <Routes>
      {/* Public routes */}
      <Route
        path="/login"
        element={
          <PublicRoute>
            <React.Suspense fallback={<PageLoader />}>
              <Login />
            </React.Suspense>
          </PublicRoute>
        }
      />

      {/* Protected routes */}
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route
          index
          element={
            <React.Suspense fallback={<PageLoader />}>
              <Dashboard />
            </React.Suspense>
          }
        />
        <Route
          path="agents"
          element={
            <React.Suspense fallback={<PageLoader />}>
              <Agents />
            </React.Suspense>
          }
        />
        <Route
          path="workflows"
          element={
            <React.Suspense fallback={<PageLoader />}>
              <Workflows />
            </React.Suspense>
          }
        />
        <Route
          path="workflows/new"
          element={
            <React.Suspense fallback={<PageLoader />}>
              <WorkflowBuilder />
            </React.Suspense>
          }
        />
        <Route
          path="workflows/:id/edit"
          element={
            <React.Suspense fallback={<PageLoader />}>
              <WorkflowBuilder />
            </React.Suspense>
          }
        />
        <Route
          path="executions"
          element={
            <React.Suspense fallback={<PageLoader />}>
              <Executions />
            </React.Suspense>
          }
        />
        <Route
          path="tasks"
          element={
            <React.Suspense fallback={<PageLoader />}>
              <Tasks />
            </React.Suspense>
          }
        />
        <Route
          path="metrics"
          element={
            <React.Suspense fallback={<PageLoader />}>
              <Metrics />
            </React.Suspense>
          }
        />
        <Route
          path="settings"
          element={
            <React.Suspense fallback={<PageLoader />}>
              <Settings />
            </React.Suspense>
          }
        />
      </Route>

      {/* Catch all - redirect to dashboard */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

const App: React.FC = () => {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
};

export default App;
