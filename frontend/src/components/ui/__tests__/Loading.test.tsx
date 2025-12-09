import React from 'react';
import { render, screen } from '@testing-library/react';
import {
  Spinner,
  LoadingOverlay,
  Skeleton,
  TableSkeleton,
  CardSkeleton,
} from '../Loading';

describe('Spinner', () => {
  it('renders with default size', () => {
    render(<Spinner />);
    const spinner = document.querySelector('svg');
    expect(spinner).toBeInTheDocument();
    expect(spinner).toHaveClass('h-8', 'w-8');
  });

  it('renders with small size', () => {
    render(<Spinner size="sm" />);
    const spinner = document.querySelector('svg');
    expect(spinner).toHaveClass('h-4', 'w-4');
  });

  it('renders with large size', () => {
    render(<Spinner size="lg" />);
    const spinner = document.querySelector('svg');
    expect(spinner).toHaveClass('h-12', 'w-12');
  });

  it('applies animation class', () => {
    render(<Spinner />);
    const spinner = document.querySelector('svg');
    expect(spinner).toHaveClass('animate-spin');
  });

  it('applies custom className', () => {
    render(<Spinner className="custom-spinner" />);
    const spinner = document.querySelector('svg');
    expect(spinner).toHaveClass('custom-spinner');
  });
});

describe('LoadingOverlay', () => {
  it('renders with default message', () => {
    render(<LoadingOverlay />);
    expect(screen.getByText('Loading...')).toBeInTheDocument();
  });

  it('renders with custom message', () => {
    render(<LoadingOverlay message="Please wait..." />);
    expect(screen.getByText('Please wait...')).toBeInTheDocument();
  });

  it('renders spinner inside overlay', () => {
    render(<LoadingOverlay />);
    const spinner = document.querySelector('svg.animate-spin');
    expect(spinner).toBeInTheDocument();
  });

  it('applies fixed positioning', () => {
    const { container } = render(<LoadingOverlay />);
    expect(container.firstChild).toHaveClass('fixed', 'inset-0');
  });

  it('renders large spinner', () => {
    render(<LoadingOverlay />);
    const spinner = document.querySelector('svg');
    expect(spinner).toHaveClass('h-12', 'w-12');
  });
});

describe('Skeleton', () => {
  it('renders with default text variant', () => {
    render(<Skeleton />);
    const skeleton = document.querySelector('.animate-pulse');
    expect(skeleton).toBeInTheDocument();
    expect(skeleton).toHaveClass('rounded', 'h-4');
  });

  it('renders with circular variant', () => {
    render(<Skeleton variant="circular" />);
    const skeleton = document.querySelector('.animate-pulse');
    expect(skeleton).toHaveClass('rounded-full');
  });

  it('renders with rectangular variant', () => {
    render(<Skeleton variant="rectangular" />);
    const skeleton = document.querySelector('.animate-pulse');
    expect(skeleton).toHaveClass('rounded');
  });

  it('applies custom width and height', () => {
    render(<Skeleton width={100} height={50} />);
    const skeleton = document.querySelector('.animate-pulse');
    expect(skeleton).toHaveStyle({ width: '100px', height: '50px' });
  });

  it('applies string width and height', () => {
    render(<Skeleton width="50%" height="2rem" />);
    const skeleton = document.querySelector('.animate-pulse');
    expect(skeleton).toHaveStyle({ width: '50%', height: '2rem' });
  });

  it('applies custom className', () => {
    render(<Skeleton className="custom-skeleton" />);
    const skeleton = document.querySelector('.animate-pulse');
    expect(skeleton).toHaveClass('custom-skeleton');
  });
});

describe('TableSkeleton', () => {
  it('renders with default rows and columns', () => {
    render(<TableSkeleton />);
    // Default is 5 rows + 1 header = 6 row containers, each with 4 columns
    const skeletons = document.querySelectorAll('.animate-pulse');
    // 4 header skeletons + 5 rows * 4 columns = 24 skeletons
    expect(skeletons.length).toBe(24);
  });

  it('renders with custom rows and columns', () => {
    render(<TableSkeleton rows={3} columns={2} />);
    const skeletons = document.querySelectorAll('.animate-pulse');
    // 2 header skeletons + 3 rows * 2 columns = 8 skeletons
    expect(skeletons.length).toBe(8);
  });

  it('has proper structure with header and rows', () => {
    const { container } = render(<TableSkeleton rows={2} columns={3} />);
    const flexContainers = container.querySelectorAll('.flex.gap-4');
    // 1 header + 2 rows = 3 flex containers
    expect(flexContainers.length).toBe(3);
  });
});

describe('CardSkeleton', () => {
  it('renders card skeleton structure', () => {
    render(<CardSkeleton />);
    const skeletons = document.querySelectorAll('.animate-pulse');
    // 3 skeleton elements in card
    expect(skeletons.length).toBe(3);
  });

  it('has card styling', () => {
    const { container } = render(<CardSkeleton />);
    expect(container.firstChild).toHaveClass('bg-white', 'rounded-lg', 'shadow-sm');
  });
});
