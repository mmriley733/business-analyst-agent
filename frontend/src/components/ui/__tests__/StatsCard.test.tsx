import React from 'react';
import { render, screen } from '@testing-library/react';
import { StatsCard } from '../StatsCard';

describe('StatsCard', () => {
  it('renders title and value', () => {
    render(<StatsCard title="Total Users" value={1234} />);
    expect(screen.getByText('Total Users')).toBeInTheDocument();
    expect(screen.getByText('1234')).toBeInTheDocument();
  });

  it('renders string value', () => {
    render(<StatsCard title="Status" value="Active" />);
    expect(screen.getByText('Active')).toBeInTheDocument();
  });

  it('renders icon when provided', () => {
    render(
      <StatsCard
        title="Total"
        value={100}
        icon={<svg data-testid="custom-icon" />}
      />
    );
    expect(screen.getByTestId('custom-icon')).toBeInTheDocument();
  });

  it('renders increase change indicator', () => {
    render(
      <StatsCard
        title="Revenue"
        value="$50,000"
        change={{ value: 12, type: 'increase' }}
      />
    );
    expect(screen.getByText(/↑ 12%/)).toBeInTheDocument();
  });

  it('renders decrease change indicator', () => {
    render(
      <StatsCard
        title="Costs"
        value="$10,000"
        change={{ value: 5, type: 'decrease' }}
      />
    );
    expect(screen.getByText(/↓ 5%/)).toBeInTheDocument();
  });

  it('applies success color for increase', () => {
    render(
      <StatsCard
        title="Revenue"
        value="$50,000"
        change={{ value: 12, type: 'increase' }}
      />
    );
    const changeElement = screen.getByText(/↑ 12%/);
    expect(changeElement).toHaveClass('text-success-500');
  });

  it('applies danger color for decrease', () => {
    render(
      <StatsCard
        title="Costs"
        value="$10,000"
        change={{ value: 5, type: 'decrease' }}
      />
    );
    const changeElement = screen.getByText(/↓ 5%/);
    expect(changeElement).toHaveClass('text-danger-500');
  });

  it('applies default variant styles', () => {
    render(
      <StatsCard
        title="Total"
        value={100}
        icon={<svg />}
      />
    );
    const iconContainer = document.querySelector('.bg-gray-100');
    expect(iconContainer).toBeInTheDocument();
  });

  it('applies primary variant styles', () => {
    render(
      <StatsCard
        title="Total"
        value={100}
        icon={<svg />}
        variant="primary"
      />
    );
    const iconContainer = document.querySelector('.bg-primary-100');
    expect(iconContainer).toBeInTheDocument();
  });

  it('applies success variant styles', () => {
    render(
      <StatsCard
        title="Total"
        value={100}
        icon={<svg />}
        variant="success"
      />
    );
    const iconContainer = document.querySelector('.bg-success-50');
    expect(iconContainer).toBeInTheDocument();
  });

  it('applies warning variant styles', () => {
    render(
      <StatsCard
        title="Total"
        value={100}
        icon={<svg />}
        variant="warning"
      />
    );
    const iconContainer = document.querySelector('.bg-warning-50');
    expect(iconContainer).toBeInTheDocument();
  });

  it('applies danger variant styles', () => {
    render(
      <StatsCard
        title="Total"
        value={100}
        icon={<svg />}
        variant="danger"
      />
    );
    const iconContainer = document.querySelector('.bg-danger-50');
    expect(iconContainer).toBeInTheDocument();
  });

  it('applies custom className', () => {
    const { container } = render(
      <StatsCard
        title="Total"
        value={100}
        className="custom-stats-card"
      />
    );
    expect(container.firstChild).toHaveClass('custom-stats-card');
  });

  it('has card styling', () => {
    const { container } = render(<StatsCard title="Total" value={100} />);
    expect(container.firstChild).toHaveClass('bg-white', 'rounded-lg', 'shadow-sm');
  });

  it('handles absolute value for negative change', () => {
    render(
      <StatsCard
        title="Metric"
        value={100}
        change={{ value: -15, type: 'decrease' }}
      />
    );
    expect(screen.getByText(/↓ 15%/)).toBeInTheDocument();
  });
});
