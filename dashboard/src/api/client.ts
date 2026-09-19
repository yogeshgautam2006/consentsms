import { AuthResponse, Device, SMSMessageListResponse } from '../types';

function getApiBase(): string {
  if (import.meta.env.VITE_API_BASE_URL) {
    return import.meta.env.VITE_API_BASE_URL;
  }
  if (typeof window !== 'undefined') {
    const host = window.location.hostname;
    if (host.startsWith('app.')) {
      const apiHost = host.replace(/^app\./, 'api.');
      const protocol = window.location.protocol;
      return `${protocol}//${apiHost}`;
    }
  }
  return 'https://consentsms.onrender.com';
}

const API_BASE = getApiBase();

function getHeaders(): HeadersInit {
  const token = localStorage.getItem('access_token');
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  return headers;
}

export async function loginUser(email: string, password: string): Promise<AuthResponse> {
  const res = await fetch(`${API_BASE}/api/v1/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Login failed' }));
    throw new Error(errorData.detail || 'Failed to authenticate');
  }
  return res.json();
}

export async function registerUser(email: string, password: string): Promise<any> {
  const res = await fetch(`${API_BASE}/api/v1/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Registration failed' }));
    throw new Error(errorData.detail || 'Registration failed');
  }
  return res.json();
}

export async function fetchDevices(): Promise<Device[]> {
  const res = await fetch(`${API_BASE}/api/v1/devices`, {
    headers: getHeaders(),
  });
  if (!res.ok) throw new Error('Failed to fetch devices');
  return res.json();
}

export interface EnrollmentCodeResponse {
  enrollment_code: string;
  expires_at: string;
  expires_in_seconds: number;
}

export async function createEnrollmentCode(): Promise<EnrollmentCodeResponse> {
  const res = await fetch(`${API_BASE}/api/v1/enrollment/create`, {
    method: 'POST',
    headers: getHeaders(),
  });
  if (!res.ok) {
    const errorData = await res.json().catch(() => ({ detail: 'Failed to generate enrollment code' }));
    throw new Error(errorData.detail || 'Failed to create enrollment code');
  }
  return res.json();
}

export async function toggleDeviceSync(deviceId: string, syncEnabled: boolean): Promise<Device> {
  const res = await fetch(`${API_BASE}/api/v1/devices/${deviceId}/sync-status`, {
    method: 'POST',
    headers: getHeaders(),
    body: JSON.stringify({ sync_enabled: syncEnabled }),
  });
  if (!res.ok) throw new Error('Failed to update sync status');
  return res.json();
}

export async function revokeDevice(deviceId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/v1/devices/${deviceId}`, {
    method: 'DELETE',
    headers: getHeaders(),
  });
  if (!res.ok) throw new Error('Failed to revoke device');
}

export async function fetchSMSMessages(
  deviceId: string,
  params: {
    sender?: string;
    query?: string;
    start_date?: string;
    end_date?: string;
    page?: number;
    page_size?: number;
  }
): Promise<SMSMessageListResponse> {
  const queryParams = new URLSearchParams();
  if (params.sender) queryParams.set('sender', params.sender);
  if (params.query) queryParams.set('query', params.query);
  if (params.start_date) queryParams.set('start_date', params.start_date);
  if (params.end_date) queryParams.set('end_date', params.end_date);
  if (params.page) queryParams.set('page', params.page.toString());
  if (params.page_size) queryParams.set('page_size', params.page_size.toString());

  const res = await fetch(`${API_BASE}/api/v1/devices/${deviceId}/messages?${queryParams.toString()}`, {
    headers: getHeaders(),
  });
  if (!res.ok) throw new Error('Failed to fetch messages');
  return res.json();
}

export async function deleteSMSMessage(deviceId: string, messageId: string): Promise<void> {
  const res = await fetch(`${API_BASE}/api/v1/devices/${deviceId}/messages/${messageId}`, {
    method: 'DELETE',
    headers: getHeaders(),
  });
  if (!res.ok) throw new Error('Failed to delete message');
}
