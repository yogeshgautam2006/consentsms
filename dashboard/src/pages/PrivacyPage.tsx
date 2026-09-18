import React from 'react';
import { Shield, Eye, Lock, Power, Server } from 'lucide-react';

export const PrivacyPage: React.FC = () => {
  return (
    <div className="space-y-6 max-w-4xl">
      <div className="pb-4 border-b border-gray-200">
        <h1 className="text-2xl font-bold text-gray-900">Privacy & Data Governance Policy</h1>
        <p className="text-sm text-gray-500">
          ConsentSMS is built on strict consent, total transparency, and zero-stealth principles.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm space-y-3">
          <div className="p-2 bg-sky-50 text-sky-600 rounded-lg w-fit">
            <Eye className="w-5 h-5" />
          </div>
          <h3 className="text-base font-bold text-gray-900">1. What Data is Collected?</h3>
          <p className="text-xs text-gray-600 leading-relaxed">
            Only explicit incoming SMS events are processed after you grant Android runtime permissions.
            Captured fields are limited to:
          </p>
          <ul className="text-xs font-semibold text-gray-800 list-disc list-inside space-y-1">
            <li>Sender phone number / alphanumeric ID</li>
            <li>Message body text</li>
            <li>Received timestamp</li>
            <li>Generated unique client message identifier</li>
          </ul>
        </div>

        <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm space-y-3">
          <div className="p-2 bg-indigo-50 text-indigo-600 rounded-lg w-fit">
            <Server className="w-5 h-5" />
          </div>
          <h3 className="text-base font-bold text-gray-900">2. Why & Where Transmitted?</h3>
          <p className="text-xs text-gray-600 leading-relaxed">
            Data is transmitted exclusively over encrypted HTTPS to your configured ConsentSMS backend server. It is processed solely to display live SMS notifications on your private web dashboard.
          </p>
        </div>

        <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm space-y-3">
          <div className="p-2 bg-emerald-50 text-emerald-600 rounded-lg w-fit">
            <Lock className="w-5 h-5" />
          </div>
          <h3 className="text-base font-bold text-gray-900">3. Retention & Automatic Purge</h3>
          <p className="text-xs text-gray-600 leading-relaxed">
            Synchronized messages are stored with a strict 30-day retention window (`SMS_RETENTION_DAYS=30`). An automated background task permanently purges all records older than 30 days.
          </p>
        </div>

        <div className="bg-white p-6 rounded-xl border border-gray-200 shadow-sm space-y-3">
          <div className="p-2 bg-rose-50 text-rose-600 rounded-lg w-fit">
            <Power className="w-5 h-5" />
          </div>
          <h3 className="text-base font-bold text-gray-900">4. How to Stop Synchronization</h3>
          <p className="text-xs text-gray-600 leading-relaxed">
            You can stop synchronization at any time by tapping <strong>[STOP SYNC]</strong> inside the ConsentSMS Android app or by toggling sync state on the Devices page. Revoking Android SMS permissions instantly stops ingestion.
          </p>
        </div>
      </div>

      <div className="bg-slate-900 text-white p-6 rounded-xl shadow-md space-y-4">
        <div className="flex items-center space-x-3">
          <Shield className="w-6 h-6 text-sky-400" />
          <h3 className="text-lg font-bold">Zero-Stealth Guarantee & Compliance</h3>
        </div>
        <p className="text-xs text-slate-300 leading-relaxed">
          ConsentSMS strictly prohibits stealth operations, hidden app icons, notification interception, root exploits, or silent historical scraping. The device owner is visibly notified when synchronization is active.
        </p>
      </div>
    </div>
  );
};
