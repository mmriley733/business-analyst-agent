import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { StepEditor } from '../StepEditor';

const mockAgents = [
  {
    id: 'agent-1',
    name: 'Dev',
    role: 'Developer',
    capabilities: ['coding'],
    model: 'gpt-4',
    status: 'available' as const,
    currentTasks: 0,
    maxConcurrentTasks: 5,
    createdAt: '2024-01-01',
    updatedAt: '2024-01-01',
  },
  {
    id: 'agent-2',
    name: 'Quinn',
    role: 'QA Engineer',
    capabilities: ['testing'],
    model: 'gpt-4',
    status: 'available' as const,
    currentTasks: 0,
    maxConcurrentTasks: 5,
    createdAt: '2024-01-01',
    updatedAt: '2024-01-01',
  },
];

const mockStep = {
  label: 'Review Code',
  name: 'review-step',
  agent: 'agent-1',
  task: 'Review the submitted code',
  requiredCapabilities: ['coding', 'review'],
  timeout: 600,
};

describe('StepEditor', () => {
  const defaultProps = {
    step: mockStep,
    agents: mockAgents,
    onChange: jest.fn(),
    onDelete: jest.fn(),
    isStartOrEnd: false,
  };

  beforeEach(() => {
    jest.clearAllMocks();
  });

  it('renders step name input', () => {
    render(<StepEditor {...defaultProps} />);

    expect(screen.getByLabelText('Step Name')).toBeInTheDocument();
    expect(screen.getByDisplayValue('Review Code')).toBeInTheDocument();
  });

  it('renders agent select with options', () => {
    render(<StepEditor {...defaultProps} />);

    expect(screen.getByLabelText('Assigned Agent')).toBeInTheDocument();
    expect(screen.getByText('Select an agent...')).toBeInTheDocument();
    expect(screen.getByText('Dev (Developer)')).toBeInTheDocument();
    expect(screen.getByText('Quinn (QA Engineer)')).toBeInTheDocument();
  });

  it('renders task description textarea', () => {
    render(<StepEditor {...defaultProps} />);

    expect(screen.getByLabelText('Task Description')).toBeInTheDocument();
    expect(screen.getByDisplayValue('Review the submitted code')).toBeInTheDocument();
  });

  it('renders required capabilities input', () => {
    render(<StepEditor {...defaultProps} />);

    expect(screen.getByLabelText('Required Capabilities')).toBeInTheDocument();
    expect(screen.getByDisplayValue('coding, review')).toBeInTheDocument();
  });

  it('renders timeout input', () => {
    render(<StepEditor {...defaultProps} />);

    expect(screen.getByLabelText('Timeout (seconds)')).toBeInTheDocument();
    expect(screen.getByDisplayValue('600')).toBeInTheDocument();
  });

  it('renders delete button', () => {
    render(<StepEditor {...defaultProps} />);

    expect(screen.getByRole('button', { name: 'Delete Step' })).toBeInTheDocument();
  });

  it('calls onChange when step name is changed', () => {
    const onChange = jest.fn();
    render(<StepEditor {...defaultProps} onChange={onChange} />);

    const input = screen.getByLabelText('Step Name');
    fireEvent.change(input, { target: { value: 'New Name' } });

    expect(onChange).toHaveBeenCalledWith({
      ...mockStep,
      label: 'New Name',
    });
  });

  it('calls onChange when agent is changed', () => {
    const onChange = jest.fn();
    render(<StepEditor {...defaultProps} onChange={onChange} />);

    const select = screen.getByLabelText('Assigned Agent');
    fireEvent.change(select, { target: { value: 'agent-2' } });

    expect(onChange).toHaveBeenCalledWith({
      ...mockStep,
      agent: 'agent-2',
    });
  });

  it('calls onChange when task is changed', () => {
    const onChange = jest.fn();
    render(<StepEditor {...defaultProps} onChange={onChange} />);

    const textarea = screen.getByLabelText('Task Description');
    fireEvent.change(textarea, { target: { value: 'New task description' } });

    expect(onChange).toHaveBeenCalledWith({
      ...mockStep,
      task: 'New task description',
    });
  });

  it('calls onChange with parsed capabilities', () => {
    const onChange = jest.fn();
    render(<StepEditor {...defaultProps} onChange={onChange} />);

    const input = screen.getByLabelText('Required Capabilities');
    fireEvent.change(input, { target: { value: 'coding, testing, security' } });

    expect(onChange).toHaveBeenCalledWith({
      ...mockStep,
      requiredCapabilities: ['coding', 'testing', 'security'],
    });
  });

  it('filters empty capabilities', () => {
    const onChange = jest.fn();
    render(<StepEditor {...defaultProps} onChange={onChange} />);

    const input = screen.getByLabelText('Required Capabilities');
    fireEvent.change(input, { target: { value: 'coding, , testing, ' } });

    expect(onChange).toHaveBeenCalledWith({
      ...mockStep,
      requiredCapabilities: ['coding', 'testing'],
    });
  });

  it('calls onChange when timeout is changed', () => {
    const onChange = jest.fn();
    render(<StepEditor {...defaultProps} onChange={onChange} />);

    const input = screen.getByLabelText('Timeout (seconds)');
    fireEvent.change(input, { target: { value: '1200' } });

    expect(onChange).toHaveBeenCalledWith({
      ...mockStep,
      timeout: 1200,
    });
  });

  it('defaults to 300 for invalid timeout', () => {
    const onChange = jest.fn();
    render(<StepEditor {...defaultProps} onChange={onChange} />);

    const input = screen.getByLabelText('Timeout (seconds)');
    fireEvent.change(input, { target: { value: '' } });

    expect(onChange).toHaveBeenCalledWith({
      ...mockStep,
      timeout: 300,
    });
  });

  it('calls onDelete when delete button is clicked', () => {
    const onDelete = jest.fn();
    render(<StepEditor {...defaultProps} onDelete={onDelete} />);

    fireEvent.click(screen.getByRole('button', { name: 'Delete Step' }));

    expect(onDelete).toHaveBeenCalledTimes(1);
  });

  it('has timeout min and max attributes', () => {
    render(<StepEditor {...defaultProps} />);

    const input = screen.getByLabelText('Timeout (seconds)');
    expect(input).toHaveAttribute('min', '30');
    expect(input).toHaveAttribute('max', '3600');
  });

  describe('Start/End nodes', () => {
    it('renders simplified view for Start node', () => {
      render(
        <StepEditor
          {...defaultProps}
          step={{ label: 'Start' }}
          isStartOrEnd={true}
        />
      );

      expect(screen.getByText('Start')).toBeInTheDocument();
      expect(screen.getByText('Workflow entry point')).toBeInTheDocument();
      expect(screen.queryByLabelText('Step Name')).not.toBeInTheDocument();
    });

    it('renders simplified view for End node', () => {
      render(
        <StepEditor
          {...defaultProps}
          step={{ label: 'End' }}
          isStartOrEnd={true}
        />
      );

      expect(screen.getByText('End')).toBeInTheDocument();
      expect(screen.getByText('Workflow completion point')).toBeInTheDocument();
      expect(screen.queryByLabelText('Step Name')).not.toBeInTheDocument();
    });

    it('does not render delete button for start/end nodes', () => {
      render(
        <StepEditor
          {...defaultProps}
          step={{ label: 'Start' }}
          isStartOrEnd={true}
        />
      );

      expect(screen.queryByRole('button', { name: 'Delete Step' })).not.toBeInTheDocument();
    });
  });

  it('renders hints for inputs', () => {
    render(<StepEditor {...defaultProps} />);

    expect(screen.getByText('Capabilities required for this step')).toBeInTheDocument();
    expect(screen.getByText('Maximum time for step completion')).toBeInTheDocument();
  });

  it('renders placeholder for step name', () => {
    render(<StepEditor {...defaultProps} step={{ label: '' }} />);

    const input = screen.getByLabelText('Step Name');
    expect(input).toHaveAttribute('placeholder', 'e.g., Review Code');
  });

  it('handles step with no agent assigned', () => {
    render(<StepEditor {...defaultProps} step={{ ...mockStep, agent: undefined }} />);

    const select = screen.getByLabelText('Assigned Agent');
    expect(select).toHaveValue('');
  });

  it('handles step with no capabilities', () => {
    render(
      <StepEditor
        {...defaultProps}
        step={{ ...mockStep, requiredCapabilities: undefined }}
      />
    );

    const input = screen.getByLabelText('Required Capabilities');
    expect(input).toHaveValue('');
  });

  it('uses default timeout when not specified', () => {
    render(
      <StepEditor {...defaultProps} step={{ ...mockStep, timeout: undefined }} />
    );

    const input = screen.getByLabelText('Timeout (seconds)');
    expect(input).toHaveValue(300);
  });
});
