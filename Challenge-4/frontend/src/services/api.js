const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';

export function getStoredToken() {
  return localStorage.getItem('bl_token');
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem('bl_token', token);
  } else {
    localStorage.removeItem('bl_token');
  }
}

export async function apiRequest(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 204) {
    return null;
  }

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const error = new Error(data?.detail || `Request failed (${response.status})`);
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}
