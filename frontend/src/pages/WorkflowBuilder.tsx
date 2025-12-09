import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Card, CardHeader, CardBody, CardTitle, Button, Input, TextArea, Spinner } from '../components/ui';
import { WorkflowCanvas, StepEditor } from '../components/workflow';
import { workflowsApi, agentsApi } from '../api';
import type { Agent, WorkflowStep } from '../types';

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

export const WorkflowBuilder: React.FC = () => {
  const { id } = useParams<{ id?: string }>();
  const navigate = useNavigate();
  const isEditing = Boolean(id);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [agents, setAgents] = useState<Agent[]>([]);

  // Workflow metadata
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');

  // Canvas state
  const [nodes, setNodes] = useState<Node[]>([
    { id: 'start', type: 'start', position: { x: 50, y: 200 }, data: { label: 'Start' } },
    { id: 'end', type: 'end', position: { x: 600, y: 200 }, data: { label: 'End' } },
  ]);
  const [edges, setEdges] = useState<Edge[]>([]);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const agentsData = await agentsApi.list();
        setAgents(agentsData);

        if (id) {
          const workflow = await workflowsApi.get(id);
          setName(workflow.name);
          setDescription(workflow.description || '');

          // Convert workflow steps to nodes
          const stepNodes: Node[] = workflow.steps.map((step, index) => ({
            id: `step-${index}`,
            type: 'step' as const,
            position: { x: 200 + index * 200, y: 200 },
            data: {
              label: step.name,
              name: step.name,
              agent: step.agent,
              task: step.task,
              requiredCapabilities: step.requiredCapabilities,
              timeout: step.timeout,
            },
          }));

          setNodes([
            { id: 'start', type: 'start', position: { x: 50, y: 200 }, data: { label: 'Start' } },
            ...stepNodes,
            { id: 'end', type: 'end', position: { x: 200 + workflow.steps.length * 200, y: 200 }, data: { label: 'End' } },
          ]);

          // Create edges based on dependsOn
          const newEdges: Edge[] = [];
          stepNodes.forEach((node, index) => {
            const step = workflow.steps[index];
            if (step.dependsOn && step.dependsOn.length > 0) {
              step.dependsOn.forEach((depName) => {
                const depIndex = workflow.steps.findIndex((s) => s.name === depName);
                if (depIndex !== -1) {
                  newEdges.push({
                    id: `step-${depIndex}-${node.id}`,
                    source: `step-${depIndex}`,
                    target: node.id,
                  });
                }
              });
            } else if (index === 0) {
              newEdges.push({ id: `start-${node.id}`, source: 'start', target: node.id });
            }
          });

          // Connect last step to end
          if (stepNodes.length > 0) {
            const lastNode = stepNodes[stepNodes.length - 1];
            newEdges.push({ id: `${lastNode.id}-end`, source: lastNode.id, target: 'end' });
          } else {
            newEdges.push({ id: 'start-end', source: 'start', target: 'end' });
          }

          setEdges(newEdges);
        }
      } catch (error) {
        console.error('Failed to fetch data:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [id]);

  const handleAddStep = useCallback(() => {
    const stepCount = nodes.filter((n) => n.type === 'step').length;
    const newNode: Node = {
      id: `step-${Date.now()}`,
      type: 'step',
      position: { x: 200 + stepCount * 150, y: 200 },
      data: {
        label: `Step ${stepCount + 1}`,
        timeout: 300,
        requiredCapabilities: [],
      },
    };
    setNodes([...nodes.slice(0, -1), newNode, nodes[nodes.length - 1]]);
    setSelectedNodeId(newNode.id);
  }, [nodes]);

  const handleNodeSelect = useCallback((node: Node | null) => {
    setSelectedNodeId(node?.id || null);
  }, []);

  const handleStepChange = useCallback(
    (stepData: Partial<WorkflowStep> & { label: string }) => {
      setNodes((prevNodes) =>
        prevNodes.map((node) =>
          node.id === selectedNodeId ? { ...node, data: stepData } : node
        )
      );
    },
    [selectedNodeId]
  );

  const handleDeleteStep = useCallback(() => {
    if (!selectedNodeId || selectedNodeId === 'start' || selectedNodeId === 'end') return;

    setNodes((prevNodes) => prevNodes.filter((n) => n.id !== selectedNodeId));
    setEdges((prevEdges) =>
      prevEdges.filter((e) => e.source !== selectedNodeId && e.target !== selectedNodeId)
    );
    setSelectedNodeId(null);
  }, [selectedNodeId]);

  const handleSave = async () => {
    if (!name.trim()) {
      alert('Please enter a workflow name');
      return;
    }

    setSaving(true);
    try {
      // Convert nodes and edges to workflow steps
      const stepNodes = nodes.filter((n) => n.type === 'step');
      const steps: WorkflowStep[] = stepNodes.map((node) => {
        // Find dependencies (nodes that connect to this node)
        const incomingEdges = edges.filter((e) => e.target === node.id);
        const dependsOn = incomingEdges
          .map((e) => {
            const sourceNode = stepNodes.find((n) => n.id === e.source);
            return sourceNode?.data.name || sourceNode?.data.label;
          })
          .filter(Boolean) as string[];

        return {
          name: node.data.name || node.data.label,
          agent: node.data.agent || '',
          task: node.data.task || '',
          requiredCapabilities: node.data.requiredCapabilities || [],
          dependsOn: dependsOn.length > 0 ? dependsOn : [],
          timeout: node.data.timeout || 300,
        };
      });

      const workflowData = {
        name,
        description,
        steps,
      };

      if (isEditing && id) {
        await workflowsApi.update(id, workflowData);
      } else {
        await workflowsApi.create(workflowData);
      }

      navigate('/workflows');
    } catch (error) {
      console.error('Failed to save workflow:', error);
    } finally {
      setSaving(false);
    }
  };

  const selectedNode = nodes.find((n) => n.id === selectedNodeId);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Spinner size="lg" />
      </div>
    );
  }

  return (
    <div className="h-full flex flex-col space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">
            {isEditing ? 'Edit Workflow' : 'Create Workflow'}
          </h1>
          <p className="text-gray-500 mt-1">Design your workflow visually</p>
        </div>
        <div className="flex items-center space-x-3">
          <Button variant="secondary" onClick={() => navigate('/workflows')}>
            Cancel
          </Button>
          <Button onClick={handleSave} loading={saving}>
            {isEditing ? 'Update Workflow' : 'Create Workflow'}
          </Button>
        </div>
      </div>

      {/* Main content */}
      <div className="flex-1 grid grid-cols-4 gap-4 min-h-0">
        {/* Canvas area */}
        <div className="col-span-3 flex flex-col space-y-4">
          {/* Workflow metadata */}
          <Card>
            <CardBody>
              <div className="grid grid-cols-2 gap-4">
                <Input
                  label="Workflow Name"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="e.g., Code Review Pipeline"
                  required
                />
                <Input
                  label="Description"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Brief description of the workflow"
                />
              </div>
            </CardBody>
          </Card>

          {/* Canvas */}
          <Card className="flex-1">
            <CardHeader
              action={
                <Button size="sm" onClick={handleAddStep}>
                  Add Step
                </Button>
              }
            >
              <CardTitle>Workflow Canvas</CardTitle>
            </CardHeader>
            <CardBody className="h-96">
              <WorkflowCanvas
                nodes={nodes}
                edges={edges}
                onNodesChange={setNodes}
                onEdgesChange={setEdges}
                onNodeSelect={handleNodeSelect}
                selectedNodeId={selectedNodeId}
              />
            </CardBody>
          </Card>
        </div>

        {/* Properties panel */}
        <div className="col-span-1">
          <Card className="h-full">
            <CardHeader>
              <CardTitle>Properties</CardTitle>
            </CardHeader>
            <CardBody>
              {selectedNode ? (
                <StepEditor
                  step={selectedNode.data}
                  agents={agents}
                  onChange={handleStepChange}
                  onDelete={handleDeleteStep}
                  isStartOrEnd={selectedNode.type !== 'step'}
                />
              ) : (
                <div className="text-center text-gray-500 py-8">
                  <svg
                    className="w-12 h-12 mx-auto text-gray-300"
                    fill="none"
                    viewBox="0 0 24 24"
                    stroke="currentColor"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M15 15l-2 5L9 9l11 4-5 2zm0 0l5 5M7.188 2.239l.777 2.897M5.136 7.965l-2.898-.777M13.95 4.05l-2.122 2.122m-5.657 5.656l-2.12 2.122"
                    />
                  </svg>
                  <p className="mt-2">Select a step to edit its properties</p>
                </div>
              )}
            </CardBody>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default WorkflowBuilder;
