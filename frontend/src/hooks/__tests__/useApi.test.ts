import { renderHook, act, waitFor } from '@testing-library/react';
import { useApi, useMutation, getErrorMessage } from '../useApi';
import { APIError } from '../../api/client';

describe('useApi', () => {
  it('initializes with correct default state', () => {
    const apiCall = jest.fn();
    const { result } = renderHook(() => useApi(apiCall));

    expect(result.current.data).toBeNull();
    expect(result.current.loading).toBe(false);
    expect(result.current.error).toBeNull();
  });

  it('sets loading to true when executing', async () => {
    const apiCall = jest.fn(() => new Promise((resolve) => setTimeout(() => resolve('data'), 100)));
    const { result } = renderHook(() => useApi(apiCall));

    act(() => {
      result.current.execute();
    });

    expect(result.current.loading).toBe(true);
  });

  it('sets data on successful execution', async () => {
    const mockData = { id: 1, name: 'Test' };
    const apiCall = jest.fn().mockResolvedValue(mockData);
    const { result } = renderHook(() => useApi(apiCall));

    await act(async () => {
      await result.current.execute();
    });

    expect(result.current.data).toEqual(mockData);
    expect(result.current.loading).toBe(false);
    expect(result.current.error).toBeNull();
  });

  it('sets error on failed execution', async () => {
    const error = new Error('API Error');
    const apiCall = jest.fn().mockRejectedValue(error);
    const { result } = renderHook(() => useApi(apiCall));

    await act(async () => {
      await result.current.execute();
    });

    expect(result.current.data).toBeNull();
    expect(result.current.loading).toBe(false);
    expect(result.current.error).toEqual(error);
  });

  it('calls onSuccess callback on success', async () => {
    const mockData = { id: 1 };
    const apiCall = jest.fn().mockResolvedValue(mockData);
    const onSuccess = jest.fn();
    const { result } = renderHook(() => useApi(apiCall, { onSuccess }));

    await act(async () => {
      await result.current.execute();
    });

    expect(onSuccess).toHaveBeenCalledWith(mockData);
  });

  it('calls onError callback on failure', async () => {
    const error = new Error('API Error');
    const apiCall = jest.fn().mockRejectedValue(error);
    const onError = jest.fn();
    const { result } = renderHook(() => useApi(apiCall, { onError }));

    await act(async () => {
      await result.current.execute();
    });

    expect(onError).toHaveBeenCalledWith(error);
  });

  it('resets state when reset is called', async () => {
    const mockData = { id: 1 };
    const apiCall = jest.fn().mockResolvedValue(mockData);
    const { result } = renderHook(() => useApi(apiCall));

    await act(async () => {
      await result.current.execute();
    });

    expect(result.current.data).toEqual(mockData);

    act(() => {
      result.current.reset();
    });

    expect(result.current.data).toBeNull();
    expect(result.current.loading).toBe(false);
    expect(result.current.error).toBeNull();
  });
});

describe('useMutation', () => {
  it('initializes with correct default state', () => {
    const apiCall = jest.fn();
    const { result } = renderHook(() => useMutation(apiCall));

    expect(result.current.loading).toBe(false);
    expect(result.current.error).toBeNull();
  });

  it('sets loading during mutation', async () => {
    const apiCall = jest.fn(() => new Promise((resolve) => setTimeout(() => resolve('data'), 100)));
    const { result } = renderHook(() => useMutation(apiCall));

    act(() => {
      result.current.mutate({});
    });

    expect(result.current.loading).toBe(true);
  });

  it('returns data on successful mutation', async () => {
    const mockData = { id: 1, name: 'Created' };
    const apiCall = jest.fn().mockResolvedValue(mockData);
    const { result } = renderHook(() => useMutation(apiCall));

    let returnedData;
    await act(async () => {
      returnedData = await result.current.mutate({ name: 'Test' });
    });

    expect(returnedData).toEqual(mockData);
    expect(result.current.loading).toBe(false);
  });

  it('sets error on failed mutation', async () => {
    const error = new Error('Mutation failed');
    const apiCall = jest.fn().mockRejectedValue(error);
    const { result } = renderHook(() => useMutation(apiCall));

    await act(async () => {
      await result.current.mutate({ name: 'Test' });
    });

    expect(result.current.error).toEqual(error);
  });

  it('calls onSuccess callback', async () => {
    const mockData = { id: 1 };
    const apiCall = jest.fn().mockResolvedValue(mockData);
    const onSuccess = jest.fn();
    const { result } = renderHook(() => useMutation(apiCall, { onSuccess }));

    await act(async () => {
      await result.current.mutate({});
    });

    expect(onSuccess).toHaveBeenCalledWith(mockData);
  });

  it('resets state when reset is called', async () => {
    const error = new Error('Error');
    const apiCall = jest.fn().mockRejectedValue(error);
    const { result } = renderHook(() => useMutation(apiCall));

    await act(async () => {
      await result.current.mutate({});
    });

    expect(result.current.error).toEqual(error);

    act(() => {
      result.current.reset();
    });

    expect(result.current.error).toBeNull();
  });
});

describe('getErrorMessage', () => {
  it('returns detail from APIError data', () => {
    const error = new APIError(400, 'Bad Request', { detail: 'Invalid input' });
    expect(getErrorMessage(error)).toBe('Invalid input');
  });

  it('returns status text for APIError without detail', () => {
    const error = new APIError(404, 'Not Found');
    expect(getErrorMessage(error)).toBe('404: Not Found');
  });

  it('returns message for standard Error', () => {
    const error = new Error('Something went wrong');
    expect(getErrorMessage(error)).toBe('Something went wrong');
  });

  it('returns default message for unknown error', () => {
    expect(getErrorMessage('string error')).toBe('An unknown error occurred');
    expect(getErrorMessage(null)).toBe('An unknown error occurred');
    expect(getErrorMessage(undefined)).toBe('An unknown error occurred');
  });
});
