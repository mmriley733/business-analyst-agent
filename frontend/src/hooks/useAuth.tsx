import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import { authApi } from '../api';

interface AuthContextType {
  isAuthenticated: boolean;
  isLoading: boolean;
  apiKey: string | null;
  login: (key: string) => Promise<boolean>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [apiKey, setApiKey] = useState<string | null>(null);

  // Check for existing API key on mount
  useEffect(() => {
    const checkAuth = async () => {
      const savedKey = authApi.getKey();
      if (savedKey) {
        try {
          const result = await authApi.validateKey(savedKey);
          if (result.valid) {
            setApiKey(savedKey);
            setIsAuthenticated(true);
            authApi.setKey(savedKey);
          } else {
            authApi.setKey(null);
          }
        } catch {
          authApi.setKey(null);
        }
      }
      setIsLoading(false);
    };

    checkAuth();
  }, []);

  const login = useCallback(async (key: string): Promise<boolean> => {
    try {
      const result = await authApi.validateKey(key);
      if (result.valid) {
        authApi.setKey(key);
        setApiKey(key);
        setIsAuthenticated(true);
        return true;
      }
      return false;
    } catch {
      return false;
    }
  }, []);

  const logout = useCallback(() => {
    authApi.setKey(null);
    setApiKey(null);
    setIsAuthenticated(false);
  }, []);

  return (
    <AuthContext.Provider value={{ isAuthenticated, isLoading, apiKey, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export default useAuth;
