import React, { useState, useCallback, useRef, useEffect } from 'react';
import type { WorkflowStep } from '../../types';

interface Position {
  x: number;
  y: number;
}

interface Node {
  id: string;
  type: 'start' | 'step' | 'end';
  position: Position;
  data: Partial<WorkflowStep> & { label: string };
}

interface Edge {
  id: string;
  source: string;
  target: string;
}

interface WorkflowCanvasProps {
  nodes: Node[];
  edges: Edge[];
  onNodesChange: (nodes: Node[]) => void;
  onEdgesChange: (edges: Edge[]) => void;
  onNodeSelect: (node: Node | null) => void;
  selectedNodeId: string | null;
}

export const WorkflowCanvas: React.FC<WorkflowCanvasProps> = ({
  nodes,
  edges,
  onNodesChange,
  onEdgesChange,
  onNodeSelect,
  selectedNodeId,
}) => {
  const canvasRef = useRef<SVGSVGElement>(null);
  const [draggingNode, setDraggingNode] = useState<string | null>(null);
  const [dragOffset, setDragOffset] = useState<Position>({ x: 0, y: 0 });
  const [connecting, setConnecting] = useState<string | null>(null);
  const [mousePos, setMousePos] = useState<Position>({ x: 0, y: 0 });

  const getNodeCenter = (node: Node): Position => ({
    x: node.position.x + 80,
    y: node.position.y + 30,
  });

  const handleMouseDown = useCallback(
    (e: React.MouseEvent, nodeId: string) => {
      e.stopPropagation();
      const node = nodes.find((n) => n.id === nodeId);
      if (!node) return;

      if (e.shiftKey) {
        // Start connecting
        setConnecting(nodeId);
      } else {
        // Start dragging
        setDraggingNode(nodeId);
        setDragOffset({
          x: e.clientX - node.position.x,
          y: e.clientY - node.position.y,
        });
      }
      onNodeSelect(node);
    },
    [nodes, onNodeSelect]
  );

  const handleMouseMove = useCallback(
    (e: React.MouseEvent) => {
      const rect = canvasRef.current?.getBoundingClientRect();
      if (!rect) return;

      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      setMousePos({ x, y });

      if (draggingNode) {
        const newNodes = nodes.map((node) =>
          node.id === draggingNode
            ? {
                ...node,
                position: {
                  x: Math.max(0, e.clientX - dragOffset.x),
                  y: Math.max(0, e.clientY - dragOffset.y),
                },
              }
            : node
        );
        onNodesChange(newNodes);
      }
    },
    [draggingNode, dragOffset, nodes, onNodesChange]
  );

  const handleMouseUp = useCallback(
    (e: React.MouseEvent, targetNodeId?: string) => {
      if (connecting && targetNodeId && connecting !== targetNodeId) {
        // Check if edge already exists
        const edgeExists = edges.some(
          (edge) => edge.source === connecting && edge.target === targetNodeId
        );
        if (!edgeExists) {
          const newEdge: Edge = {
            id: `${connecting}-${targetNodeId}`,
            source: connecting,
            target: targetNodeId,
          };
          onEdgesChange([...edges, newEdge]);
        }
      }
      setDraggingNode(null);
      setConnecting(null);
    },
    [connecting, edges, onEdgesChange]
  );

  const handleCanvasClick = useCallback(() => {
    onNodeSelect(null);
  }, [onNodeSelect]);

  const handleDeleteEdge = useCallback(
    (edgeId: string) => {
      onEdgesChange(edges.filter((e) => e.id !== edgeId));
    },
    [edges, onEdgesChange]
  );

  const getNodeColor = (type: string) => {
    switch (type) {
      case 'start':
        return '#22c55e';
      case 'end':
        return '#ef4444';
      default:
        return '#3b82f6';
    }
  };

  const renderEdge = (edge: Edge) => {
    const sourceNode = nodes.find((n) => n.id === edge.source);
    const targetNode = nodes.find((n) => n.id === edge.target);
    if (!sourceNode || !targetNode) return null;

    const start = getNodeCenter(sourceNode);
    const end = getNodeCenter(targetNode);

    // Calculate control points for curved line
    const midX = (start.x + end.x) / 2;
    const midY = (start.y + end.y) / 2;

    return (
      <g key={edge.id}>
        <path
          d={`M ${start.x} ${start.y} Q ${midX} ${start.y} ${midX} ${midY} Q ${midX} ${end.y} ${end.x} ${end.y}`}
          fill="none"
          stroke="#94a3b8"
          strokeWidth={2}
          className="cursor-pointer hover:stroke-red-500"
          onClick={() => handleDeleteEdge(edge.id)}
        />
        {/* Arrow head */}
        <circle cx={end.x} cy={end.y} r={4} fill="#94a3b8" />
      </g>
    );
  };

  const renderNode = (node: Node) => {
    const isSelected = node.id === selectedNodeId;
    const color = getNodeColor(node.type);

    return (
      <g
        key={node.id}
        transform={`translate(${node.position.x}, ${node.position.y})`}
        onMouseDown={(e) => handleMouseDown(e, node.id)}
        onMouseUp={(e) => handleMouseUp(e, node.id)}
        className="cursor-move"
      >
        {/* Node background */}
        <rect
          width={160}
          height={60}
          rx={8}
          fill="white"
          stroke={isSelected ? color : '#e2e8f0'}
          strokeWidth={isSelected ? 2 : 1}
          className="drop-shadow-sm"
        />

        {/* Node type indicator */}
        <rect width={4} height={60} rx={2} fill={color} />

        {/* Node label */}
        <text x={16} y={24} className="text-sm font-medium fill-gray-900">
          {node.data.label}
        </text>

        {/* Node type */}
        <text x={16} y={44} className="text-xs fill-gray-500">
          {node.type === 'step' ? node.data.agent || 'Unassigned' : node.type}
        </text>

        {/* Connection handle */}
        <circle
          cx={160}
          cy={30}
          r={6}
          fill={connecting === node.id ? color : '#e2e8f0'}
          stroke={color}
          strokeWidth={2}
          className="cursor-crosshair"
        />
      </g>
    );
  };

  return (
    <div className="relative w-full h-full bg-gray-50 rounded-lg border border-gray-200 overflow-hidden">
      {/* Instructions */}
      <div className="absolute top-2 left-2 text-xs text-gray-500 bg-white px-2 py-1 rounded shadow-sm z-10">
        Drag to move • Shift+drag to connect • Click edge to delete
      </div>

      <svg
        ref={canvasRef}
        className="w-full h-full"
        onMouseMove={handleMouseMove}
        onMouseUp={() => handleMouseUp({} as React.MouseEvent)}
        onClick={handleCanvasClick}
      >
        {/* Grid pattern */}
        <defs>
          <pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse">
            <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#e5e7eb" strokeWidth="0.5" />
          </pattern>
        </defs>
        <rect width="100%" height="100%" fill="url(#grid)" />

        {/* Edges */}
        {edges.map(renderEdge)}

        {/* Connecting line */}
        {connecting && (
          <line
            x1={getNodeCenter(nodes.find((n) => n.id === connecting)!).x}
            y1={getNodeCenter(nodes.find((n) => n.id === connecting)!).y}
            x2={mousePos.x}
            y2={mousePos.y}
            stroke="#3b82f6"
            strokeWidth={2}
            strokeDasharray="5,5"
          />
        )}

        {/* Nodes */}
        {nodes.map(renderNode)}
      </svg>
    </div>
  );
};

export default WorkflowCanvas;
