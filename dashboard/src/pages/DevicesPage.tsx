import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Smartphone, RefreshCw, AlertTriangle, MessageSquare, Power, Trash2, Plus, Copy, Check, X, ShieldCheck } from 'lucide-react';
import { fetchDevices, toggleDeviceSync, revokeDevice, createEnrollmentCode, EnrollmentCodeResponse } from '../api/client';
import { Device } from '../types';

export const DevicesPage: React.FC = () => {
  const [devices, setDevices] = useState<Device[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [revokeTarget, setRevokeTarget] = useState<Device | null>(null);
  
  // Pairing modal state
  const [showPairModal, setShowPairModal] = useState(false);
  const [pairingCodeData, setPairingCodeData] = useState<EnrollmentCodeResponse | null>(null);
  const [pairingLoading, setPairingLoading] = useState(false);
  const [pairingError, setPairingError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [timeLeft, setTimeLeft] = useState<number>(0);

  const navigate = useNavigate();

  const loadDevices = async () => {
    try {
      setLoading(true);
      setError(null);
      const data = await fetchDevices();
      setDevices(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load authorized devices');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDevices();
    const interval = setInterval(loadDevices, 15000);
    return () => clearInterval(interval);
  }, []);

  // Timer countdown for enrollment code
  useEffect(() => {
    if (timeLeft <= 0) return;
    const timer = setInterval(() => {
      setTimeLeft(prev => Math.max(0, prev - 1));
    }, 1000);
    return () => clearInterval(timer);
  }, [timeLeft]);

  const handleOpenPairModal = async () => {
    setShowPairModal(true);
    setPairingLoading(true);
    setPairingError(null);
    setCopied(false);
    try {
      const resp = await createEnrollmentCode();
      setPairingCodeData(resp);
      setTimeLeft(resp.expires_in_seconds);
    } catch (err: any) {
      setPairingError(err.message || 'Failed to generate enrollment pairing code');
    } finally {
      setPairingLoading(false);
    }
  };

  const handleCopyCode = () => {
    if (!pairingCodeData) return;
    navigator.clipboard.writeText(pairingCodeData.enrollment_code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const formatTimer = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}:${secs < 10 ? '0' : ''}${secs}`;
  };

  const handleToggleSync = async (device: Device) => {
    try {
      const updated = await toggleDeviceSync(device.id, !device.sync_enabled);
      setDevices(devices.map(d => d.id === device.id ? updated : d));
    } catch (err: any) {
      alert(err.message || 'Failed to toggle synchronization state');
    }
  };

  const handleConfirmRevoke = async () => {
    if (!revokeTarget) return;
    try {
      await revokeDevice(revokeTarget.id);
      setDevices(devices.filter(d => d.id !== revokeTarget.id));
      setRevokeTarget(null);
    } catch (err: any) {
      alert(err.message || 'Failed to revoke device credentials');
    }
  };

  const getTimeAgo = (dateStr: string) => {
    const diffSeconds = Math.floor((new Date().getTime() - new Date(dateStr).getTime()) / 1000);
    if (diffSeconds < 60) return `${Math.max(1, diffSeconds)} seconds ago`;
    if (diffSeconds < 3600) return `${Math.floor(diffSeconds / 60)} minutes ago`;
    return `${Math.floor(diffSeconds / 3600)} hours ago`;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between pb-4 border-b border-gray-200">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Authorized Devices</h1>
          <p className="text-sm text-gray-500">
            Registered devices with explicit user consent for SMS synchronization.
          </p>
        </div>
        <div className="mt-3 sm:mt-0 flex items-center space-x-2">
          <button
            onClick={handleOpenPairModal}
            data-testid="pair-android-device-header-btn"
            className="inline-flex items-center space-x-1.5 px-3.5 py-1.5 bg-sky-600 border border-sky-600 rounded-lg text-sm font-semibold text-white hover:bg-sky-700 shadow-sm transition-colors"
          >
            <Plus className="w-4 h-4" />
            <span>Pair Android Device</span>
          </button>
          <button
            onClick={loadDevices}
            data-testid="refresh-status-btn"
            className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-white border border-gray-300 rounded-lg text-sm font-medium text-gray-700 hover:bg-gray-50 shadow-sm"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            <span>Refresh Status</span>
          </button>
        </div>
      </div>

      {error && (
        <div className="p-4 bg-rose-50 border border-rose-200 rounded-lg text-rose-800 text-sm flex items-center space-x-2">
          <AlertTriangle className="w-5 h-5 flex-shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading && devices.length === 0 ? (
        <div className="py-12 text-center text-gray-500">
          <RefreshCw className="w-8 h-8 animate-spin mx-auto text-sky-600 mb-2" />
          <span>Scanning authorized devices...</span>
        </div>
      ) : devices.length === 0 ? (
        <div className="py-12 bg-white rounded-xl border border-gray-200 text-center p-8">
          <Smartphone className="w-12 h-12 text-gray-400 mx-auto mb-3" />
          <h3 className="text-lg font-semibold text-gray-900">No Authorized Devices Registered</h3>
          <p className="text-sm text-gray-500 max-w-md mx-auto mt-1 mb-6">
            Install ConsentSMS on your Android device, grant explicit consent, and pair using a secure one-time pairing code.
          </p>
          <button
            onClick={handleOpenPairModal}
            data-testid="pair-android-device-empty-btn"
            className="inline-flex items-center space-x-2 px-4 py-2 bg-sky-600 text-white rounded-lg text-sm font-semibold hover:bg-sky-700 shadow-sm"
          >
            <Plus className="w-4 h-4" />
            <span>Pair Android Device</span>
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {devices.map((device) => (
            <div
              key={device.id}
              className="bg-white rounded-xl border border-gray-200 shadow-sm overflow-hidden hover:shadow-md transition-shadow"
            >
              <div className="p-6 space-y-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-center space-x-3">
                    <div className="p-2.5 bg-gray-100 rounded-lg text-gray-700">
                      <Smartphone className="w-6 h-6" />
                    </div>
                    <div>
                      <h3 className="text-base font-bold text-gray-900">{device.device_name}</h3>
                      <p className="text-xs text-gray-500">{device.platform} • v{device.app_version}</p>
                    </div>
                  </div>

                  <span
                    className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                      device.status === 'ONLINE'
                        ? 'bg-emerald-100 text-emerald-800 border border-emerald-200'
                        : 'bg-gray-100 text-gray-700 border border-gray-200'
                    }`}
                  >
                    <span className={`w-1.5 h-1.5 rounded-full mr-1.5 ${device.status === 'ONLINE' ? 'bg-emerald-500' : 'bg-gray-400'}`}></span>
                    {device.status}
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-4 py-3 border-y border-gray-100 text-sm">
                  <div>
                    <span className="block text-xs font-medium text-gray-400">LAST SEEN</span>
                    <span className="font-medium text-gray-800">{getTimeAgo(device.last_seen_at)}</span>
                  </div>
                  <div>
                    <span className="block text-xs font-medium text-gray-400">SYNC STATE</span>
                    <span className={`font-semibold ${device.sync_enabled ? 'text-sky-600' : 'text-rose-600'}`}>
                      {device.sync_enabled ? 'ENABLED' : 'DISABLED'}
                    </span>
                  </div>
                </div>

                <div className="flex items-center justify-between pt-2">
                  <button
                    onClick={() => navigate(`/messages?deviceId=${device.id}`)}
                    className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-sky-50 text-sky-700 hover:bg-sky-100 rounded-lg text-xs font-semibold transition-colors"
                  >
                    <MessageSquare className="w-3.5 h-3.5" />
                    <span>View Messages</span>
                  </button>

                  <div className="flex items-center space-x-2">
                    <button
                      onClick={() => handleToggleSync(device)}
                      className={`inline-flex items-center space-x-1 px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                        device.sync_enabled
                          ? 'bg-amber-50 text-amber-700 hover:bg-amber-100'
                          : 'bg-emerald-50 text-emerald-700 hover:bg-emerald-100'
                      }`}
                    >
                      <Power className="w-3.5 h-3.5" />
                      <span>{device.sync_enabled ? 'STOP SYNC' : 'RESUME SYNC'}</span>
                    </button>

                    <button
                      onClick={() => setRevokeTarget(device)}
                      className="p-1.5 text-gray-400 hover:text-rose-600 hover:bg-rose-50 rounded-lg transition-colors"
                      title="Revoke Device"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Modal for Pairing Device */}
      {showPairModal && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl max-w-lg w-full p-6 shadow-2xl space-y-5">
            <div className="flex items-center justify-between pb-3 border-b border-gray-100">
              <div className="flex items-center space-x-2.5 text-sky-600">
                <ShieldCheck className="w-6 h-6 text-sky-600" />
                <h3 className="text-lg font-bold text-gray-900">Pair Android Device</h3>
              </div>
              <button
                onClick={() => setShowPairModal(false)}
                className="text-gray-400 hover:text-gray-600 p-1 rounded-lg hover:bg-gray-100"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {pairingLoading ? (
              <div className="py-10 text-center space-y-3">
                <RefreshCw className="w-8 h-8 animate-spin mx-auto text-sky-600" />
                <p className="text-sm text-gray-500 font-medium">Generating secure pairing code...</p>
              </div>
            ) : pairingError ? (
              <div className="space-y-4">
                <div className="p-4 bg-rose-50 border border-rose-200 rounded-lg text-rose-800 text-sm flex items-center space-x-2">
                  <AlertTriangle className="w-5 h-5 flex-shrink-0" />
                  <span>{pairingError}</span>
                </div>
                <button
                  onClick={handleOpenPairModal}
                  className="w-full py-2 bg-sky-600 text-white rounded-lg text-sm font-semibold hover:bg-sky-700"
                >
                  Try Again
                </button>
              </div>
            ) : pairingCodeData ? (
              <div className="space-y-4">
                <div className="text-center space-y-2">
                  <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">
                    One-Time Pairing Code
                  </span>
                  <div className="flex items-center justify-center space-x-3">
                    <div className="font-mono text-3xl font-extrabold tracking-widest text-sky-700 bg-sky-50 border-2 border-sky-200 py-3 px-6 rounded-xl select-all shadow-inner">
                      {pairingCodeData.enrollment_code}
                    </div>
                    <button
                      onClick={handleCopyCode}
                      className="p-3 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-xl transition-colors"
                      title="Copy code"
                    >
                      {copied ? <Check className="w-5 h-5 text-emerald-600" /> : <Copy className="w-5 h-5" />}
                    </button>
                  </div>
                  <div className="text-xs text-gray-500 font-medium pt-1">
                    {timeLeft > 0 ? (
                      <span>Code expires in <strong className="text-gray-800">{formatTimer(timeLeft)}</strong></span>
                    ) : (
                      <span className="text-rose-600 font-semibold">Code expired</span>
                    )}
                  </div>
                </div>

                <div className="bg-gray-50 rounded-xl p-4 border border-gray-200 text-xs text-gray-700 space-y-2.5">
                  <h4 className="font-bold text-gray-900 text-sm">3-Step Pairing Instructions:</h4>
                  <ol className="list-decimal list-inside space-y-1.5 leading-relaxed">
                    <li>Open <strong>ConsentSMS</strong> on your Android phone.</li>
                    <li>Read the consent notice and tap <strong>Grant SMS Access</strong> to allow Android SMS permissions.</li>
                    <li>Tap <strong>Connect Device</strong> and type the 6-digit code above.</li>
                  </ol>
                </div>

                <p className="text-xs text-gray-400 italic text-center">
                  Once paired, the device receives unique device credentials. No user password or permanent JWT is stored on the phone.
                </p>

                <div className="flex justify-between items-center pt-2">
                  <button
                    onClick={handleOpenPairModal}
                    className="text-xs font-semibold text-sky-600 hover:text-sky-800 underline"
                  >
                    Generate New Code
                  </button>
                  <div className="flex items-center space-x-2">
                    <button
                      onClick={() => setShowPairModal(false)}
                      className="px-3.5 py-2 bg-gray-100 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-200 transition-colors"
                    >
                      Cancel
                    </button>
                    <button
                      onClick={() => {
                        setShowPairModal(false);
                        loadDevices();
                      }}
                      className="px-4 py-2 bg-sky-600 text-white rounded-lg text-sm font-semibold hover:bg-sky-700 transition-colors"
                    >
                      Done
                    </button>
                  </div>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      )}

      {/* Confirmation Modal for Revoking Device */}
      {revokeTarget && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center space-x-3 text-rose-600">
              <AlertTriangle className="w-6 h-6" />
              <h3 className="text-lg font-bold">Revoke Device Authorization?</h3>
            </div>
            <p className="text-sm text-gray-600">
              Are you sure you want to revoke credentials for <strong className="text-gray-900">{revokeTarget.device_name}</strong>?
              This will permanently invalidate its access token and halt all future synchronization.
            </p>
            <div className="flex justify-end space-x-3 pt-2">
              <button
                onClick={() => setRevokeTarget(null)}
                className="px-4 py-2 bg-gray-100 text-gray-700 rounded-lg text-sm font-medium hover:bg-gray-200"
              >
                Cancel
              </button>
              <button
                onClick={handleConfirmRevoke}
                className="px-4 py-2 bg-rose-600 text-white rounded-lg text-sm font-semibold hover:bg-rose-700"
              >
                Revoke Credentials
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
