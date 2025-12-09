import React, { useEffect, useState } from 'react';
import { Card, CardHeader, CardBody, CardTitle, StatsCard, Spinner, Select } from '../components/ui';
import { systemApi } from '../api';
import type { SystemMetrics, MetricPoint } from '../types';

// Simple chart component (would use recharts in production)
const SimpleChart: React.FC<{
  data: MetricPoint[];
  color: string;
  label: string;
}> = ({ data, color, label }) => {
  if (data.length === 0) {
    return <div className="h-32 flex items-center justify-center text-gray-400">No data</div>;
  }

  const max = Math.max(...data.map((d) => d.value));
  const min = Math.min(...data.map((d) => d.value));
  const range = max - min || 1;

  return (
    <div className="h-32">
      <div className="flex items-end h-24 space-x-1">
        {data.slice(-30).map((point, i) => {
          const height = ((point.value - min) / range) * 100;
          return (
            <div
              key={i}
              className="flex-1 rounded-t transition-all hover:opacity-75"
              style={{
                height: `${Math.max(height, 5)}%`,
                backgroundColor: color,
              }}
              title={`${point.value.toFixed(2)} at ${new Date(point.timestamp).toLocaleTimeString()}`}
            />
          );
        })}
      </div>
      <div className="flex justify-between mt-2 text-xs text-gray-500">
        <span>{min.toFixed(1)}</span>
        <span className="font-medium">{label}</span>
        <span>{max.toFixed(1)}</span>
      </div>
    </div>
  );
};

export const Metrics: React.FC = () => {
  const [metrics, setMetrics] = useState<SystemMetrics | null>(null);
  const [loading, setLoading] = useState(true);
  const [timeRange, setTimeRange] = useState('1h');

  const fetchMetrics = async () => {
    try {
      const data = await systemApi.getMetrics();
      setMetrics(data);
    } catch (error) {
      console.error('Failed to fetch metrics:', error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMetrics();

    // Refresh metrics every 30 seconds
    const interval = setInterval(fetchMetrics, 30000);
    return () => clearInterval(interval);
  }, [timeRange]);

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
          <h1 className="text-2xl font-bold text-gray-900">Metrics & Observability</h1>
          <p className="text-gray-500 mt-1">System performance and health monitoring</p>
        </div>
        <Select
          value={timeRange}
          onChange={(e) => setTimeRange(e.target.value)}
          options={[
            { value: '15m', label: 'Last 15 minutes' },
            { value: '1h', label: 'Last hour' },
            { value: '6h', label: 'Last 6 hours' },
            { value: '24h', label: 'Last 24 hours' },
          ]}
          className="w-40"
        />
      </div>

      {/* System health stats */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <StatsCard
          title="CPU Usage"
          value={`${metrics?.cpu?.toFixed(1) ?? 0}%`}
          variant={metrics?.cpu && metrics.cpu > 80 ? 'danger' : 'primary'}
          icon={
            <svg className="w-full h-full" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 3v2m6-2v2M9 19v2m6-2v2M5 9H3m2 6H3m18-6h-2m2 6h-2M7 19h10a2 2 0 002-2V7a2 2 0 00-2-2H7a2 2 0 00-2 2v10a2 2 0 002 2zM9 9h6v6H9V9z" />
            </svg>
          }
        />
        <StatsCard
          title="Memory Usage"
          value={`${metrics?.memory?.toFixed(1) ?? 0}%`}
          variant={metrics?.memory && metrics.memory > 80 ? 'danger' : 'success'}
          icon={
            <svg className="w-full h-full" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
            </svg>
          }
        />
        <StatsCard
          title="Active Connections"
          value={metrics?.connections ?? 0}
          variant="warning"
          icon={
            <svg className="w-full h-full" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8.111 16.404a5.5 5.5 0 017.778 0M12 20h.01m-7.08-7.071c3.904-3.905 10.236-3.905 14.14 0M1.394 9.393c5.857-5.857 15.355-5.857 21.213 0" />
            </svg>
          }
        />
        <StatsCard
          title="Uptime"
          value={metrics?.uptime ? formatUptime(metrics.uptime) : '0s'}
          variant="primary"
          icon={
            <svg className="w-full h-full" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          }
        />
      </div>

      {/* Charts grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Request Rate */}
        <Card>
          <CardHeader>
            <CardTitle>Request Rate (req/s)</CardTitle>
          </CardHeader>
          <CardBody>
            <SimpleChart
              data={metrics?.requestRate || []}
              color="#3b82f6"
              label="Requests/sec"
            />
          </CardBody>
        </Card>

        {/* Response Time */}
        <Card>
          <CardHeader>
            <CardTitle>Response Time (ms)</CardTitle>
          </CardHeader>
          <CardBody>
            <SimpleChart
              data={metrics?.responseTime || []}
              color="#10b981"
              label="Avg ms"
            />
          </CardBody>
        </Card>

        {/* Error Rate */}
        <Card>
          <CardHeader>
            <CardTitle>Error Rate (%)</CardTitle>
          </CardHeader>
          <CardBody>
            <SimpleChart
              data={metrics?.errorRate || []}
              color="#ef4444"
              label="Error %"
            />
          </CardBody>
        </Card>

        {/* Task Throughput */}
        <Card>
          <CardHeader>
            <CardTitle>Task Throughput</CardTitle>
          </CardHeader>
          <CardBody>
            <SimpleChart
              data={metrics?.taskThroughput || []}
              color="#f59e0b"
              label="Tasks/min"
            />
          </CardBody>
        </Card>
      </div>

      {/* Agent Performance */}
      <Card>
        <CardHeader>
          <CardTitle>Agent Performance</CardTitle>
        </CardHeader>
        <CardBody>
          {metrics?.agentMetrics && metrics.agentMetrics.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead>
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Agent
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Tasks Completed
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Avg Duration
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Success Rate
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Status
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-gray-200">
                  {metrics.agentMetrics.map((agent) => (
                    <tr key={agent.agentId} className="hover:bg-gray-50">
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span className="font-medium text-gray-900">{agent.name}</span>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                        {agent.tasksCompleted}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600">
                        {agent.avgDuration.toFixed(1)}ms
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <div className="flex items-center">
                          <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden max-w-20">
                            <div
                              className={`h-full ${agent.successRate >= 90 ? 'bg-green-500' : agent.successRate >= 70 ? 'bg-yellow-500' : 'bg-red-500'}`}
                              style={{ width: `${agent.successRate}%` }}
                            />
                          </div>
                          <span className="ml-2 text-sm text-gray-600">{agent.successRate.toFixed(1)}%</span>
                        </div>
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span className={`px-2 py-1 text-xs rounded-full ${
                          agent.status === 'available' ? 'bg-green-100 text-green-800' :
                          agent.status === 'busy' ? 'bg-blue-100 text-blue-800' :
                          'bg-gray-100 text-gray-800'
                        }`}>
                          {agent.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-gray-500 text-center py-8">No agent metrics available</p>
          )}
        </CardBody>
      </Card>

      {/* Recent Alerts */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Alerts</CardTitle>
        </CardHeader>
        <CardBody>
          {metrics?.alerts && metrics.alerts.length > 0 ? (
            <div className="space-y-3">
              {metrics.alerts.map((alert, index) => (
                <div
                  key={index}
                  className={`p-4 rounded-lg border ${
                    alert.severity === 'critical' ? 'bg-red-50 border-red-200' :
                    alert.severity === 'warning' ? 'bg-yellow-50 border-yellow-200' :
                    'bg-blue-50 border-blue-200'
                  }`}
                >
                  <div className="flex items-start justify-between">
                    <div>
                      <span className={`text-xs font-medium uppercase ${
                        alert.severity === 'critical' ? 'text-red-800' :
                        alert.severity === 'warning' ? 'text-yellow-800' :
                        'text-blue-800'
                      }`}>
                        {alert.severity}
                      </span>
                      <p className="mt-1 font-medium text-gray-900">{alert.title}</p>
                      <p className="text-sm text-gray-600">{alert.message}</p>
                    </div>
                    <span className="text-xs text-gray-500">
                      {new Date(alert.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 text-center py-8">No recent alerts</p>
          )}
        </CardBody>
      </Card>
    </div>
  );
};

function formatUptime(seconds: number): string {
  if (seconds < 60) return `${seconds}s`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h`;
  return `${Math.floor(seconds / 86400)}d`;
}

export default Metrics;
