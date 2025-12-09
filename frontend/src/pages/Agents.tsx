import React, { useEffect, useState } from 'react';
import { Card, CardHeader, CardBody, CardTitle, Button, StatusBadge, Spinner, EmptyState, Table, Modal, Input, TextArea, Select } from '../components/ui';
import { agentsApi } from '../api';
import type { Agent, AgentStatus } from '../types';

interface AgentFormData {
  name: string;
  role: string;
  capabilities: string;
  model: string;
  maxConcurrentTasks: number;
}

const initialFormData: AgentFormData = {
  name: '',
  role: '',
  capabilities: '',
  model: 'gpt-4',
  maxConcurrentTasks: 5,
};

export const Agents: React.FC = () => {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [formData, setFormData] = useState<AgentFormData>(initialFormData);
  const [editingAgent, setEditingAgent] = useState<Agent | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const fetchAgents = async () => {
    try {
      const data = await agentsApi.list();
      setAgents(data);
    } catch (error) {
      console.error('Failed to fetch agents:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAgents();
  }, []);

  const handleOpenModal = (agent?: Agent) => {
    if (agent) {
      setEditingAgent(agent);
      setFormData({
        name: agent.name,
        role: agent.role,
        capabilities: agent.capabilities.join(', '),
        model: agent.model,
        maxConcurrentTasks: agent.maxConcurrentTasks,
      });
    } else {
      setEditingAgent(null);
      setFormData(initialFormData);
    }
    setIsModalOpen(true);
  };

  const handleCloseModal = () => {
    setIsModalOpen(false);
    setEditingAgent(null);
    setFormData(initialFormData);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);

    try {
      const agentData = {
        name: formData.name,
        role: formData.role,
        capabilities: formData.capabilities.split(',').map((c) => c.trim()).filter(Boolean),
        model: formData.model,
        maxConcurrentTasks: formData.maxConcurrentTasks,
      };

      if (editingAgent) {
        await agentsApi.update(editingAgent.id, agentData);
      } else {
        await agentsApi.create(agentData);
      }

      handleCloseModal();
      fetchAgents();
    } catch (error) {
      console.error('Failed to save agent:', error);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (agentId: string) => {
    if (!window.confirm('Are you sure you want to delete this agent?')) {
      return;
    }

    try {
      await agentsApi.delete(agentId);
      fetchAgents();
    } catch (error) {
      console.error('Failed to delete agent:', error);
    }
  };

  const handleStatusChange = async (agentId: string, status: AgentStatus) => {
    try {
      await agentsApi.updateStatus(agentId, status);
      fetchAgents();
    } catch (error) {
      console.error('Failed to update agent status:', error);
    }
  };

  const columns = [
    {
      key: 'name' as const,
      header: 'Name',
      render: (agent: Agent) => (
        <div>
          <p className="font-medium text-gray-900">{agent.name}</p>
          <p className="text-sm text-gray-500">{agent.role}</p>
        </div>
      ),
    },
    {
      key: 'capabilities' as const,
      header: 'Capabilities',
      render: (agent: Agent) => (
        <div className="flex flex-wrap gap-1">
          {agent.capabilities.slice(0, 3).map((cap) => (
            <span key={cap} className="px-2 py-0.5 text-xs bg-gray-100 text-gray-700 rounded">
              {cap}
            </span>
          ))}
          {agent.capabilities.length > 3 && (
            <span className="px-2 py-0.5 text-xs bg-gray-100 text-gray-700 rounded">
              +{agent.capabilities.length - 3}
            </span>
          )}
        </div>
      ),
    },
    {
      key: 'model' as const,
      header: 'Model',
      render: (agent: Agent) => <span className="text-sm text-gray-600">{agent.model}</span>,
    },
    {
      key: 'currentTasks' as const,
      header: 'Tasks',
      render: (agent: Agent) => (
        <span className="text-sm text-gray-600">
          {agent.currentTasks} / {agent.maxConcurrentTasks}
        </span>
      ),
    },
    {
      key: 'status' as const,
      header: 'Status',
      render: (agent: Agent) => <StatusBadge status={agent.status} />,
    },
    {
      key: 'actions' as const,
      header: '',
      render: (agent: Agent) => (
        <div className="flex items-center space-x-2">
          {agent.status === 'available' ? (
            <Button size="sm" variant="ghost" onClick={() => handleStatusChange(agent.id, 'paused')}>
              Pause
            </Button>
          ) : agent.status === 'paused' ? (
            <Button size="sm" variant="ghost" onClick={() => handleStatusChange(agent.id, 'available')}>
              Resume
            </Button>
          ) : null}
          <Button size="sm" variant="ghost" onClick={() => handleOpenModal(agent)}>
            Edit
          </Button>
          <Button size="sm" variant="danger" onClick={() => handleDelete(agent.id)}>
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
          <h1 className="text-2xl font-bold text-gray-900">Agents</h1>
          <p className="text-gray-500 mt-1">Manage your AI agents</p>
        </div>
        <Button onClick={() => handleOpenModal()}>
          Create Agent
        </Button>
      </div>

      {/* Agents table */}
      <Card>
        <CardHeader>
          <CardTitle>All Agents ({agents.length})</CardTitle>
        </CardHeader>
        <CardBody noPadding>
          {agents.length === 0 ? (
            <EmptyState
              icon={
                <svg className="w-full h-full" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                </svg>
              }
              title="No agents yet"
              description="Create your first AI agent to get started."
              action={<Button onClick={() => handleOpenModal()}>Create Agent</Button>}
            />
          ) : (
            <Table data={agents} columns={columns} rowKey="id" />
          )}
        </CardBody>
      </Card>

      {/* Create/Edit Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={handleCloseModal}
        title={editingAgent ? 'Edit Agent' : 'Create Agent'}
        size="lg"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <Input
            label="Name"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            placeholder="e.g., Code Review Agent"
            required
          />

          <Input
            label="Role"
            value={formData.role}
            onChange={(e) => setFormData({ ...formData, role: e.target.value })}
            placeholder="e.g., Senior Code Reviewer"
            required
          />

          <TextArea
            label="Capabilities"
            value={formData.capabilities}
            onChange={(e) => setFormData({ ...formData, capabilities: e.target.value })}
            placeholder="code-review, testing, documentation (comma-separated)"
            hint="Enter capabilities separated by commas"
            rows={3}
          />

          <Select
            label="Model"
            value={formData.model}
            onChange={(e) => setFormData({ ...formData, model: e.target.value })}
            options={[
              { value: 'gpt-4', label: 'GPT-4' },
              { value: 'gpt-4-turbo', label: 'GPT-4 Turbo' },
              { value: 'gpt-3.5-turbo', label: 'GPT-3.5 Turbo' },
              { value: 'claude-3-opus', label: 'Claude 3 Opus' },
              { value: 'claude-3-sonnet', label: 'Claude 3 Sonnet' },
            ]}
          />

          <Input
            label="Max Concurrent Tasks"
            type="number"
            value={formData.maxConcurrentTasks}
            onChange={(e) => setFormData({ ...formData, maxConcurrentTasks: parseInt(e.target.value) || 1 })}
            min={1}
            max={20}
          />

          <div className="flex justify-end space-x-3 pt-4">
            <Button type="button" variant="secondary" onClick={handleCloseModal}>
              Cancel
            </Button>
            <Button type="submit" loading={submitting}>
              {editingAgent ? 'Update Agent' : 'Create Agent'}
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default Agents;
