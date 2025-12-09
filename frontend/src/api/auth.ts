/**
 * Authentication API endpoints
 */

import { apiClient } from './client';
import type { APIKey, Role } from '../types';

export interface APIKeyInfo {
  keyId: string;
  name: string;
  roles: string[];
  createdAt: string;
  expiresAt?: string;
}

export const authApi = {
  /**
   * Validate API key
   */
  validateKey: async (key: string): Promise<{ valid: boolean; owner?: string }> => {
    const originalKey = apiClient.getApiKey();
    apiClient.setApiKey(key);
    try {
      const response = await apiClient.get<{ valid: boolean; owner?: string }>('/auth/validate');
      return response;
    } catch {
      return { valid: false };
    } finally {
      apiClient.setApiKey(originalKey);
    }
  },

  /**
   * Set the API key for future requests
   */
  setKey: (key: string | null) => {
    apiClient.setApiKey(key);
  },

  /**
   * Get current API key
   */
  getKey: (): string | null => {
    return apiClient.getApiKey();
  },

  /**
   * Get info about the current API key
   */
  getKeyInfo: async (): Promise<APIKeyInfo> => {
    return apiClient.get<APIKeyInfo>('/auth/me');
  },

  /**
   * List API keys (requires admin)
   */
  listKeys: async (): Promise<APIKey[]> => {
    return apiClient.get<APIKey[]>('/auth/keys');
  },

  /**
   * Create a new API key (requires admin)
   */
  createKey: async (name: string, owner: string): Promise<APIKey> => {
    return apiClient.post<APIKey>('/auth/keys', { name, owner });
  },

  /**
   * Revoke an API key (requires admin)
   */
  revokeKey: async (key: string): Promise<void> => {
    return apiClient.delete(`/auth/keys/${key}`);
  },

  /**
   * List roles (requires admin)
   */
  listRoles: async (): Promise<Role[]> => {
    return apiClient.get<Role[]>('/auth/roles');
  },

  /**
   * Get user's roles
   */
  getMyRoles: async (): Promise<string[]> => {
    return apiClient.get<string[]>('/auth/me/roles');
  },

  /**
   * Get user's permissions
   */
  getMyPermissions: async (): Promise<string[]> => {
    return apiClient.get<string[]>('/auth/me/permissions');
  },
};

export default authApi;
