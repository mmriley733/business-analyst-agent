import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card, CardHeader, CardBody, CardTitle, Button, StatusBadge, Spinner, EmptyState, Table, Modal, Input, TextArea } from '../components/ui';
import { workflowsApi, executionsApi } from '../api';
import type { Workflow } from '../types';

interface WorkflowFormData {
  name: string;
  description: string;
}

const initialFormData: WorkflowFormData = {
  name: '',
  description: '',
};

export const Workflows: React.FC = () => {
  const navigate = useNavigate();
  const [workflows, setWorkflows] = useState<Workflow[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [formData, setFormData] = useState<WorkflowFormData>(initialFormData);
  const [editingWorkflow, setEditingWorkflow] = useState<Workflow | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const fetchWorkflows = async () => {
    try {
      const data = await workflowsApi.list();
      setWorkflows(data);
    } catch (error) {
      console.error('Failed to fetch workflows:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchWorkflows();
  }, []);

  const handleOpenModal = (workflow?: Workflow) => {
    if (workflow) {
      // Navigate to builder for editing
      navigate(`/workflows/${workflow.id}/edit`);
    } else {
      // Navigate to builder for new workflow
      navigate('/workflows/new');
    }
  };

  const handleOpenQuickCreate = () => {
    setEditingWorkflow(null);
    setFormData(initialFormData);
    setIsModalOpen(true);
  };

  const handleCloseModal = () => {
    setIsModalOpen(false);
    setEditingWorkflow(null);
    setFormData(initialFormData);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);

    try {
      if (editingWorkflow) {
        await workflowsApi.update(editingWorkflow.id, formData);
      } else {
        await workflowsApi.create({
          ...formData,
          steps: [],
        });
      }

      handleCloseModal();
      fetchWorkflows();
    } catch (error) {
      console.error('Failed to save workflow:', error);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (workflowId: string) => {
    if (!window.confirm('Are you sure you want to delete this workflow?')) {
      return;
    }

    try {
      await workflowsApi.delete(workflowId);
      fetchWorkflows();
    } catch (error) {
      console.error('Failed to delete workflow:', error);
    }
  };

  const handleExecute = async (workflowId: string) => {
    try {
      const execution = await executionsApi.start(workflowId);
      navigate(`/executions?id=${execution.executionId}`);
    } catch (error) {
      console.error('Failed to start execution:', error);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const columns = [
    {
      key: 'name' as const,
      header: 'Name',
      render: (workflow: Workflow) => (
        <div>
          <p className="font-medium text-gray-900">{workflow.name}</p>
          <p className="text-sm text-gray-500 truncate max-w-xs">{workflow.description || 'No description'}</p>
        </div>
      ),
    },
    {
      key: 'steps' as const,
      header: 'Steps',
      render: (workflow: Workflow) => (
        <span className="text-sm text-gray-600">{workflow.steps.length} steps</span>
      ),
    },
    {
      key: 'status' as const,
      header: 'Status',
      render: (workflow: Workflow) => <StatusBadge status={workflow.status} />,
    },
    {
      key: 'createdAt' as const,
      header: 'Created',
      render: (workflow: Workflow) => (
        <span className="text-sm text-gray-600">{formatDate(workflow.createdAt)}</span>
      ),
    },
    {
      key: 'actions' as const,
      header: '',
      render: (workflow: Workflow) => (
        <div className="flex items-center space-x-2">
          <Button
            size="sm"
            variant="primary"
            onClick={() => handleExecute(workflow.id)}
            disabled={workflow.steps.length === 0}
          >
            Execute
          </Button>
          <Button size="sm" variant="ghost" onClick={() => handleOpenModal(workflow)}>
            Edit
          </Button>
          <Button size="sm" variant="danger" onClick={() => handleDelete(workflow.id)}>
            Delete
          </Button>
        </div>
      ),
    },
  ];

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Spinner size="lg" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Workflows</h1>
          <p className="text-gray-500 mt-1">Design and manage your workflows</p>
        </div>
        <div className="flex items-center space-x-3">
          <Button variant="secondary" onClick={handleOpenQuickCreate}>
            Quick Create
          </Button>
          <Button onClick={() => handleOpenModal()}>
            Workflow Builder
          </Button>
        </div>
      </div>

      {/* Workflows table */}
      <Card>
        <CardHeader>
          <CardTitle>All Workflows ({workflows.length})</CardTitle>
        </CardHeader>
        <CardBody noPadding>
          {workflows.length === 0 ? (
            <EmptyState
              icon={
                <svg className="w-full h-full" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 5a1 1 0 011-1h14a1 1 0 011 1v2a1 1 0 01-1 1H5a1 1 0 01-1-1V5zM4 13a1 1 0 011-1h6a1 1 0 011 1v6a1 1 0 01-1 1H5a1 1 0 01-1-1v-6zM16 13a1 1 0 011-1h2a1 1 0 011 1v6a1 1 0 01-1 1h-2a1 1 0 01-1-1v-6z" />
                </svg>
              }
              title="No workflows yet"
              description="Create your first workflow to orchestrate agent tasks."
              action={<Button onClick={() => navigate('/workflows/new')}>Open Workflow Builder</Button>}
            />
          ) : (
            <Table data={workflows} columns={columns} rowKey="id" />
          )}
        </CardBody>
      </Card>

      {/* Create/Edit Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={handleCloseModal}
        title={editingWorkflow ? 'Edit Workflow' : 'Create Workflow'}
        size="lg"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <Input
            label="Name"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            placeholder="e.g., Code Review Pipeline"
            required
          />

          <TextArea
            label="Description"
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            placeholder="Describe what this workflow does..."
            rows={3}
          />

          <div className="flex justify-end space-x-3 pt-4">
            <Button type="button" variant="secondary" onClick={handleCloseModal}>
              Cancel
            </Button>
            <Button type="submit" loading={submitting}>
              {editingWorkflow ? 'Update Workflow' : 'Create Workflow'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default Workflows;
