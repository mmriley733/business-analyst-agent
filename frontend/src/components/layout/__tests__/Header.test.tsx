import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { BrowserRouter } from 'react-router-dom';
import { Header } from '../Header';
import { AuthProvider } from '../../../hooks/useAuth';

// Mock the useAuth hook
const mockLogout = jest.fn();
let mockIsAuthenticated = true;

jest.mock('../../../hooks/useAuth', () => ({
  ...jest.requireActual('../../../hooks/useAuth'),
  useAuth: () => ({
    isAuthenticated: mockIsAuthenticated,
    logout: mockLogout,
    login: jest.fn(),
    apiKey: 'test-key',
  }),
}));

const renderHeader = () => {
  return render(
    <BrowserRouter>
      <Header />
    </BrowserRouter>
  );
};

describe('Header', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    mockIsAuthenticated = true;
  });

  it('renders search input', () => {
    renderHeader();
    expect(screen.getByPlaceholderText('Search agents, workflows...')).toBeInTheDocument();
  });

  it('renders search input with correct attributes', () => {
    renderHeader();
    const searchInput = screen.getByPlaceholderText('Search agents, workflows...');
    expect(searchInput).toHaveAttribute('type', 'search');
    expect(searchInput).toHaveAttribute('name', 'search');
  });

  it('renders notifications button', () => {
    renderHeader();
    expect(screen.getByText('View notifications')).toBeInTheDocument();
  });

  it('renders mobile menu button', () => {
    renderHeader();
    const mobileMenuButton = document.querySelector('.md\\:hidden button');
    expect(mobileMenuButton).toBeInTheDocument();
  });

  it('renders user menu when authenticated', () => {
    renderHeader();
    expect(screen.getByText('Open user menu')).toBeInTheDocument();
  });

  it('does not render user menu when not authenticated', () => {
    mockIsAuthenticated = false;
    renderHeader();
    expect(screen.queryByText('Open user menu')).not.toBeInTheDocument();
  });

  it('toggles user menu dropdown on click', () => {
    renderHeader();

    // Initially, sign out should not be visible
    expect(screen.queryByText('Sign out')).not.toBeInTheDocument();

    // Click user menu button
    fireEvent.click(screen.getByText('Open user menu'));

    // Sign out should now be visible
    expect(screen.getByText('Sign out')).toBeInTheDocument();
  });

  it('closes user menu dropdown on second click', () => {
    renderHeader();

    const userMenuButton = screen.getByText('Open user menu');

    // Open menu
    fireEvent.click(userMenuButton);
    expect(screen.getByText('Sign out')).toBeInTheDocument();

    // Close menu
    fireEvent.click(userMenuButton);
    expect(screen.queryByText('Sign out')).not.toBeInTheDocument();
  });

  it('calls logout when sign out is clicked', () => {
    renderHeader();

    // Open menu
    fireEvent.click(screen.getByText('Open user menu'));

    // Click sign out
    fireEvent.click(screen.getByText('Sign out'));

    expect(mockLogout).toHaveBeenCalledTimes(1);
  });

  it('renders user avatar with initial', () => {
    renderHeader();
    expect(screen.getByText('U')).toBeInTheDocument();
  });

  it('has header styling', () => {
    renderHeader();
    const header = document.querySelector('header');
    expect(header).toHaveClass('bg-white', 'shadow-sm');
  });

  it('has accessible search label', () => {
    renderHeader();
    expect(screen.getByLabelText('Search')).toBeInTheDocument();
  });
});
