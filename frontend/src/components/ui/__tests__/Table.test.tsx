import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { Table, Column } from '../Table';

interface TestItem {
  id: string;
  name: string;
  status: string;
}

const mockData: TestItem[] = [
  { id: '1', name: 'Item 1', status: 'active' },
  { id: '2', name: 'Item 2', status: 'inactive' },
  { id: '3', name: 'Item 3', status: 'pending' },
];

const mockColumns: Column<TestItem>[] = [
  { key: 'name', header: 'Name' },
  { key: 'status', header: 'Status' },
];

describe('Table', () => {
  it('renders table with data', () => {
    render(
      <Table
        columns={mockColumns}
        data={mockData}
        keyExtractor={(item) => item.id}
      />
    );

    expect(screen.getByText('Name')).toBeInTheDocument();
    expect(screen.getByText('Status')).toBeInTheDocument();
    expect(screen.getByText('Item 1')).toBeInTheDocument();
    expect(screen.getByText('Item 2')).toBeInTheDocument();
    expect(screen.getByText('Item 3')).toBeInTheDocument();
  });

  it('renders column headers', () => {
    render(
      <Table
        columns={mockColumns}
        data={mockData}
        keyExtractor={(item) => item.id}
      />
    );

    const headers = screen.getAllByRole('columnheader');
    expect(headers).toHaveLength(2);
    expect(headers[0]).toHaveTextContent('Name');
    expect(headers[1]).toHaveTextContent('Status');
  });

  it('renders empty message when data is empty', () => {
    render(
      <Table
        columns={mockColumns}
        data={[]}
        keyExtractor={(item) => item.id}
        emptyMessage="No items found"
      />
    );

    expect(screen.getByText('No items found')).toBeInTheDocument();
  });

  it('renders default empty message when not provided', () => {
    render(
      <Table
        columns={mockColumns}
        data={[]}
        keyExtractor={(item) => item.id}
      />
    );

    expect(screen.getByText('No data available')).toBeInTheDocument();
  });

  it('shows loading spinner when loading', () => {
    render(
      <Table
        columns={mockColumns}
        data={mockData}
        keyExtractor={(item) => item.id}
        loading
      />
    );

    // Should not render the table content when loading
    expect(screen.queryByText('Item 1')).not.toBeInTheDocument();
    // Should have an animated spinner
    const spinner = document.querySelector('.animate-spin');
    expect(spinner).toBeInTheDocument();
  });

  it('calls onRowClick when row is clicked', () => {
    const handleRowClick = jest.fn();
    render(
      <Table
        columns={mockColumns}
        data={mockData}
        keyExtractor={(item) => item.id}
        onRowClick={handleRowClick}
      />
    );

    fireEvent.click(screen.getByText('Item 1').closest('tr')!);
    expect(handleRowClick).toHaveBeenCalledWith(mockData[0]);
  });

  it('applies cursor-pointer class when onRowClick is provided', () => {
    const handleRowClick = jest.fn();
    render(
      <Table
        columns={mockColumns}
        data={mockData}
        keyExtractor={(item) => item.id}
        onRowClick={handleRowClick}
      />
    );

    const row = screen.getByText('Item 1').closest('tr');
    expect(row).toHaveClass('cursor-pointer');
  });

  it('does not apply cursor-pointer class when onRowClick is not provided', () => {
    render(
      <Table
        columns={mockColumns}
        data={mockData}
        keyExtractor={(item) => item.id}
      />
    );

    const row = screen.getByText('Item 1').closest('tr');
    expect(row).not.toHaveClass('cursor-pointer');
  });

  it('renders custom column render function', () => {
    const columnsWithRender: Column<TestItem>[] = [
      { key: 'name', header: 'Name' },
      {
        key: 'status',
        header: 'Status',
        render: (item) => <span data-testid="custom-status">{item.status.toUpperCase()}</span>,
      },
    ];

    render(
      <Table
        columns={columnsWithRender}
        data={mockData}
        keyExtractor={(item) => item.id}
      />
    );

    expect(screen.getByText('ACTIVE')).toBeInTheDocument();
    expect(screen.getAllByTestId('custom-status')).toHaveLength(3);
  });

  it('applies custom className to table container', () => {
    const { container } = render(
      <Table
        columns={mockColumns}
        data={mockData}
        keyExtractor={(item) => item.id}
        className="custom-class"
      />
    );

    expect(container.firstChild).toHaveClass('custom-class');
  });

  it('applies column className to header and cells', () => {
    const columnsWithClass: Column<TestItem>[] = [
      { key: 'name', header: 'Name', className: 'custom-column' },
      { key: 'status', header: 'Status' },
    ];

    render(
      <Table
        columns={columnsWithClass}
        data={mockData}
        keyExtractor={(item) => item.id}
      />
    );

    const header = screen.getByText('Name');
    expect(header).toHaveClass('custom-column');
  });
});
