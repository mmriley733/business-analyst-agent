import React from 'react';
import { render, screen } from '@testing-library/react';
import { BrowserRouter, MemoryRouter } from 'react-router-dom';
import { Sidebar } from '../Sidebar';

const renderWithRouter = (ui: React.ReactElement, { route = '/' } = {}) => {
  return render(
    <MemoryRouter initialEntries={[route]}>
      {ui}
    </MemoryRouter>
  );
};

describe('Sidebar', () => {
  it('renders logo and brand name', () => {
    renderWithRouter(<Sidebar />);
    expect(screen.getByText('Agent Suite')).toBeInTheDocument();
  });

  it('renders all navigation items', () => {
    renderWithRouter(<Sidebar />);

    expect(screen.getByText('Dashboard')).toBeInTheDocument();
    expect(screen.getByText('Agents')).toBeInTheDocument();
    expect(screen.getByText('Workflows')).toBeInTheDocument();
    expect(screen.getByText('Executions')).toBeInTheDocument();
    expect(screen.getByText('Tasks')).toBeInTheDocument();
    expect(screen.getByText('Metrics')).toBeInTheDocument();
    expect(screen.getByText('Settings')).toBeInTheDocument();
  });

  it('renders navigation links with correct hrefs', () => {
    renderWithRouter(<Sidebar />);

    expect(screen.getByText('Dashboard').closest('a')).toHaveAttribute('href', '/');
    expect(screen.getByText('Agents').closest('a')).toHaveAttribute('href', '/agents');
    expect(screen.getByText('Workflows').closest('a')).toHaveAttribute('href', '/workflows');
    expect(screen.getByText('Executions').closest('a')).toHaveAttribute('href', '/executions');
    expect(screen.getByText('Tasks').closest('a')).toHaveAttribute('href', '/tasks');
    expect(screen.getByText('Metrics').closest('a')).toHaveAttribute('href', '/metrics');
    expect(screen.getByText('Settings').closest('a')).toHaveAttribute('href', '/settings');
  });

  it('highlights active navigation item', () => {
    renderWithRouter(<Sidebar />, { route: '/agents' });

    const agentsLink = screen.getByText('Agents').closest('a');
    expect(agentsLink).toHaveClass('bg-gray-900', 'text-white');
  });

  it('does not highlight inactive navigation items', () => {
    renderWithRouter(<Sidebar />, { route: '/agents' });

    const workflowsLink = screen.getByText('Workflows').closest('a');
    expect(workflowsLink).toHaveClass('text-gray-300');
    expect(workflowsLink).not.toHaveClass('bg-gray-900');
  });

  it('renders version info', () => {
    renderWithRouter(<Sidebar />);
    expect(screen.getByText('AI Agent Suite')).toBeInTheDocument();
    expect(screen.getByText('v1.0.0')).toBeInTheDocument();
  });

  it('is hidden on mobile (has md:flex class)', () => {
    const { container } = renderWithRouter(<Sidebar />);
    expect(container.firstChild).toHaveClass('hidden', 'md:flex');
  });

  it('has fixed positioning on desktop', () => {
    const { container } = renderWithRouter(<Sidebar />);
    expect(container.firstChild).toHaveClass('md:fixed', 'md:inset-y-0');
  });

  it('has dark background', () => {
    renderWithRouter(<Sidebar />);
    const sidebar = document.querySelector('.bg-gray-800');
    expect(sidebar).toBeInTheDocument();
  });

  it('renders icons for each navigation item', () => {
    renderWithRouter(<Sidebar />);
    const icons = document.querySelectorAll('nav svg');
    expect(icons.length).toBe(7); // 7 navigation items
  });
});
