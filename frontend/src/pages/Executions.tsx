import React, { useEffect, useState, useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Card, CardHeader, CardBody, CardTitle, Button, StatusBadge, Spinner, EmptyState, Table, Modal } from '../components/ui';
import { executionsApi } from '../api';
import type { WorkflowExecution, StepExecution } from '../types';

export const Executions: React.FC = () => {
  const [searchParams] = useSearchParams();
  const selectedId = searchParams.get('id');

  const [executions, setExecutions] = useState<WorkflowExecution[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedExecution, setSelectedExecution] = useState<WorkflowExecution | null>(null);
  const [detailsLoading, setDetailsLoading] = useState(false);
  const [isDetailsOpen, setIsDetailsOpen] = useState(false);

  const fetchExecutions = async () => {
    try {
      const data = await executionsApi.list();
      setExecutions(data);
    } catch (error) {
      console.error('Failed to fetch executions:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchExecutions();

    // Poll for updates every 5 seconds
    const interval = setInterval(fetchExecutions, 5000);
    return () => clearInterval(interval);
  }, []);

  // Auto-open details if execution ID is in URL
  useEffect(() => {
    if (selectedId && executions.length > 0) {
      const execution = executions.find((e) => e.executionId === selectedId);
      if (execution) {
        handleViewDetails(execution);
      }
    }
  }, [selectedId, executions]);

  const handleViewDetails = async (execution: WorkflowExecution) => {
    setIsDetailsOpen(true);
    setDetailsLoading(true);

    try {
      const details = await executionsApi.get(execution.executionId);
      setSelectedExecution(details);
    } catch (error) {
      console.error('Failed to fetch execution details:', error);
      setSelectedExecution(execution);
    } finally {
      setDetailsLoading(false);
    }
  };

  const handleCancel = async (executionId: string) => {
    if (!window.confirm('Are you sure you want to cancel this execution?')) {
      return;
    }

    try {
      await executionsApi.cancel(executionId);
      fetchExecutions();
      if (selectedExecution?.executionId === executionId) {
        const details = await executionsApi.get(executionId);
        setSelectedExecution(details);
      }
    } catch (error) {
      console.error('Failed to cancel execution:', error);
    }
  };

  const handleRetry = async (executionId: string) => {
    try {
      await executionsApi.retry(executionId);
      fetchExecutions();
    } catch (error) {
      console.error('Failed to retry execution:', error);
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

  const formatDuration = (startedAt: string, completedAt?: string) => {
    const start = new Date(startedAt).getTime();
    const end = completedAt ? new Date(completedAt).getTime() : Date.now();
    const durationMs = end - start;

    if (durationMs < 1000) return '<1s';
    if (durationMs < 60000) return `${Math.round(durationMs / 1000)}s`;
    if (durationMs < 3600000) return `${Math.round(durationMs / 60000)}m`;
    return `${Math.round(durationMs / 3600000)}h`;
  };

  const getStepStatusColor = (status: string) => {
    switch (status) {
      case 'completed':
        return 'bg-green-500';
      case 'running':
        return 'bg-blue-500 animate-pulse';
      case 'failed':
        return 'bg-red-500';
      case 'cancelled':
        return 'bg-gray-500';
      default:
        return 'bg-gray-300';
    }
  };

  const columns = [
    {
      key: 'workflowName' as const,
      header: 'Workflow',
      render: (execution: WorkflowExecution) => (
        <div>
          <p className="font-medium text-gray-900">{execution.workflowName}</p>
          <p className="text-sm text-gray-500 font-mono">{execution.executionId.slice(0, 8)}...</p>
        </div>
      ),
    },
    {
      key: 'progress' as const,
      header: 'Progress',
      render: (execution: WorkflowExecution) => (
        <div className="flex items-center space-x-2">
          <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden max-w-24">
            <div
              className="h-full bg-primary-600 transition-all"
              style={{ width: `${(execution.currentStep / (execution.totalSteps || 1)) * 100}%` }}
            />
          </div>
          <span className="text-sm text-gray-600">
            {execution.currentStep}/{execution.totalSteps}
          </span>
        </div>
      ),
    },
    {
      key: 'status' as const,
      header: 'Status',
      render: (execution: WorkflowExecution) => <StatusBadge status={execution.status} />,
    },
    {
      key: 'startedAt' as const,
      header: 'Started',
      render: (execution: WorkflowExecution) => (
        <span className="text-sm text-gray-600">{formatDate(execution.startedAt)}</span>
      ),
    },
    {
      key: 'duration' as const,
      header: 'Duration',
      render: (execution: WorkflowExecution) => (
        <span className="text-sm text-gray-600">
          {formatDuration(execution.startedAt, execution.completedAt)}
        </span>
      ),
    },
    {
      key: 'actions' as const,
      header: '',
      render: (execution: WorkflowExecution) => (
        <div className="flex items-center space-x-2">
          <Button size="sm" variant="ghost" onClick={() => handleViewDetails(execution)}>
            Details
          </Button>
          {execution.status === 'running' && (
            <Button size="sm" variant="danger" onClick={() => handleCancel(execution.executionId)}>
              Cancel
            </Button>
          )}
          {execution.status === 'failed' && (
            <Button size="sm" variant="primary" onClick={() => handleRetry(execution.executionId)}>
              Retry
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

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Executions</h1>
          <p className="text-gray-500 mt-1">Monitor workflow executions in real-time</p>
        </div>
        <Button variant="secondary" onClick={fetchExecutions}>
          Refresh
        </Button>
      </div>

      {/* Executions table */}
      <Card>
        <CardHeader>
          <CardTitle>All Executions ({executions.length})</CardTitle>
        </CardHeader>
        <CardBody noPadding>
          {executions.length === 0 ? (
            <EmptyState
              icon={
                <svg className="w-full h-full" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              }
              title="No executions yet"
              description="Execute a workflow to see results here."
            />
          ) : (
            <Table data={executions} columns={columns} rowKey="executionId" />
          )}
        </CardBody>
      </Card>

      {/* Execution Details Modal */}
      <Modal
        isOpen={isDetailsOpen}
        onClose={() => setIsDetailsOpen(false)}
        title="Execution Details"
        size="xl"
      >
        {detailsLoading ? (
          <div className="flex items-center justify-center h-64">
            <Spinner size="lg" />
          </div>
        ) : selectedExecution ? (
          <div className="space-y-6">
            {/* Execution summary */}
            <div className="grid grid-cols-2 gap-4">
              <div>
                <p className="text-sm text-gray-500">Workflow</p>
                <p className="font-medium">{selectedExecution.workflowName}</p>
              </div>
              <div>
                <p className="text-sm text-gray-500">Status</p>
                <StatusBadge status={selectedExecution.status} />
              </div>
              <div>
                <p className="text-sm text-gray-500">Started</p>
                <p className="font-medium">{formatDate(selectedExecution.startedAt)}</p>
              </div>
              <div>
                <p className="text-sm text-gray-500">Duration</p>
                <p className="font-medium">
                  {formatDuration(selectedExecution.startedAt, selectedExecution.completedAt)}
                </p>
              </div>
            </div>

            {/* Steps timeline */}
            <div>
              <h3 className="text-lg font-medium mb-4">Steps</h3>
              <div className="space-y-4">
                {selectedExecution.steps?.map((step: StepExecution, index: number) => (
                  <div key={step.stepId} className="flex items-start space-x-3">
                    <div className="flex flex-col items-center">
                      <div className={`w-3 h-3 rounded-full ${getStepStatusColor(step.status)}`} />
                      {index < (selectedExecution.steps?.length || 0) - 1 && (
                        <div className="w-0.5 h-8 bg-gray-200 mt-1" />
                      )}
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center justify-between">
                        <p className="font-medium text-gray-900">{step.stepName}</p>
                        <StatusBadge status={step.status} />
                      </div>
                      {step.agentId && (
                        <p className="text-sm text-gray-500">
                          Agent: {step.agentId.slice(0, 8)}...
                        </p>
                      )}
                      {step.error && (
                        <p className="text-sm text-red-600 mt-1">{step.error}</p>
                      )}
                      {step.output && (
                        <pre className="text-xs bg-gray-100 rounded p-2 mt-2 overflow-x-auto">
                          {JSON.stringify(step.output, null, 2)}
                        </pre>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Error message */}
            {selectedExecution.error && (
              <div className="p-4 bg-red-50 border border-red-200 rounded-md">
                <h4 className="text-sm font-medium text-red-800">Error</h4>
                <p className="text-sm text-red-600 mt-1">{selectedExecution.error}</p>
              </div>
            )}
          </div>
        ) : null}
      </Modal>
    </div>
  );
};

export default Executions;
