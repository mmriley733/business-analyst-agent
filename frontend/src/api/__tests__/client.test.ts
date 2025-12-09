import { apiClient, APIError } from '../client';

describe('APIClient', () => {
  beforeEach(() => {
    jest.clearAllMocks();
    apiClient.setApiKey(null);
    (global.fetch as jest.Mock).mockClear();
  });

  describe('setApiKey', () => {
    it('stores API key in localStorage', () => {
      apiClient.setApiKey('test-key');
      expect(localStorage.setItem).toHaveBeenCalledWith('apiKey', 'test-key');
    });

    it('removes API key from localStorage when null', () => {
      apiClient.setApiKey(null);
      expect(localStorage.removeItem).toHaveBeenCalledWith('apiKey');
    });
  });

  describe('getApiKey', () => {
    it('returns the current API key', () => {
      apiClient.setApiKey('my-api-key');
      expect(apiClient.getApiKey()).toBe('my-api-key');
    });

    it('returns null when no key is set', () => {
      apiClient.setApiKey(null);
      expect(apiClient.getApiKey()).toBeNull();
    });
  });

  describe('get', () => {
    it('makes GET request to correct endpoint', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        text: () => Promise.resolve(JSON.stringify({ data: 'test' })),
      });

      await apiClient.get('/test');

      expect(fetch).toHaveBeenCalledWith('/api/test', expect.objectContaining({
        method: 'GET',
        headers: expect.objectContaining({
          'Content-Type': 'application/json',
        }),
      }));
    });

    it('adds query params to URL', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        text: () => Promise.resolve(JSON.stringify({})),
      });

      await apiClient.get('/test', { foo: 'bar', baz: '123' });

      expect(fetch).toHaveBeenCalledWith(
        '/api/test?foo=bar&baz=123',
        expect.any(Object)
      );
    });

    it('includes API key header when set', async () => {
      apiClient.setApiKey('secret-key');
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        text: () => Promise.resolve(JSON.stringify({})),
      });

      await apiClient.get('/test');

      expect(fetch).toHaveBeenCalledWith('/api/test', expect.objectContaining({
        headers: expect.objectContaining({
          'X-API-Key': 'secret-key',
        }),
      }));
    });

    it('returns parsed JSON response', async () => {
      const mockData = { id: 1, name: 'Test' };
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        text: () => Promise.resolve(JSON.stringify(mockData)),
      });

      const result = await apiClient.get('/test');
      expect(result).toEqual(mockData);
    });

    it('throws APIError on non-ok response', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: false,
        status: 404,
        statusText: 'Not Found',
        json: () => Promise.resolve({ detail: 'Resource not found' }),
      });

      await expect(apiClient.get('/test')).rejects.toThrow(APIError);
    });
  });

  describe('post', () => {
    it('makes POST request with JSON body', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        text: () => Promise.resolve(JSON.stringify({ id: 1 })),
      });

      const data = { name: 'Test' };
      await apiClient.post('/test', data);

      expect(fetch).toHaveBeenCalledWith('/api/test', expect.objectContaining({
        method: 'POST',
        body: JSON.stringify(data),
      }));
    });

    it('handles POST without body', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        text: () => Promise.resolve(JSON.stringify({})),
      });

      await apiClient.post('/test');

      expect(fetch).toHaveBeenCalledWith('/api/test', expect.objectContaining({
        method: 'POST',
        body: undefined,
      }));
    });
  });

  describe('put', () => {
    it('makes PUT request with JSON body', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        text: () => Promise.resolve(JSON.stringify({ id: 1, updated: true })),
      });

      const data = { name: 'Updated' };
      await apiClient.put('/test/1', data);

      expect(fetch).toHaveBeenCalledWith('/api/test/1', expect.objectContaining({
        method: 'PUT',
        body: JSON.stringify(data),
      }));
    });
  });

  describe('delete', () => {
    it('makes DELETE request', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        text: () => Promise.resolve(''),
      });

      await apiClient.delete('/test/1');

      expect(fetch).toHaveBeenCalledWith('/api/test/1', expect.objectContaining({
        method: 'DELETE',
      }));
    });

    it('handles empty response', async () => {
      (global.fetch as jest.Mock).mockResolvedValueOnce({
        ok: true,
        text: () => Promise.resolve(''),
      });

      const result = await apiClient.delete('/test/1');
      expect(result).toEqual({});
    });
  });
});

describe('APIError', () => {
  it('creates error with status and statusText', () => {
    const error = new APIError(404, 'Not Found');

    expect(error.status).toBe(404);
    expect(error.statusText).toBe('Not Found');
    expect(error.message).toBe('API Error: 404 Not Found');
    expect(error.name).toBe('APIError');
  });

  it('includes error data when provided', () => {
    const errorData = { detail: 'Validation failed' };
    const error = new APIError(400, 'Bad Request', errorData);

    expect(error.data).toEqual(errorData);
  });

  it('is instance of Error', () => {
    const error = new APIError(500, 'Internal Server Error');
    expect(error).toBeInstanceOf(Error);
  });
});
