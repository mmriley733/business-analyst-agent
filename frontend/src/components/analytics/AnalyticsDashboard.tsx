import React, { useState, useEffect } from 'react';
import { StatsCard, Card, Button } from '../ui';
import { ExecutionChart } from './ExecutionChart';
import { AgentUtilizationChart, AgentUtilizationGauge } from './AgentUtilizationChart';
import { WorkflowPerformanceTable, WorkflowDistributionChart, DurationTrendChart } from './WorkflowPerformance';
import { format, subDays, startOfDay } from 'date-fns';

interface AnalyticsData {
  summary: {
    totalExecutions: number;
    successRate: number;
    avgDuration: number;
    activeAgents: number;
    executionsChange: number;
    successRateChange: number;
  };
  executionTrend: Array<{
    date: string;
    completed: number;
    failed: number;
    total: number;
    successRate: number;
  }>;
  agentUtilization: Array<{
    name: string;
    tasksCompleted: number;
    tasksActive: number;
    utilization: number;
    avgDuration: number;
  }>;
  workflowMetrics: Array<{
    name: string;
    executions: number;
    successRate: number;
    avgDuration: number;
    p95Duration: number;
  }>;
  durationTrend: Array<{
    date: string;
    avgDuration: number;
    p95Duration: number;
  }>;
}

interface AnalyticsDashboardProps {
  data?: AnalyticsData;
  onRefresh?: () => void;
  onExport?: (format: 'csv' | 'json') => void;
  isLoading?: boolean;
}

// Generate mock data for demo purposes
const generateMockData = (): AnalyticsData => {
  const today = startOfDay(new Date());
  const executionTrend = Array.from({ length: 14 }, (_, i) => {
    const date = subDays(today, 13 - i);
    const completed = Math.floor(Math.random() * 50) + 30;
    const failed = Math.floor(Math.random() * 5);
    return {
      date: format(date, 'MMM dd'),
      completed,
      failed,
      total: completed + failed,
      successRate: (completed / (completed + failed)) * 100,
    };
  });

  const agentUtilization = [
    { name: 'Dev', tasksCompleted: 156, tasksActive: 3, utilization: 75, avgDuration: 45 },
    { name: 'Quinn', tasksCompleted: 89, tasksActive: 2, utilization: 60, avgDuration: 32 },
    { name: 'Betty', tasksCompleted: 234, tasksActive: 5, utilization: 85, avgDuration: 15 },
    { name: 'Max', tasksCompleted: 67, tasksActive: 1, utilization: 40, avgDuration: 90 },
    { name: 'Felix', tasksCompleted: 112, tasksActive: 2, utilization: 55, avgDuration: 38 },
    { name: 'Nova', tasksCompleted: 45, tasksActive: 0, utilization: 20, avgDuration: 120 },
  ];

  const workflowMetrics = [
    { name: 'Code Review', executions: 450, successRate: 96.5, avgDuration: 180000, p95Duration: 300000 },
    { name: 'Deployment', executions: 120, successRate: 92.1, avgDuration: 420000, p95Duration: 600000 },
    { name: 'Testing', executions: 380, successRate: 98.2, avgDuration: 240000, p95Duration: 400000 },
    { name: 'Security Scan', executions: 200, successRate: 99.0, avgDuration: 120000, p95Duration: 180000 },
  ];

  const durationTrend = Array.from({ length: 14 }, (_, i) => {
    const date = subDays(today, 13 - i);
    return {
      date: format(date, 'MMM dd'),
      avgDuration: Math.floor(Math.random() * 100000) + 100000,
      p95Duration: Math.floor(Math.random() * 150000) + 200000,
    };
  });

  const totalExecutions = executionTrend.reduce((sum, d) => sum + d.total, 0);
  const totalCompleted = executionTrend.reduce((sum, d) => sum + d.completed, 0);

  return {
    summary: {
      totalExecutions,
      successRate: (totalCompleted / totalExecutions) * 100,
      avgDuration: 215000,
      activeAgents: agentUtilization.filter((a) => a.tasksActive > 0).length,
      executionsChange: 12,
      successRateChange: 2.5,
    },
    executionTrend,
    agentUtilization,
    workflowMetrics,
    durationTrend,
  };
};

export const AnalyticsDashboard: React.FC<AnalyticsDashboardProps> = ({
  data: propData,
  onRefresh,
  onExport,
  isLoading = false,
}) => {
  const [data, setData] = useState<AnalyticsData | null>(propData || null);
  const [timeRange, setTimeRange] = useState<'7d' | '14d' | '30d'>('14d');

  useEffect(() => {
    if (!propData) {
      // Load mock data for demo
      setData(generateMockData());
    } else {
      setData(propData);
    }
  }, [propData]);

  if (!data) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600" />
      </div>
    );
  }

  const formatDuration = (ms: number): string => {
    if (ms < 60000) return `${(ms / 1000).toFixed(0)}s`;
    return `${(ms / 60000).toFixed(1)}m`;
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold text-gray-900">Analytics Dashboard</h2>
        <div className="flex items-center space-x-4">
          {/* Time Range Selector */}
          <div className="flex items-center space-x-2">
            {(['7d', '14d', '30d'] as const).map((range) => (
              <button
                key={range}
                onClick={() => setTimeRange(range)}
                className={`px-3 py-1 text-sm rounded-md ${
                  timeRange === range
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                }`}
              >
                {range === '7d' ? '7 Days' : range === '14d' ? '14 Days' : '30 Days'}
              </button>
            ))}
          </div>

          {/* Actions */}
          {onExport && (
            <div className="flex items-center space-x-2">
              <Button variant="secondary" size="sm" onClick={() => onExport('csv')}>
                Export CSV
              </Button>
              <Button variant="secondary" size="sm" onClick={() => onExport('json')}>
                Export JSON
              </Button>
            </div>
          )}

          {onRefresh && (
            <Button variant="primary" size="sm" onClick={onRefresh} loading={isLoading}>
              Refresh
            </Button>
          )}
        </div>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatsCard
          title="Total Executions"
          value={data.summary.totalExecutions.toLocaleString()}
          variant="primary"
          change={{
            value: data.summary.executionsChange,
            type: data.summary.executionsChange >= 0 ? 'increase' : 'decrease',
          }}
          icon={
            <svg fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 10V3L4 14h7v7l9-11h-7z" />
            </svg>
          }
        />
        <StatsCard
          title="Success Rate"
          value={`${data.summary.successRate.toFixed(1)}%`}
          variant="success"
          change={{
            value: data.summary.successRateChange,
            type: data.summary.successRateChange >= 0 ? 'increase' : 'decrease',
          }}
          icon={
            <svg fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          }
        />
        <StatsCard
          title="Avg Duration"
          value={formatDuration(data.summary.avgDuration)}
          variant="default"
          icon={
            <svg fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          }
        />
        <StatsCard
          title="Active Agents"
          value={data.summary.activeAgents}
          variant="primary"
          icon={
            <svg fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
          }
        />
      </div>

      {/* Execution Trends */}
      <ExecutionChart data={data.executionTrend} title="Execution Trends (Last 14 Days)" />

      {/* Agent Utilization */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <AgentUtilizationChart data={data.agentUtilization} />
        <AgentUtilizationGauge agents={data.agentUtilization} />
      </div>

      {/* Workflow Performance */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <WorkflowPerformanceTable workflows={data.workflowMetrics} />
        <WorkflowDistributionChart workflows={data.workflowMetrics} />
      </div>

      {/* Duration Trends */}
      <DurationTrendChart data={data.durationTrend} />
    </div>
  );
};

export default AnalyticsDashboard;
