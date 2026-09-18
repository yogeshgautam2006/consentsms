export interface User {
  id: string;
  email: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user_id: string;
  email: string;
}

export interface Device {
  id: string;
  user_id: string;
  device_name: string;
  device_identifier: string;
  platform: string;
  app_version: string;
  last_seen_at: string;
  sync_enabled: boolean;
  created_at: string;
  status: 'ONLINE' | 'OFFLINE';
}

export interface SMSMessage {
  id: string;
  device_id: string;
  external_message_id: string;
  sender: string;
  body: string;
  received_at: string;
  created_at: string;
}

export interface SMSMessageListResponse {
  total: number;
  items: SMSMessage[];
  page: number;
  page_size: number;
}

export interface WSSMSEvent {
  type: 'sms.received';
  device_id: string;
  message: {
    id: string;
    sender: string;
    body: string;
    received_at: string;
  };
}
