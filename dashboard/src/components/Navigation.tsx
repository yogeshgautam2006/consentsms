import React from 'react';
import { NavLink, useNavigate } from 'react-router-dom';
import { Shield, Smartphone, MessageSquare, Settings, Lock, LogOut } from 'lucide-react';
import { useAuth } from '../hooks/useAuth';

export const Navigation: React.FC = () => {
  const { email, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <header className="bg-white border-b border-gray-200 shadow-sm sticky top-0 z-30">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16">
          {/* Logo / Brand */}
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-sky-50 text-sky-600 rounded-lg border border-sky-100">
              <Shield className="w-6 h-6" />
            </div>
            <div>
              <span className="text-xl font-bold tracking-tight text-gray-900">ConsentSMS</span>
              <span className="hidden sm:inline-block ml-2 px-2 py-0.5 text-xs font-medium bg-emerald-100 text-emerald-800 rounded-full">
                Zero-Stealth Authorized Sync
              </span>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="flex space-x-1 sm:space-x-4">
            <NavLink
              to="/devices"
              className={({ isActive }) =>
                `flex items-center space-x-1.5 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-sky-50 text-sky-700'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                }`
              }
            >
              <Smartphone className="w-4 h-4" />
              <span>Devices</span>
            </NavLink>

            <NavLink
              to="/messages"
              className={({ isActive }) =>
                `flex items-center space-x-1.5 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-sky-50 text-sky-700'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                }`
              }
            >
              <MessageSquare className="w-4 h-4" />
              <span>Messages</span>
            </NavLink>

            <NavLink
              to="/settings"
              className={({ isActive }) =>
                `flex items-center space-x-1.5 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-sky-50 text-sky-700'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                }`
              }
            >
              <Settings className="w-4 h-4" />
              <span>Settings</span>
            </NavLink>

            <NavLink
              to="/privacy"
              className={({ isActive }) =>
                `flex items-center space-x-1.5 px-3 py-2 rounded-md text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-sky-50 text-sky-700'
                    : 'text-gray-600 hover:text-gray-900 hover:bg-gray-100'
                }`
              }
            >
              <Lock className="w-4 h-4" />
              <span>Privacy</span>
            </NavLink>
          </nav>

          {/* User Status & Logout */}
          <div className="flex items-center space-x-4">
            <span className="hidden md:inline-block text-xs font-medium text-gray-500 bg-gray-100 px-2.5 py-1 rounded-md">
              {email}
            </span>
            <button
              onClick={handleLogout}
              className="flex items-center space-x-1 px-3 py-1.5 text-xs font-semibold text-rose-700 bg-rose-50 hover:bg-rose-100 rounded-md transition-colors"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span>Logout</span>
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};
