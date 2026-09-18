import React from 'react';
import { Server, Clock, Lock, CheckCircle2 } from 'lucide-react';

export const SettingsPage: React.FC = () => {
  const apiBase = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="pb-4 border-b border-gray-200">
        <h1 className="text-2xl font-bold text-gray-900">System & Synchronization Settings</h1>
        <p className="text-sm text-gray-500">
          Overview of backend configuration, security posture, and retention policies.
        </p>
      </div>

      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6 space-y-6">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-sky-50 text-sky-600 rounded-lg">
            <Server className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-bold text-gray-900">Backend Endpoint Configuration</h2>
            <p className="text-xs text-gray-500">Target server for REST API and WebSocket events</p>
          </div>
        </div>

        <div className="bg-gray-50 p-4 rounded-lg border border-gray-200 font-mono text-xs space-y-2 text-gray-800">
          <div><strong className="text-gray-500">API BASE URL:</strong> {apiBase}</div>
          <div><strong className="text-gray-500">WEBSOCKET URL:</strong> {apiBase.replace('http', 'ws')}/ws/devices/&#123;device_id&#125;</div>
          <div><strong className="text-gray-500">INGESTION ROUTE:</strong> POST /api/v1/sms/events</div>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6 space-y-6">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-emerald-50 text-emerald-600 rounded-lg">
            <Clock className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-bold text-gray-900">Configurable Data Retention Schedule</h2>
            <p className="text-xs text-gray-500">Automated server cleanup of historical SMS records</p>
          </div>
        </div>

        <div className="space-y-3 text-sm text-gray-600">
          <div className="flex items-center space-x-2 text-emerald-700 font-semibold bg-emerald-50/50 p-3 rounded-lg border border-emerald-100">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 flex-shrink-0" />
            <span>SMS_RETENTION_DAYS = 30 Days (Active Server Policy)</span>
          </div>
          <p>
            The backend executes an automated background cleanup job every 24 hours. Messages older than 30 days are permanently deleted from the database to minimize retained user data.
          </p>
        </div>
      </div>

      <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-6 space-y-4">
        <div className="flex items-center space-x-3">
          <div className="p-2 bg-amber-50 text-amber-600 rounded-lg">
            <Lock className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-bold text-gray-900">Security & Authorization Controls</h2>
            <p className="text-xs text-gray-500">Hardened safeguards protecting device data</p>
          </div>
        </div>

        <ul className="space-y-2 text-xs text-gray-600 list-disc list-inside">
          <li><strong>HMAC-SHA256 Token Storage:</strong> Device secrets are never stored in plaintext on the database.</li>
          <li><strong>Strict User Scoping:</strong> Devices and SMS messages are strictly isolated per authenticated account.</li>
          <li><strong>Audit Logging:</strong> Critical operations (login, device registration, sync toggle, deletion) leave audit logs.</li>
        </ul>
      </div>
    </div>
  );
};
