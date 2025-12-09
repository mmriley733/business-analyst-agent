import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { WorkflowCanvas } from '../WorkflowCanvas';

const mockNodes = [
  {
    id: 'start',
    type: 'start' as const,
    position: { x: 50, y: 100 },
    data: { label: 'Start' },
  },
  {
    id: 'step1',
    type: 'step' as const,
    position: { x: 250, y: 100 },
    data: { label: 'Review Code', agent: 'dev-agent' },
  },
  {
    id: 'end',
    type: 'end' as const,
    position: { x: 450, y: 100 },
    data: { label: 'End' },
  },
];

const mockEdges = [
  { id: 'start-step1', source: 'start', target: 'step1' },
  { id: 'step1-end', source: 'step1', target: 'end' },
];

describe('WorkflowCanvas', () => {
  const defaultProps = {
    nodes: mockNodes,
    edges: mockEdges,
    onNodesChange: jest.fn(),
    onEdgesChange: jest.fn(),
    onNodeSelect: jest.fn(),
    selectedNodeId: null,
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders all nodes', () => {
    render(<WorkflowCanvas {...defaultProps} />);

    expect(screen.getByText('Start')).toBeInTheDocument();
    expect(screen.getByText('Review Code')).toBeInTheDocument();
    expect(screen.getByText('End')).toBeInTheDocument();
  });

  it('renders node type labels', () => {
    render(<WorkflowCanvas {...defaultProps} />);

    expect(screen.getByText('start')).toBeInTheDocument();
    expect(screen.getByText('dev-agent')).toBeInTheDocument();
    expect(screen.getByText('end')).toBeInTheDocument();
  });

  it('renders instructions', () => {
    render(<WorkflowCanvas {...defaultProps} />);

    expect(
      screen.getByText('Drag to move • Shift+drag to connect • Click edge to delete')
    ).toBeInTheDocument();
  });

  it('renders SVG canvas', () => {
    const { container } = render(<WorkflowCanvas {...defaultProps} />);

    const svg = container.querySelector('svg');
    expect(svg).toBeInTheDocument();
    expect(svg).toHaveClass('w-full', 'h-full');
  });

  it('renders grid pattern', () => {
    const { container } = render(<WorkflowCanvas {...defaultProps} />);

    const pattern = container.querySelector('pattern#grid');
    expect(pattern).toBeInTheDocument();
  });

  it('renders edges between nodes', () => {
    const { container } = render(<WorkflowCanvas {...defaultProps} />);

    const paths = container.querySelectorAll('path[stroke="#94a3b8"]');
    expect(paths.length).toBe(2); // Two edges
  });

  it('calls onNodeSelect when node is clicked', () => {
    const onNodeSelect = jest.fn();
    render(<WorkflowCanvas {...defaultProps} onNodeSelect={onNodeSelect} />);

    const startNode = screen.getByText('Start').closest('g');
    fireEvent.mouseDown(startNode!);

    expect(onNodeSelect).toHaveBeenCalledWith(mockNodes[0]);
  });

  it('calls onNodeSelect with null when canvas is clicked', () => {
    const onNodeSelect = jest.fn();
    const { container } = render(
      <WorkflowCanvas {...defaultProps} onNodeSelect={onNodeSelect} />
    );

    const svg = container.querySelector('svg');
    fireEvent.click(svg!);

    expect(onNodeSelect).toHaveBeenCalledWith(null);
  });

  it('highlights selected node', () => {
    const { container } = render(
      <WorkflowCanvas {...defaultProps} selectedNodeId="step1" />
    );

    // Selected node should have thicker stroke
    const selectedRect = container.querySelector('rect[stroke-width="2"]');
    expect(selectedRect).toBeInTheDocument();
  });

  it('shows Unassigned for steps without agent', () => {
    const nodesWithUnassigned = [
      ...mockNodes.slice(0, 1),
      {
        id: 'step2',
        type: 'step' as const,
        position: { x: 250, y: 200 },
        data: { label: 'Unassigned Step' },
      },
      ...mockNodes.slice(2),
    ];

    render(<WorkflowCanvas {...defaultProps} nodes={nodesWithUnassigned} />);

    expect(screen.getByText('Unassigned')).toBeInTheDocument();
  });

  it('has proper container styling', () => {
    const { container } = render(<WorkflowCanvas {...defaultProps} />);

    const wrapper = container.firstChild;
    expect(wrapper).toHaveClass('relative', 'w-full', 'h-full', 'bg-gray-50', 'rounded-lg');
  });

  it('handles edge deletion on click', () => {
    const onEdgesChange = jest.fn();
    const { container } = render(
      <WorkflowCanvas {...defaultProps} onEdgesChange={onEdgesChange} />
    );

    const edgePath = container.querySelector('path[stroke="#94a3b8"]');
    fireEvent.click(edgePath!);

    expect(onEdgesChange).toHaveBeenCalledWith([mockEdges[1]]);
  });

  it('creates new edge when shift+drag between nodes', () => {
    const onEdgesChange = jest.fn();
    const nodesWithoutConnection = [
      mockNodes[0],
      { ...mockNodes[1], id: 'step2' },
      mockNodes[2],
    ];
    const edgesWithoutStep2 = [mockEdges[1]];

    const { container } = render(
      <WorkflowCanvas
        {...defaultProps}
        nodes={nodesWithoutConnection}
        edges={edgesWithoutStep2}
        onEdgesChange={onEdgesChange}
      />
    );

    // Shift+mousedown on start node
    const startNode = screen.getByText('Start').closest('g');
    fireEvent.mouseDown(startNode!, { shiftKey: true });

    // Mouseup on step2 node
    const step2Node = screen.getByText('Review Code').closest('g');
    fireEvent.mouseUp(step2Node!);

    expect(onEdgesChange).toHaveBeenCalled();
  });

  it('does not create duplicate edges', () => {
    const onEdgesChange = jest.fn();
    render(<WorkflowCanvas {...defaultProps} onEdgesChange={onEdgesChange} />);

    // Try to create an edge that already exists
    const startNode = screen.getByText('Start').closest('g');
    fireEvent.mouseDown(startNode!, { shiftKey: true });

    const step1Node = screen.getByText('Review Code').closest('g');
    fireEvent.mouseUp(step1Node!);

    // Should not add duplicate edge
    expect(onEdgesChange).not.toHaveBeenCalled();
  });

  it('renders arrow indicators on edges', () => {
    const { container } = render(<WorkflowCanvas {...defaultProps} />);

    const circles = container.querySelectorAll('circle[fill="#94a3b8"][r="4"]');
    expect(circles.length).toBe(2); // One for each edge
  });

  it('uses different colors for node types', () => {
    const { container } = render(<WorkflowCanvas {...defaultProps} />);

    // Start node should have green indicator
    const greenRect = container.querySelector('rect[fill="#22c55e"]');
    expect(greenRect).toBeInTheDocument();

    // End node should have red indicator
    const redRect = container.querySelector('rect[fill="#ef4444"]');
    expect(redRect).toBeInTheDocument();

    // Step node should have blue indicator
    const blueRect = container.querySelector('rect[fill="#3b82f6"]');
    expect(blueRect).toBeInTheDocument();
  });
});
