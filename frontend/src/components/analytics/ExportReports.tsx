import React, { useState } from 'react';
import { Card, Button, Input, Select } from '../ui';
import { format } from 'date-fns';

interface ReportConfig {
  type: 'executions' | 'agents' | 'workflows' | 'comprehensive';
  dateRange: {
    start: string;
    end: string;
  };
  format: 'csv' | 'json' | 'pdf';
  includeCharts: boolean;
}

interface ExportReportsProps {
  onExport: (config: ReportConfig) => Promise<void>;
}

export const ExportReports: React.FC<ExportReportsProps> = ({ onExport }) => {
  const [config, setConfig] = useState<ReportConfig>({
    type: 'comprehensive',
    dateRange: {
      start: format(new Date(Date.now() - 7 * 24 * 60 * 60 * 1000), 'yyyy-MM-dd'),
      end: format(new Date(), 'yyyy-MM-dd'),
    },
    format: 'csv',
    includeCharts: false,
  });
  const [isExporting, setIsExporting] = useState(false);

  const handleExport = async () => {
    setIsExporting(true);
    try {
      await onExport(config);
    } finally {
      setIsExporting(false);
    }
  };

  const reportTypes = [
    { value: 'executions', label: 'Execution Report', description: 'All workflow executions with status and duration' },
    { value: 'agents', label: 'Agent Performance', description: 'Agent utilization and task completion metrics' },
    { value: 'workflows', label: 'Workflow Analytics', description: 'Workflow success rates and performance' },
    { value: 'comprehensive', label: 'Comprehensive Report', description: 'Complete system analytics overview' },
  ];

  return (
    <Card className="p-6">
      <h3 className="text-lg font-medium text-gray-900 mb-6">Export Reports</h3>

      <div className="space-y-6">
        {/* Report Type Selection */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-3">
            Report Type
          </label>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {reportTypes.map((type) => (
              <div
                key={type.value}
                onClick={() => setConfig({ ...config, type: type.value as ReportConfig['type'] })}
                className={`p-4 rounded-lg border-2 cursor-pointer transition-colors ${
                  config.type === type.value
                    ? 'border-primary-500 bg-primary-50'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <div className="flex items-center">
                  <div
                    className={`w-4 h-4 rounded-full border-2 mr-3 ${
                      config.type === type.value
                        ? 'border-primary-500 bg-primary-500'
                        : 'border-gray-300'
                    }`}
                  >
                    {config.type === type.value && (
                      <div className="w-2 h-2 bg-white rounded-full m-0.5" />
                    )}
                  </div>
                  <div>
                    <p className="font-medium text-gray-900">{type.label}</p>
                    <p className="text-sm text-gray-500">{type.description}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Date Range */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <Input
            label="Start Date"
            type="date"
            value={config.dateRange.start}
            onChange={(e) =>
              setConfig({
                ...config,
                dateRange: { ...config.dateRange, start: e.target.value },
              })
            }
          />
          <Input
            label="End Date"
            type="date"
            value={config.dateRange.end}
            onChange={(e) =>
              setConfig({
                ...config,
                dateRange: { ...config.dateRange, end: e.target.value },
              })
            }
          />
        </div>

        {/* Export Format */}
        <Select
          label="Export Format"
          value={config.format}
          onChange={(e) =>
            setConfig({ ...config, format: e.target.value as ReportConfig['format'] })
          }
          options={[
            { value: 'csv', label: 'CSV - Spreadsheet compatible' },
            { value: 'json', label: 'JSON - Machine readable' },
            { value: 'pdf', label: 'PDF - Print ready (includes charts)' },
          ]}
        />

        {/* Include Charts Option */}
        {config.format === 'pdf' && (
          <div className="flex items-center">
            <input
              type="checkbox"
              id="includeCharts"
              checked={config.includeCharts}
              onChange={(e) => setConfig({ ...config, includeCharts: e.target.checked })}
              className="h-4 w-4 text-primary-600 border-gray-300 rounded focus:ring-primary-500"
            />
            <label htmlFor="includeCharts" className="ml-2 text-sm text-gray-700">
              Include visualization charts
            </label>
          </div>
        )}

        {/* Quick Presets */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Quick Presets
          </label>
          <div className="flex flex-wrap gap-2">
            {[
              { label: 'Today', days: 0 },
              { label: 'Last 7 Days', days: 7 },
              { label: 'Last 30 Days', days: 30 },
              { label: 'This Month', days: -1 },
            ].map((preset) => (
              <button
                key={preset.label}
                onClick={() => {
                  const end = new Date();
                  let start: Date;
                  if (preset.days === -1) {
                    start = new Date(end.getFullYear(), end.getMonth(), 1);
                  } else {
                    start = new Date(Date.now() - preset.days * 24 * 60 * 60 * 1000);
                  }
                  setConfig({
                    ...config,
                    dateRange: {
                      start: format(start, 'yyyy-MM-dd'),
                      end: format(end, 'yyyy-MM-dd'),
                    },
                  });
                }}
                className="px-3 py-1.5 text-sm bg-gray-100 hover:bg-gray-200 rounded-md text-gray-700"
              >
                {preset.label}
              </button>
            ))}
          </div>
        </div>

        {/* Export Button */}
        <div className="flex justify-end pt-4 border-t">
          <Button
            variant="primary"
            onClick={handleExport}
            loading={isExporting}
            disabled={isExporting}
          >
            {isExporting ? 'Generating Report...' : 'Export Report'}
          </Button>
        </div>
      </div>
    </Card>
  );
};

// Utility function to generate CSV content
export const generateCSV = (data: Record<string, unknown>[], headers: string[]): string => {
  const headerRow = headers.join(',');
  const dataRows = data.map((row) =>
    headers.map((header) => {
      const value = row[header];
      if (typeof value === 'string' && value.includes(',')) {
        return `"${value}"`;
      }
      return String(value ?? '');
    }).join(',')
  );
  return [headerRow, ...dataRows].join('\n');
};

// Utility function to trigger download
export const downloadFile = (content: string, filename: string, mimeType: string): void => {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
};

export default ExportReports;
