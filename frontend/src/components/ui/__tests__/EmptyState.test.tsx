import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import {
  EmptyState,
  NoDataIcon,
  NoSearchResultsIcon,
  NoAgentsIcon,
  NoWorkflowsIcon,
} from '../EmptyState';

describe('EmptyState', () => {
  it('renders title', () => {
    render(<EmptyState title="No items found" />);
    expect(screen.getByText('No items found')).toBeInTheDocument();
  });

  it('renders description when provided', () => {
    render(
      <EmptyState
        title="No items"
        description="Create your first item to get started"
      />
    );
    expect(screen.getByText('Create your first item to get started')).toBeInTheDocument();
  });

  it('does not render description when not provided', () => {
    render(<EmptyState title="No items" />);
    const description = document.querySelector('.text-gray-500.mb-6');
    expect(description).not.toBeInTheDocument();
  });

  it('renders icon when provided', () => {
    render(
      <EmptyState
        title="No data"
        icon={<svg data-testid="custom-icon" />}
      />
    );
    expect(screen.getByTestId('custom-icon')).toBeInTheDocument();
  });

  it('renders action button when provided', () => {
    const handleClick = jest.fn();
    render(
      <EmptyState
        title="No items"
        action={{ label: 'Create Item', onClick: handleClick }}
      />
    );

    const button = screen.getByRole('button', { name: 'Create Item' });
    expect(button).toBeInTheDocument();
  });

  it('calls action onClick when button is clicked', () => {
    const handleClick = jest.fn();
    render(
      <EmptyState
        title="No items"
        action={{ label: 'Create Item', onClick: handleClick }}
      />
    );

    fireEvent.click(screen.getByRole('button', { name: 'Create Item' }));
    expect(handleClick).toHaveBeenCalledTimes(1);
  });

  it('applies custom className', () => {
    const { container } = render(
      <EmptyState title="No items" className="custom-empty-state" />
    );
    expect(container.firstChild).toHaveClass('custom-empty-state');
  });

  it('has centered text alignment', () => {
    const { container } = render(<EmptyState title="No items" />);
    expect(container.firstChild).toHaveClass('text-center');
  });
});

describe('Empty State Icons', () => {
  it('renders NoDataIcon', () => {
    render(<NoDataIcon data-testid="no-data-icon" />);
    const icon = document.querySelector('svg');
    expect(icon).toBeInTheDocument();
  });

  it('renders NoSearchResultsIcon', () => {
    render(<NoSearchResultsIcon />);
    const icon = document.querySelector('svg');
    expect(icon).toBeInTheDocument();
  });

  it('renders NoAgentsIcon', () => {
    render(<NoAgentsIcon />);
    const icon = document.querySelector('svg');
    expect(icon).toBeInTheDocument();
  });

  it('renders NoWorkflowsIcon', () => {
    render(<NoWorkflowsIcon />);
    const icon = document.querySelector('svg');
    expect(icon).toBeInTheDocument();
  });

  it('applies custom className to icons', () => {
    render(<NoDataIcon className="custom-icon-class" />);
    const icon = document.querySelector('svg');
    expect(icon).toHaveClass('custom-icon-class');
  });
});
