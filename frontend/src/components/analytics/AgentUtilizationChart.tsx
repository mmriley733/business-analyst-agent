import React from 'react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  Cell,
} from 'recharts';
import { Card } from '../ui';

interface AgentUtilization {
  name: string;
  tasksCompleted: number;
  tasksActive: number;
  utilization: number;
  avgDuration: number;
}

interface AgentUtilizationChartProps {
  data: AgentUtilization[];
  title?: string;
}

const COLORS = {
  completed: '#22c55e',
  active: '#3b82f6',
  utilization: '#8b5cf6',
};

export const AgentUtilizationChart: React.FC<AgentUtilizationChartProps> = ({
  data,
  title = 'Agent Utilization',
}) => {
  return (
    <Card className="p-6">
      <h3 className="text-lg font-medium text-gray-900 mb-4">{title}</h3>
      <div className="h-80">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={data}
            layout="vertical"
            margin={{ top: 5, right: 30, left: 80, bottom: 5 }}
          >
            <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" horizontal={false} />
            <XAxis type="number" tick={{ fontSize: 12 }} tickLine={false} />
            <YAxis
              type="category"
              dataKey="name"
              tick={{ fontSize: 12 }}
              tickLine={false}
              axisLine={false}
              width={70}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: 'white',
                border: '1px solid #e5e7eb',
                borderRadius: '8px',
                boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)',
              }}
              formatter={(value: number, name: string) => {
                if (name === 'utilization') return [`${value}%`, 'Utilization'];
                if (name === 'avgDuration') return [`${value}s`, 'Avg Duration'];
                return [value, name === 'tasksCompleted' ? 'Completed' : 'Active'];
              }}
            />
            <Legend />
            <Bar dataKey="tasksCompleted" name="Completed" fill={COLORS.completed} radius={[0, 4, 4, 0]} />
            <Bar dataKey="tasksActive" name="Active" fill={COLORS.active} radius={[0, 4, 4, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
};

export const AgentUtilizationGauge: React.FC<{ agents: AgentUtilization[] }> = ({ agents }) => {
  return (
    <Card className="p-6">
      <h3 className="text-lg font-medium text-gray-900 mb-4">Agent Status</h3>
      <div className="space-y-4">
        {agents.map((agent) => (
          <div key={agent.name} className="space-y-2">
            <div className="flex justify-between items-center">
              <span className="text-sm font-medium text-gray-700">{agent.name}</span>
              <span className="text-sm text-gray-500">{agent.utilization}%</span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2.5">
              <div
                className={`h-2.5 rounded-full transition-all duration-300 ${
                  agent.utilization >= 80
                    ? 'bg-red-500'
                    : agent.utilization >= 50
                    ? 'bg-yellow-500'
                    : 'bg-green-500'
                }`}
                style={{ width: `${Math.min(agent.utilization, 100)}%` }}
              />
            </div>
            <div className="flex justify-between text-xs text-gray-500">
              <span>{agent.tasksActive} active</span>
              <span>{agent.tasksCompleted} completed</span>
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
};

export default AgentUtilizationChart;
