import React, { useEffect, useState, useCallback } from 'react';
import { useSearchParams } from 'react-router-dom';
import { MessageSquare, Search, Filter, Trash2, Wifi, WifiOff, RefreshCw, ChevronLeft, ChevronRight, AlertCircle } from 'lucide-react';
import { fetchDevices, fetchSMSMessages, deleteSMSMessage } from '../api/client';
import { useWebSocket } from '../hooks/useWebSocket';
import { Device, SMSMessage, WSSMSEvent } from '../types';

export const MessagesPage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedDeviceId = searchParams.get('deviceId') || '';

  const [devices, setDevices] = useState<Device[]>([]);
  const [messages, setMessages] = useState<SMSMessage[]>([]);
  const [total, setTotal] = useState<number>(0);
  const [page, setPage] = useState<number>(1);
  const [pageSize] = useState<number>(15);

  // Filters
  const [senderFilter, setSenderFilter] = useState('');
  const [queryFilter, setQueryFilter] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<SMSMessage | null>(null);

  // Load devices list for dropdown selector
  useEffect(() => {
    fetchDevices().then((data) => {
      setDevices(data);
      if (data.length > 0 && !selectedDeviceId) {
        setSearchParams({ deviceId: data[0].id });
      }
    }).catch(console.error);
  }, []);

  const loadMessages = useCallback(async () => {
    if (!selectedDeviceId) return;
    try {
      setLoading(true);
      setError(null);
      const res = await fetchSMSMessages(selectedDeviceId, {
        sender: senderFilter || undefined,
        query: queryFilter || undefined,
        start_date: startDate ? new Date(startDate).toISOString() : undefined,
        end_date: endDate ? new Date(endDate).toISOString() : undefined,
        page,
        page_size: pageSize,
      });
      setMessages(res.items);
      setTotal(res.total);
    } catch (err: any) {
      setError(err.message || 'Failed to fetch messages');
    } finally {
      setLoading(false);
    }
  }, [selectedDeviceId, senderFilter, queryFilter, startDate, endDate, page, pageSize]);

  useEffect(() => {
    loadMessages();
  }, [loadMessages]);

  // Handle incoming live WebSocket SMS events
  const handleLiveWSMessage = useCallback((event: WSSMSEvent) => {
    if (event.device_id === selectedDeviceId) {
      const newMsg: SMSMessage = {
        id: event.message.id,
        device_id: event.device_id,
        external_message_id: 'live_ws_' + Date.now(),
        sender: event.message.sender,
        body: event.message.body,
        received_at: event.message.received_at,
        created_at: new Date().toISOString(),
      };
      // Prepend live message to list
      setMessages((prev) => [newMsg, ...prev.filter((m) => m.id !== newMsg.id)]);
      setTotal((t) => t + 1);
    }
  }, [selectedDeviceId]);

  const { isConnected: isWSConnected } = useWebSocket(selectedDeviceId || null, handleLiveWSMessage);

  const handleDelete = async () => {
    if (!deleteTarget || !selectedDeviceId) return;
    try {
      await deleteSMSMessage(selectedDeviceId, deleteTarget.id);
      setMessages(messages.filter((m) => m.id !== deleteTarget.id));
      setTotal((t) => Math.max(0, t - 1));
      setDeleteTarget(null);
    } catch (err: any) {
      alert(err.message || 'Failed to delete message');
    }
  };

  const handleDeviceChange = (id: string) => {
    setSearchParams({ deviceId: id });
    setPage(1);
  };

  const formatTimestamp = (dateStr: string) => {
    try {
      const d = new Date(dateStr);
      return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) + ' • ' + d.toLocaleDateString();
    } catch {
      return dateStr;
    }
  };

  const totalPages = Math.ceil(total / pageSize) || 1;

  return (
    <div className="space-y-6">
      {/* Header bar */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between pb-4 border-b border-gray-200">
        <div>
          <div className="flex items-center space-x-3">
            <h1 className="text-2xl font-bold text-gray-900">Live SMS Stream</h1>
            <div
              className={`inline-flex items-center space-x-1 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                isWSConnected
                  ? 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                  : 'bg-amber-100 text-amber-800 border border-amber-200'
              }`}
            >
              {isWSConnected ? <Wifi className="w-3 h-3 text-emerald-600" /> : <WifiOff className="w-3 h-3 text-amber-600" />}
              <span>{isWSConnected ? 'LIVE FEED CONNECTED' : 'POLLING / RECONNECTING'}</span>
            </div>
          </div>
          <p className="text-sm text-gray-500 mt-1">
            Real-time display of authorized SMS events broadcasted from active client devices.
          </p>
        </div>

        {/* Device selector */}
        <div className="mt-4 md:mt-0 flex items-center space-x-3">
          <label className="text-xs font-bold text-gray-500 uppercase tracking-wider">Device:</label>
          <select
            value={selectedDeviceId}
            onChange={(e) => handleDeviceChange(e.target.value)}
            className="bg-white border border-gray-300 rounded-lg px-3 py-1.5 text-sm font-semibold text-gray-800 shadow-sm focus:ring-2 focus:ring-sky-500"
          >
            {devices.map((d) => (
              <option key={d.id} value={d.id}>
                {d.device_name} ({d.status})
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Filter toolbar */}
      <div className="bg-white p-4 rounded-xl border border-gray-200 shadow-sm grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div>
          <label className="block text-xs font-medium text-gray-500 mb-1">Search Keywords</label>
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-2.5 text-gray-400" />
            <input
              type="text"
              placeholder="Search sender or text..."
              value={queryFilter}
              onChange={(e) => { setQueryFilter(e.target.value); setPage(1); }}
              className="w-full pl-9 pr-3 py-1.5 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-sky-500"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-500 mb-1">Sender Filter</label>
          <div className="relative">
            <Filter className="w-4 h-4 absolute left-3 top-2.5 text-gray-400" />
            <input
              type="text"
              placeholder="+91XXXXXXXXXX"
              value={senderFilter}
              onChange={(e) => { setSenderFilter(e.target.value); setPage(1); }}
              className="w-full pl-9 pr-3 py-1.5 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-sky-500"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-500 mb-1">From Date</label>
          <input
            type="date"
            value={startDate}
            onChange={(e) => { setStartDate(e.target.value); setPage(1); }}
            className="w-full px-3 py-1.5 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-sky-500"
          />
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-500 mb-1">To Date</label>
          <input
            type="date"
            value={endDate}
            onChange={(e) => { setEndDate(e.target.value); setPage(1); }}
            className="w-full px-3 py-1.5 text-sm border border-gray-300 rounded-lg focus:ring-2 focus:ring-sky-500"
          />
        </div>
      </div>

      {/* Error message */}
      {error && (
        <div className="p-4 bg-rose-50 border border-rose-200 rounded-lg text-rose-800 text-sm flex items-center space-x-2">
          <AlertCircle className="w-5 h-5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Message List */}
      <div className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden">
        {loading && messages.length === 0 ? (
          <div className="py-12 text-center text-gray-500">
            <RefreshCw className="w-8 h-8 animate-spin mx-auto text-sky-600 mb-2" />
            <span>Loading synchronized messages...</span>
          </div>
        ) : messages.length === 0 ? (
          <div className="py-12 text-center text-gray-500 p-8">
            <MessageSquare className="w-12 h-12 text-gray-300 mx-auto mb-3" />
            <h3 className="text-base font-semibold text-gray-800">No Messages Found</h3>
            <p className="text-sm text-gray-500 max-w-sm mx-auto mt-1">
              No SMS messages match your current filter criteria or have been received yet.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-gray-100">
            {messages.map((msg) => (
              <div key={msg.id} className="p-4 hover:bg-slate-50/80 transition-colors flex items-start justify-between">
                <div className="space-y-1 pr-4 flex-1">
                  <div className="flex items-center space-x-3">
                    <span className="font-mono text-sm font-bold text-gray-900 bg-gray-100 px-2.5 py-0.5 rounded">
                      {msg.sender}
                    </span>
                    <span className="text-xs text-gray-400">
                      {formatTimestamp(msg.received_at)}
                    </span>
                  </div>
                  <p className="text-sm text-gray-800 font-sans leading-relaxed whitespace-pre-wrap">
                    "{msg.body}"
                  </p>
                </div>

                <button
                  onClick={() => setDeleteTarget(msg)}
                  className="p-1.5 text-gray-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors flex-shrink-0"
                  title="Delete message from server"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}

        {/* Pagination Footer */}
        <div className="bg-gray-50 px-4 py-3 border-t border-gray-200 flex items-center justify-between">
          <div className="text-xs text-gray-500">
            Showing <span className="font-medium text-gray-900">{messages.length}</span> of{' '}
            <span className="font-medium text-gray-900">{total}</span> messages
          </div>

          <div className="flex items-center space-x-2">
            <button
              disabled={page <= 1}
              onClick={() => setPage(page - 1)}
              className="p-1.5 bg-white border border-gray-300 rounded-md text-gray-600 hover:bg-gray-100 disabled:opacity-40"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="text-xs font-semibold text-gray-700 px-2">
              Page {page} of {totalPages}
            </span>
            <button
              disabled={page >= totalPages}
              onClick={() => setPage(page + 1)}
              className="p-1.5 bg-white border border-gray-300 rounded-md text-gray-600 hover:bg-gray-100 disabled:opacity-40"
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Delete Confirmation Modal */}
      {deleteTarget && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-2xl space-y-4">
            <h3 className="text-lg font-bold text-gray-900">Delete Message Record?</h3>
            <p className="text-sm text-gray-600">
              Are you sure you want to delete this message from sender <strong className="text-gray-900">{deleteTarget.sender}</strong>?
              This action cannot be undone and will be logged in audit records.
            </p>
            <div className="flex justify-end space-x-3 pt-2">
              <button
                onClick={() => setDeleteTarget(null)}
                className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-200"
              >
                Cancel
              </button>
              <button
                onClick={handleDelete}
                className="px-4 py-2 bg-rose-600 text-white rounded-lg text-sm font-semibold hover:bg-rose-700"
              >
                Delete Record
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
