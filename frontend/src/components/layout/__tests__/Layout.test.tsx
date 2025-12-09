import React from 'react';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { Layout } from '../Layout';
import { AuthProvider } from '../../../hooks/useAuth';

// Mock child components to simplify testing
jest.mock('../Sidebar', () => ({
  Sidebar: () => <div data-testid="sidebar">Sidebar</div>,
}));

jest.mock('../Header', () => ({
  Header: () => <div data-testid="header">Header</div>,
}));

const renderLayout = (route = '/') => {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <AuthProvider>
        <Routes>
          <Route element={<Layout />}>
            <Route path="/" element={<div>Dashboard Content</div>} />
            <Route path="/agents" element={<div>Agents Content</div>} />
          </Route>
        </Routes>
      </AuthProvider>
    </MemoryRouter>
  );
};

describe('Layout', () => {
  it('renders Sidebar component', () => {
    renderLayout();
    expect(screen.getByTestId('sidebar')).toBeInTheDocument();
  });

  it('renders Header component', () => {
    renderLayout();
    expect(screen.getByTestId('header')).toBeInTheDocument();
  });

  it('renders page content via Outlet', () => {
    renderLayout('/');
    expect(screen.getByText('Dashboard Content')).toBeInTheDocument();
  });

  it('renders different page content based on route', () => {
    renderLayout('/agents');
    expect(screen.getByText('Agents Content')).toBeInTheDocument();
  });

  it('has minimum height of screen', () => {
    const { container } = renderLayout();
    expect(container.firstChild).toHaveClass('min-h-screen');
  });

  it('has gray background', () => {
    const { container } = renderLayout();
    expect(container.firstChild).toHaveClass('bg-gray-50');
  });

  it('has main content area with flex layout', () => {
    renderLayout();
    const mainContent = document.querySelector('.md\\:pl-64');
    expect(mainContent).toHaveClass('flex', 'flex-col', 'flex-1');
  });

  it('has main element for page content', () => {
    renderLayout();
    const main = document.querySelector('main');
    expect(main).toBeInTheDocument();
    expect(main).toHaveClass('flex-1');
  });

  it('has proper padding for content area', () => {
    renderLayout();
    const contentWrapper = document.querySelector('.max-w-7xl');
    expect(contentWrapper).toHaveClass('mx-auto', 'px-4');
  });

  it('has left padding for sidebar on desktop', () => {
    renderLayout();
    const mainArea = document.querySelector('.md\\:pl-64');
    expect(mainArea).toBeInTheDocument();
  });
});
