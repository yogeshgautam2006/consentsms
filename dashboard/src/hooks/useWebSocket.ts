import { useEffect, useRef, useState, useCallback } from 'react';
import { WSSMSEvent } from '../types';

function getWsBase(): string {
  if (import.meta.env.VITE_WS_BASE_URL) {
    return import.meta.env.VITE_WS_BASE_URL;
  }
  if (typeof window !== 'undefined') {
    const host = window.location.hostname;
    const wsProto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    if (host.startsWith('app.')) {
      const apiHost = host.replace(/^app\./, 'api.');
      return `${wsProto}//${apiHost}`;
    }
  }
  return 'ws://localhost:8000';
}

const WS_BASE = getWsBase();

export function useWebSocket(deviceId: string | null, onMessageReceived?: (event: WSSMSEvent) => void) {
  const [isConnected, setIsConnected] = useState<boolean>(false);
  const wsRef = useRef<WebSocket | null>(null);

  const connect = useCallback(() => {
    if (!deviceId) return;
    const token = localStorage.getItem('access_token');
    if (!token) return;

    const wsUrl = `${WS_BASE}/ws/devices/${deviceId}?token=${encodeURIComponent(token)}`;
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      setIsConnected(true);
    };

    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        if (data.type === 'sms.received' && onMessageReceived) {
          onMessageReceived(data as WSSMSEvent);
        }
      } catch (e) {
        console.error('Failed to parse WebSocket event:', e);
      }
    };

    ws.onclose = () => {
      setIsConnected(false);
      // Auto reconnect after 3 seconds if active
      setTimeout(() => {
        if (wsRef.current === ws) {
          connect();
        }
      }, 3000);
    };

    ws.onerror = (err) => {
      console.error('WebSocket error:', err);
      ws.close();
    };

    wsRef.current = ws;
  }, [deviceId, onMessageReceived]);

  useEffect(() => {
    connect();
    return () => {
      if (wsRef.current) {
        const socket = wsRef.current;
        wsRef.current = null;
        socket.close();
      }
    };
  }, [connect]);

  return { isConnected };
}
