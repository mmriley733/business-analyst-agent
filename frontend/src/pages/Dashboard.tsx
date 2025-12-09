import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Card, CardHeader, CardBody, CardTitle, StatsCard, StatusBadge, Spinner } from '../components/ui';
import { agentsApi, tasksApi, workflowsApi, executionsApi } from '../api';
import type { Agent, Task, WorkflowExecution } from '../types';

interface DashboardStats {
  totalAgents: number;
  availableAgents: number;
  pendingTasks: number;
  runningExecutions: number;
}

export const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [recentAgents, setRecentAgents] = useState<Agent[]>([]);
  const [recentTasks, setRecentTasks] = useState<Task[]>([]);
  const [recentExecutions, setRecentExecutions] = useState<WorkflowExecution[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [agents, taskStats, executions] = await Promise.all([
          agentsApi.list(),
          tasksApi.getStats(),
          executionsApi.list(),
        ]);

        setStats({
          totalAgents: agents.length,
          availableAgents: agents.filter((a) => a.status === 'available').length,
          pendingTasks: taskStats.pending,
          runningExecutions: executions.filter((e) => e.status === 'running').length,
        });

        setRecentAgents(agents.slice(0, 5));

        const tasks = await tasksApi.list();
        setRecentTasks(tasks.slice(0, 5));
        setRecentExecutions(executions.slice(0, 5));
      } catch (error) {
        console.error('Failed to fetch dashboard data:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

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
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Dashboard</h1>
        <p className="text-gray-500 mt-1">Overview of your AI Agent Suite</p>
      </div>

      {/* Stats cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <StatsCard
          title="Total Agents"
          value={stats?.totalAgents ?? 0}
          variant="primary"
          icon={
            <svg className="w-full h-full" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
            </svg>
          }
        />
        <StatsCard
          title="Available Agents"
          value={stats?.availableAgents ?? 0}
          variant="success"
          icon={
            <svg className="w-full h-full" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          }
        />
        <StatsCard
          title="Pending Tasks"
          value={stats?.pendingTasks ?? 0}
          variant="warning"
          icon={
            <svg className="w-full h-full" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          }
        />
        <StatsCard
          title="Running Executions"
          value={stats?.runningExecutions ?? 0}
          variant="primary"
          icon={
            <svg className="w-full h-full" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          }
        />
      </div>

      {/* Recent items */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Recent Agents */}
        <Card>
          <CardHeader action={<Link to="/agents" className="text-sm text-primary-600 hover:text-primary-700">View all</Link>}>
            <CardTitle>Recent Agents</CardTitle>
          </CardHeader>
          <CardBody noPadding>
            <div className="divide-y divide-gray-200">
              {recentAgents.length === 0 ? (
                <p className="px-6 py-4 text-gray-500">No agents available</p>
              ) : (
                recentAgents.map((agent) => (
                  <div key={agent.id} className="px-6 py-4 flex items-center justify-between hover:bg-gray-50">
                    <div>
                      <p className="font-medium text-gray-900">{agent.name}</p>
                      <p className="text-sm text-gray-500">{agent.role}</p>
                    </div>
                    <StatusBadge status={agent.status} />
                  </div>
                ))
              )}
            </div>
          </CardBody>
        </Card>

        {/* Recent Executions */}
        <Card>
          <CardHeader action={<Link to="/executions" className="text-sm text-primary-600 hover:text-primary-700">View all</Link>}>
            <CardTitle>Recent Executions</CardTitle>
          </CardHeader>
          <CardBody noPadding>
            <div className="divide-y divide-gray-200">
              {recentExecutions.length === 0 ? (
                <p className="px-6 py-4 text-gray-500">No executions yet</p>
              ) : (
                recentExecutions.map((execution) => (
                  <div key={execution.executionId} className="px-6 py-4 flex items-center justify-between hover:bg-gray-50">
                    <div>
                      <p className="font-medium text-gray-900">{execution.workflowName}</p>
                      <p className="text-sm text-gray-500">{execution.executionId.slice(0, 8)}...</p>
                    </div>
                    <StatusBadge status={execution.status} />
                  </div>
                ))
              )}
            </div>
          </CardBody>
        </Card>

        {/* Recent Tasks */}
        <Card className="lg:col-span-2">
          <CardHeader action={<Link to="/tasks" className="text-sm text-primary-600 hover:text-primary-700">View all</Link>}>
            <CardTitle>Recent Tasks</CardTitle>
          </CardHeader>
          <CardBody noPadding>
            <div className="divide-y divide-gray-200">
              {recentTasks.length === 0 ? (
                <p className="px-6 py-4 text-gray-500">No tasks in queue</p>
              ) : (
                recentTasks.map((task) => (
                  <div key={task.taskId} className="px-6 py-4 flex items-center justify-between hover:bg-gray-50">
                    <div className="flex-1">
                      <p className="font-medium text-gray-900">{task.name}</p>
                      <p className="text-sm text-gray-500">
                        Capabilities: {task.requiredCapabilities.join(', ') || 'None'}
                      </p>
                    </div>
                    <div className="flex items-center space-x-3">
                      <StatusBadge status={task.status} />
                    </div>
                  </div>
                ))
              )}
            </div>
          </CardBody>
        </Card>
      </div>
    </div>
  );
};

export default Dashboard;
