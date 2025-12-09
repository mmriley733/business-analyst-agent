import React from 'react';
import { Input, Select, TextArea, Button } from '../ui';
import type { Agent } from '../../types';

interface StepData {
  label: string;
  name?: string;
  agent?: string;
  task?: string;
  requiredCapabilities?: string[];
  timeout?: number;
}

interface StepEditorProps {
  step: StepData;
  agents: Agent[];
  onChange: (step: StepData) => void;
  onDelete: () => void;
  isStartOrEnd: boolean;
}

export const StepEditor: React.FC<StepEditorProps> = ({
  step,
  agents,
  onChange,
  onDelete,
  isStartOrEnd,
}) => {
  const handleChange = (field: keyof StepData, value: string | string[] | number) => {
    onChange({ ...step, [field]: value });
  };

  if (isStartOrEnd) {
    return (
      <div className="p-4 bg-gray-50 rounded-lg">
        <h3 className="font-medium text-gray-900 mb-2">{step.label}</h3>
        <p className="text-sm text-gray-500">
          {step.label === 'Start' ? 'Workflow entry point' : 'Workflow completion point'}
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="font-medium text-gray-900">Edit Step</h3>
        <Button size="sm" variant="danger" onClick={onDelete}>
          Delete Step
        </Button>
      </div>

      <Input
        label="Step Name"
        value={step.label}
        onChange={(e) => handleChange('label', e.target.value)}
        placeholder="e.g., Review Code"
      />

      <Select
        label="Assigned Agent"
        value={step.agent || ''}
        onChange={(e) => handleChange('agent', e.target.value)}
        options={[
          { value: '', label: 'Select an agent...' },
          ...agents.map((agent) => ({
            value: agent.id,
            label: `${agent.name} (${agent.role})`,
          })),
        ]}
      />

      <TextArea
        label="Task Description"
        value={step.task || ''}
        onChange={(e) => handleChange('task', e.target.value)}
        placeholder="Describe what this step should accomplish..."
        rows={3}
      />

      <Input
        label="Required Capabilities"
        value={step.requiredCapabilities?.join(', ') || ''}
        onChange={(e) =>
          handleChange(
            'requiredCapabilities',
            e.target.value.split(',').map((c) => c.trim()).filter(Boolean)
          )
        }
        placeholder="code-review, testing (comma-separated)"
        hint="Capabilities required for this step"
      />

      <Input
        label="Timeout (seconds)"
        type="number"
        value={step.timeout || 300}
        onChange={(e) => handleChange('timeout', parseInt(e.target.value) || 300)}
        min={30}
        max={3600}
        hint="Maximum time for step completion"
      />
    </div>
  );
};

export default StepEditor;
