import React, { useEffect, useState } from 'react';
import { Card, CardHeader, CardBody, CardTitle, Button, StatusBadge, PriorityBadge, Spinner, EmptyState, Table, Modal, Input, TextArea, Select } from '../components/ui';
import { tasksApi, agentsApi } from '../api';
import type { Task, Agent, TaskPriority } from '../types';

interface TaskFormData {
  name: string;
  description: string;
  requiredCapabilities: string;
  priority: TaskPriority;
  input: string;
}

const initialFormData: TaskFormData = {
  name: '',
  description: '',
  requiredCapabilities: '',
  priority: 'medium',
  input: '{}',
};

export const Tasks: React.FC = () => {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [agents, setAgents] = useState<Agent[]>([]);
  const [loading, setLoading] = useState(true);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [formData, setFormData] = useState<TaskFormData>(initialFormData);
  const [submitting, setSubmitting] = useState(false);
  const [filter, setFilter] = useState<string>('all');

  const fetchData = async () => {
    try {
      const [tasksData, agentsData] = await Promise.all([
        tasksApi.list(),
        agentsApi.list(),
      ]);
      setTasks(tasksData);
      setAgents(agentsData);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();

    // Poll for updates every 3 seconds
    const interval = setInterval(fetchData, 3000);
    return () => clearInterval(interval);
  }, []);

  const handleOpenModal = () => {
    setFormData(initialFormData);
    setIsModalOpen(true);
  };

  const handleCloseModal = () => {
    setIsModalOpen(false);
    setFormData(initialFormData);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);

    try {
      let parsedInput = {};
      try {
        parsedInput = JSON.parse(formData.input);
      } catch {
        // Keep empty object if invalid JSON
      }

      await tasksApi.create({
        name: formData.name,
        description: formData.description,
        requiredCapabilities: formData.requiredCapabilities.split(',').map((c) => c.trim()).filter(Boolean),
        priority: formData.priority,
        input: parsedInput,
      });

      handleCloseModal();
      fetchData();
    } catch (error) {
      console.error('Failed to create task:', error);
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancel = async (taskId: string) => {
    if (!window.confirm('Are you sure you want to cancel this task?')) {
      return;
    }

    try {
      await tasksApi.cancel(taskId);
      fetchData();
    } catch (error) {
      console.error('Failed to cancel task:', error);
    }
  };

  const handleAssign = async (taskId: string, agentId: string) => {
    try {
      await tasksApi.assign(taskId, agentId);
      fetchData();
    } catch (error) {
      console.error('Failed to assign task:', error);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const filteredTasks = filter === 'all'
    ? tasks
    : tasks.filter((t) => t.status === filter);

  const getAgentName = (agentId?: string) => {
    if (!agentId) return 'Unassigned';
    const agent = agents.find((a) => a.id === agentId);
    return agent?.name || agentId.slice(0, 8) + '...';
  };

  const availableAgents = agents.filter((a) => a.status === 'available');

  const columns = [
    {
      key: 'name' as const,
      header: 'Task',
      render: (task: Task) => (
        <div>
          <p className="font-medium text-gray-900">{task.name}</p>
          <p className="text-sm text-gray-500 font-mono">{task.taskId.slice(0, 8)}...</p>
        </div>
      ),
    },
    {
      key: 'requiredCapabilities' as const,
      header: 'Capabilities',
      render: (task: Task) => (
        <div className="flex flex-wrap gap-1">
          {task.requiredCapabilities.slice(0, 2).map((cap) => (
            <span key={cap} className="px-2 py-0.5 text-xs bg-gray-100 text-gray-700 rounded">
              {cap}
            </span>
          ))}
          {task.requiredCapabilities.length > 2 && (
            <span className="px-2 py-0.5 text-xs bg-gray-100 text-gray-700 rounded">
              +{task.requiredCapabilities.length - 2}
            </span>
          )}
        </div>
      ),
    },
    {
      key: 'priority' as const,
      header: 'Priority',
      render: (task: Task) => <PriorityBadge priority={task.priority} />,
    },
    {
      key: 'assignedAgentId' as const,
      header: 'Agent',
      render: (task: Task) => (
        <span className="text-sm text-gray-600">
          {getAgentName(task.assignedAgentId)}
        </span>
      ),
    },
    {
      key: 'status' as const,
      header: 'Status',
      render: (task: Task) => <StatusBadge status={task.status} />,
    },
    {
      key: 'createdAt' as const,
      header: 'Created',
      render: (task: Task) => (
        <span className="text-sm text-gray-600">{formatDate(task.createdAt)}</span>
      ),
    },
    {
      key: 'actions' as const,
      header: '',
      render: (task: Task) => (
        <div className="flex items-center space-x-2">
          {task.status === 'pending' && availableAgents.length > 0 && (
            <select
              className="text-sm border border-gray-300 rounded px-2 py-1"
              onChange={(e) => {
                if (e.target.value) {
                  handleAssign(task.taskId, e.target.value);
                }
              }}
              defaultValue=""
            >
              <option value="">Assign to...</option>
              {availableAgents.map((agent) => (
                <option key={agent.id} value={agent.id}>
                  {agent.name}
                </option>
              ))}
            </select>
          )}
          {(task.status === 'pending' || task.status === 'running') && (
            <Button size="sm" variant="danger" onClick={() => handleCancel(task.taskId)}>
              Cancel
            </Button>
          )}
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

  // Calculate stats
  const stats = {
    total: tasks.length,
    pending: tasks.filter((t) => t.status === 'pending').length,
    running: tasks.filter((t) => t.status === 'running').length,
    completed: tasks.filter((t) => t.status === 'completed').length,
    failed: tasks.filter((t) => t.status === 'failed').length,
  };

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Task Queue</h1>
          <p className="text-gray-500 mt-1">Monitor and manage queued tasks</p>
        </div>
        <Button onClick={handleOpenModal}>
          Create Task
        </Button>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-5 gap-4">
        {[
          { label: 'Total', value: stats.total, color: 'bg-gray-100' },
          { label: 'Pending', value: stats.pending, color: 'bg-yellow-100' },
          { label: 'Running', value: stats.running, color: 'bg-blue-100' },
          { label: 'Completed', value: stats.completed, color: 'bg-green-100' },
          { label: 'Failed', value: stats.failed, color: 'bg-red-100' },
        ].map((stat) => (
          <button
            key={stat.label}
            className={`p-4 rounded-lg ${stat.color} text-left transition-shadow hover:shadow-md ${
              filter === stat.label.toLowerCase() ? 'ring-2 ring-primary-500' : ''
            }`}
            onClick={() => setFilter(stat.label.toLowerCase() === 'total' ? 'all' : stat.label.toLowerCase())}
          >
            <p className="text-sm text-gray-600">{stat.label}</p>
            <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
          </button>
        ))}
      </div>

      {/* Tasks table */}
      <Card>
        <CardHeader>
          <CardTitle>
            {filter === 'all' ? 'All Tasks' : `${filter.charAt(0).toUpperCase() + filter.slice(1)} Tasks`} ({filteredTasks.length})
          </CardTitle>
        </CardHeader>
        <CardBody noPadding>
          {filteredTasks.length === 0 ? (
            <EmptyState
              icon={
                <svg className="w-full h-full" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                </svg>
              }
              title={filter === 'all' ? 'No tasks in queue' : `No ${filter} tasks`}
              description={filter === 'all' ? 'Create a task to get started.' : 'Tasks will appear here when available.'}
              action={filter === 'all' && <Button onClick={handleOpenModal}>Create Task</Button>}
            />
          ) : (
            <Table data={filteredTasks} columns={columns} rowKey="taskId" />
          )}
        </CardBody>
      </Card>

      {/* Create Task Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={handleCloseModal}
        title="Create Task"
        size="lg"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <Input
            label="Name"
            value={formData.name}
            onChange={(e) => setFormData({ ...formData, name: e.target.value })}
            placeholder="e.g., Review Pull Request #123"
            required
          />

          <TextArea
            label="Description"
            value={formData.description}
            onChange={(e) => setFormData({ ...formData, description: e.target.value })}
            placeholder="Describe what this task should accomplish..."
            rows={3}
          />

          <Input
            label="Required Capabilities"
            value={formData.requiredCapabilities}
            onChange={(e) => setFormData({ ...formData, requiredCapabilities: e.target.value })}
            placeholder="code-review, testing (comma-separated)"
            hint="Enter capabilities separated by commas"
          />

          <Select
            label="Priority"
            value={formData.priority}
            onChange={(e) => setFormData({ ...formData, priority: e.target.value as TaskPriority })}
            options={[
              { value: 'low', label: 'Low' },
              { value: 'medium', label: 'Medium' },
              { value: 'high', label: 'High' },
              { value: 'critical', label: 'Critical' },
            ]}
          />

          <TextArea
            label="Input (JSON)"
            value={formData.input}
            onChange={(e) => setFormData({ ...formData, input: e.target.value })}
            placeholder="{}"
            hint="JSON object with task input data"
            rows={4}
            className="font-mono text-sm"
          />

          <div className="flex justify-end space-x-3 pt-4">
            <Button type="button" variant="secondary" onClick={handleCloseModal}>
              Cancel
            </Button>
            <Button type="submit" loading={submitting}>
              Create Task
            </Button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

export default Tasks;
