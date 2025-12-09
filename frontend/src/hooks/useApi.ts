import { useState, useCallback } from 'react';
import { APIError } from '../api/client';

interface UseApiState<T> {
  data: T | null;
  loading: boolean;
  error: Error | null;
}

interface UseApiResult<T> extends UseApiState<T> {
  execute: () => Promise<T | null>;
  reset: () => void;
}

export function useApi<T>(
  apiCall: () => Promise<T>,
  options?: {
    onSuccess?: (data: T) => void;
    onError?: (error: Error) => void;
    immediate?: boolean;
  }
): UseApiResult<T> {
  const [state, setState] = useState<UseApiState<T>>({
    data: null,
    loading: options?.immediate ?? false,
    error: null,
  });

  const execute = useCallback(async (): Promise<T | null> => {
    setState((prev) => ({ ...prev, loading: true, error: null }));

    try {
      const data = await apiCall();
      setState({ data, loading: false, error: null });
      options?.onSuccess?.(data);
      return data;
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setState({ data: null, loading: false, error });
      options?.onError?.(error);
      return null;
    }
  }, [apiCall, options]);

  const reset = useCallback(() => {
    setState({ data: null, loading: false, error: null });
  }, []);

  return { ...state, execute, reset };
}

// Hook for polling data
export function usePolling<T>(
  apiCall: () => Promise<T>,
  interval: number,
  enabled: boolean = true
): UseApiState<T> & { refresh: () => Promise<void> } {
  const [state, setState] = useState<UseApiState<T>>({
    data: null,
    loading: true,
    error: null,
  });

  const fetchData = useCallback(async () => {
    try {
      const data = await apiCall();
      setState({ data, loading: false, error: null });
    } catch (err) {
      const error = err instanceof Error ? err : new Error('Unknown error');
      setState((prev) => ({ ...prev, loading: false, error }));
    }
  }, [apiCall]);

  // Initial fetch and polling
  useState(() => {
    if (enabled) {
      fetchData();
      const timer = setInterval(fetchData, interval);
      return () => clearInterval(timer);
    }
  });

  return { ...state, refresh: fetchData };
}

// Hook for mutations (create, update, delete)
export function useMutation<T, P = void>(
  apiCall: (params: P) => Promise<T>,
  options?: {
    onSuccess?: (data: T) => void;
    onError?: (error: Error) => void;
  }
): {
  mutate: (params: P) => Promise<T | null>;
  loading: boolean;
  error: Error | null;
  reset: () => void;
} {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const mutate = useCallback(
    async (params: P): Promise<T | null> => {
      setLoading(true);
      setError(null);

      try {
        const data = await apiCall(params);
        setLoading(false);
        options?.onSuccess?.(data);
        return data;
      } catch (err) {
        const error = err instanceof Error ? err : new Error('Unknown error');
        setLoading(false);
        setError(error);
        options?.onError?.(error);
        return null;
      }
    },
    [apiCall, options]
  );

  const reset = useCallback(() => {
    setLoading(false);
    setError(null);
  }, []);

  return { mutate, loading, error, reset };
}

// Error message helper
export function getErrorMessage(error: unknown): string {
  if (error instanceof APIError) {
    if (error.data && typeof error.data === 'object' && 'detail' in error.data) {
      return String(error.data.detail);
    }
    return `${error.status}: ${error.statusText}`;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return 'An unknown error occurred';
}

export default useApi;
