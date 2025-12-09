import React from 'react';
import { render, screen } from '@testing-library/react';
import { Badge, StatusBadge, PriorityBadge } from '../Badge';

describe('Badge', () => {
  it('renders with default variant', () => {
    render(<Badge>Default</Badge>);
    expect(screen.getByText('Default')).toBeInTheDocument();
  });

  it('renders with different variants', () => {
    const { rerender } = render(<Badge variant="primary">Primary</Badge>);
    expect(screen.getByText('Primary')).toHaveClass('bg-primary-100', 'text-primary-800');

    rerender(<Badge variant="success">Success</Badge>);
    expect(screen.getByText('Success')).toHaveClass('bg-green-100', 'text-green-800');

    rerender(<Badge variant="warning">Warning</Badge>);
    expect(screen.getByText('Warning')).toHaveClass('bg-yellow-100', 'text-yellow-800');

    rerender(<Badge variant="danger">Danger</Badge>);
    expect(screen.getByText('Danger')).toHaveClass('bg-red-100', 'text-red-800');
  });

  it('renders with different sizes', () => {
    const { rerender } = render(<Badge size="sm">Small</Badge>);
    expect(screen.getByText('Small')).toHaveClass('text-xs');

    rerender(<Badge size="md">Medium</Badge>);
    expect(screen.getByText('Medium')).toHaveClass('text-sm');
  });
});

describe('StatusBadge', () => {
  it('renders correct variant for available status', () => {
    render(<StatusBadge status="available" />);
    expect(screen.getByText('available')).toHaveClass('bg-green-100');
  });

  it('renders correct variant for busy status', () => {
    render(<StatusBadge status="busy" />);
    expect(screen.getByText('busy')).toHaveClass('bg-yellow-100');
  });

  it('renders correct variant for running status', () => {
    render(<StatusBadge status="running" />);
    expect(screen.getByText('running')).toHaveClass('bg-blue-100');
  });

  it('renders correct variant for failed status', () => {
    render(<StatusBadge status="failed" />);
    expect(screen.getByText('failed')).toHaveClass('bg-red-100');
  });

  it('renders correct variant for completed status', () => {
    render(<StatusBadge status="completed" />);
    expect(screen.getByText('completed')).toHaveClass('bg-green-100');
  });

  it('renders correct variant for pending status', () => {
    render(<StatusBadge status="pending" />);
    expect(screen.getByText('pending')).toHaveClass('bg-gray-100');
  });
});

describe('PriorityBadge', () => {
  it('renders correct variant for low priority', () => {
    render(<PriorityBadge priority="low" />);
    expect(screen.getByText('low')).toHaveClass('bg-gray-100');
  });

  it('renders correct variant for medium priority', () => {
    render(<PriorityBadge priority="medium" />);
    expect(screen.getByText('medium')).toHaveClass('bg-blue-100');
  });

  it('renders correct variant for high priority', () => {
    render(<PriorityBadge priority="high" />);
    expect(screen.getByText('high')).toHaveClass('bg-yellow-100');
  });

  it('renders correct variant for critical priority', () => {
    render(<PriorityBadge priority="critical" />);
    expect(screen.getByText('critical')).toHaveClass('bg-red-100');
  });
});
