import React, { useEffect, useState } from 'react';
import { Card, CardHeader, CardBody, CardTitle, Button, Input, Select, Spinner } from '../components/ui';
import { systemApi, authApi } from '../api';
import { useAuth } from '../hooks';

interface SystemSettings {
  apiRateLimit: number;
  maxConcurrentExecutions: number;
  taskTimeout: number;
  retryAttempts: number;
  logLevel: string;
}

interface APIKeyInfo {
  keyId: string;
  name: string;
  roles: string[];
  createdAt: string;
  expiresAt?: string;
}

export const Settings: React.FC = () => {
  const { logout, apiKey } = useAuth();
  const [settings, setSettings] = useState<SystemSettings | null>(null);
  const [keyInfo, setKeyInfo] = useState<APIKeyInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [formData, setFormData] = useState<SystemSettings>({
    apiRateLimit: 100,
    maxConcurrentExecutions: 10,
    taskTimeout: 300,
    retryAttempts: 3,
    logLevel: 'info',
  });

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [settingsData, keyData] = await Promise.all([
          systemApi.getSettings(),
          authApi.getKeyInfo(),
        ]);
        setSettings(settingsData);
        setFormData(settingsData);
        setKeyInfo(keyData);
      } catch (error) {
        console.error('Failed to fetch settings:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      await systemApi.updateSettings(formData);
      setSettings(formData);
    } catch (error) {
      console.error('Failed to save settings:', error);
    } finally {
      setSaving(false);
    }
  };

  const handleReset = () => {
    if (settings) {
      setFormData(settings);
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Spinner size="lg" />
      </div>
    );
  }

  const hasChanges = JSON.stringify(settings) !== JSON.stringify(formData);

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="text-gray-500 mt-1">Configure system settings and preferences</p>
      </div>

      {/* API Key Info */}
      <Card>
        <CardHeader>
          <CardTitle>API Key</CardTitle>
        </CardHeader>
        <CardBody>
          {keyInfo ? (
            <div className="space-y-4">
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <div>
                  <p className="text-sm text-gray-500">Key Name</p>
                  <p className="font-medium text-gray-900">{keyInfo.name}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Key ID</p>
                  <p className="font-mono text-sm text-gray-900">{keyInfo.keyId}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Created</p>
                  <p className="font-medium text-gray-900">{formatDate(keyInfo.createdAt)}</p>
                </div>
                <div>
                  <p className="text-sm text-gray-500">Expires</p>
                  <p className="font-medium text-gray-900">
                    {keyInfo.expiresAt ? formatDate(keyInfo.expiresAt) : 'Never'}
                  </p>
                </div>
              </div>
              <div>
                <p className="text-sm text-gray-500 mb-2">Roles</p>
                <div className="flex flex-wrap gap-2">
                  {keyInfo.roles.map((role) => (
                    <span
                      key={role}
                      className="px-3 py-1 bg-primary-100 text-primary-800 text-sm rounded-full"
                    >
                      {role}
                    </span>
                  ))}
                </div>
              </div>
              <div className="pt-4 border-t">
                <Button variant="danger" onClick={logout}>
                  Sign Out
                </Button>
              </div>
            </div>
          ) : (
            <p className="text-gray-500">Unable to load API key information</p>
          )}
        </CardBody>
      </Card>

      {/* System Settings */}
      <Card>
        <CardHeader>
          <CardTitle>System Configuration</CardTitle>
        </CardHeader>
        <CardBody>
          <div className="space-y-6">
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
              <Input
                label="API Rate Limit (requests/min)"
                type="number"
                value={formData.apiRateLimit}
                onChange={(e) => setFormData({ ...formData, apiRateLimit: parseInt(e.target.value) || 0 })}
                min={1}
                max={1000}
                hint="Maximum API requests per minute per key"
              />

              <Input
                label="Max Concurrent Executions"
                type="number"
                value={formData.maxConcurrentExecutions}
                onChange={(e) => setFormData({ ...formData, maxConcurrentExecutions: parseInt(e.target.value) || 0 })}
                min={1}
                max={100}
                hint="Maximum workflow executions running simultaneously"
              />

              <Input
                label="Task Timeout (seconds)"
                type="number"
                value={formData.taskTimeout}
                onChange={(e) => setFormData({ ...formData, taskTimeout: parseInt(e.target.value) || 0 })}
                min={30}
                max={3600}
                hint="Maximum time a task can run before timing out"
              />

              <Input
                label="Retry Attempts"
                type="number"
                value={formData.retryAttempts}
                onChange={(e) => setFormData({ ...formData, retryAttempts: parseInt(e.target.value) || 0 })}
                min={0}
                max={10}
                hint="Number of retry attempts for failed tasks"
              />

              <Select
                label="Log Level"
                value={formData.logLevel}
                onChange={(e) => setFormData({ ...formData, logLevel: e.target.value })}
                options={[
                  { value: 'debug', label: 'Debug' },
                  { value: 'info', label: 'Info' },
                  { value: 'warning', label: 'Warning' },
                  { value: 'error', label: 'Error' },
                ]}
                hint="Minimum log level to record"
              />
            </div>

            <div className="flex justify-end space-x-3 pt-4 border-t">
              <Button
                variant="secondary"
                onClick={handleReset}
                disabled={!hasChanges}
              >
                Reset
              </Button>
              <Button
                onClick={handleSave}
                loading={saving}
                disabled={!hasChanges}
              >
                Save Changes
              </Button>
            </div>
          </div>
        </CardBody>
      </Card>

      {/* Danger Zone */}
      <Card>
        <CardHeader>
          <CardTitle className="text-red-600">Danger Zone</CardTitle>
        </CardHeader>
        <CardBody>
          <div className="space-y-4">
            <div className="flex items-center justify-between p-4 bg-red-50 border border-red-200 rounded-lg">
              <div>
                <p className="font-medium text-red-800">Clear All Data</p>
                <p className="text-sm text-red-600">
                  Permanently delete all agents, workflows, and executions
                </p>
              </div>
              <Button
                variant="danger"
                onClick={() => {
                  if (window.confirm('Are you sure? This action cannot be undone.')) {
                    systemApi.clearAllData();
                  }
                }}
              >
                Clear Data
              </Button>
            </div>

            <div className="flex items-center justify-between p-4 bg-red-50 border border-red-200 rounded-lg">
              <div>
                <p className="font-medium text-red-800">Reset System</p>
                <p className="text-sm text-red-600">
                  Reset all settings to defaults and clear all data
                </p>
              </div>
              <Button
                variant="danger"
                onClick={() => {
                  if (window.confirm('Are you sure? This will reset everything.')) {
                    systemApi.resetSystem();
                    logout();
                  }
                }}
              >
                Reset System
              </Button>
            </div>
          </div>
        </CardBody>
      </Card>
    </div>
  );
};

export default Settings;
