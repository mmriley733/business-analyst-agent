import React from 'react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { Card } from '../ui';

interface WorkflowMetric {
  name: string;
  executions: number;
  successRate: number;
  avgDuration: number;
  p95Duration: number;
}

interface DurationDataPoint {
  date: string;
  avgDuration: number;
  p95Duration: number;
}

interface WorkflowPerformanceProps {
  workflows: WorkflowMetric[];
  durationTrend?: DurationDataPoint[];
}

const COLORS = ['#22c55e', '#3b82f6', '#8b5cf6', '#f59e0b', '#ef4444', '#06b6d4'];

export const WorkflowPerformanceTable: React.FC<{ workflows: WorkflowMetric[] }> = ({
  workflows,
}) => {
  const sortedWorkflows = [...workflows].sort((a, b) => b.executions - a.executions);

  return (
    <Card className="p-6">
      <h3 className="text-lg font-medium text-gray-900 mb-4">Workflow Performance</h3>
      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200">
          <thead>
            <tr>
              <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                Workflow
              </th>
              <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                Executions
              </th>
              <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                Success Rate
              </th>
              <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                Avg Duration
              </th>
              <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                P95 Duration
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-200">
            {sortedWorkflows.map((workflow, index) => (
              <tr key={workflow.name} className={index % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                <td className="px-4 py-3 text-sm font-medium text-gray-900">
                  {workflow.name}
                </td>
                <td className="px-4 py-3 text-sm text-gray-500 text-right">
                  {workflow.executions.toLocaleString()}
                </td>
                <td className="px-4 py-3 text-right">
                  <span
                    className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${
                      workflow.successRate >= 95
                        ? 'bg-green-100 text-green-800'
                        : workflow.successRate >= 80
                        ? 'bg-yellow-100 text-yellow-800'
                        : 'bg-red-100 text-red-800'
                    }`}
                  >
                    {workflow.successRate.toFixed(1)}%
                  </span>
                </td>
                <td className="px-4 py-3 text-sm text-gray-500 text-right">
                  {formatDuration(workflow.avgDuration)}
                </td>
                <td className="px-4 py-3 text-sm text-gray-500 text-right">
                  {formatDuration(workflow.p95Duration)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
};

export const WorkflowDistributionChart: React.FC<{ workflows: WorkflowMetric[] }> = ({
  workflows,
}) => {
  const data = workflows.map((w) => ({
    name: w.name,
    value: w.executions,
  }));

  return (
    <Card className="p-6">
      <h3 className="text-lg font-medium text-gray-900 mb-4">Execution Distribution</h3>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              cx="50%"
              cy="50%"
              innerRadius={60}
              outerRadius={80}
              paddingAngle={5}
              dataKey="value"
              label={({ name, percent }) => `${name} (${(percent * 100).toFixed(0)}%)`}
              labelLine={false}
            >
              {data.map((_, index) => (
                <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip
              formatter={(value: number) => [value.toLocaleString(), 'Executions']}
            />
          </PieChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
};

export const DurationTrendChart: React.FC<{ data: DurationDataPoint[] }> = ({ data }) => {
  return (
    <Card className="p-6">
      <h3 className="text-lg font-medium text-gray-900 mb-4">Duration Trends</h3>
      <div className="h-64">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
            <XAxis dataKey="date" tick={{ fontSize: 12 }} />
            <YAxis
              tick={{ fontSize: 12 }}
              tickFormatter={(value) => formatDuration(value)}
            />
            <Tooltip
              formatter={(value: number, name: string) => [
                formatDuration(value),
                name === 'avgDuration' ? 'Average' : 'P95',
              ]}
            />
            <Area
              type="monotone"
              dataKey="avgDuration"
              stackId="1"
              stroke="#3b82f6"
              fill="#93c5fd"
            />
            <Area
              type="monotone"
              dataKey="p95Duration"
              stackId="2"
              stroke="#8b5cf6"
              fill="#c4b5fd"
              fillOpacity={0.3}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
};

function formatDuration(ms: number): string {
  if (ms < 1000) return `${ms}ms`;
  if (ms < 60000) return `${(ms / 1000).toFixed(1)}s`;
  if (ms < 3600000) return `${(ms / 60000).toFixed(1)}m`;
  return `${(ms / 3600000).toFixed(1)}h`;
}

export const WorkflowPerformance: React.FC<WorkflowPerformanceProps> = ({
  workflows,
  durationTrend,
}) => {
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <WorkflowPerformanceTable workflows={workflows} />
        <WorkflowDistributionChart workflows={workflows} />
      </div>
      {durationTrend && <DurationTrendChart data={durationTrend} />}
    </div>
  );
};

export default WorkflowPerformance;
