'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import LevelBadge from '@/components/LevelBadge';

interface NavItem {
  href: string;
  label: string;
  icon: string;
}

const navItems: NavItem[] = [
  { href: '/dashboard', label: 'Dashboard', icon: '📊' },
  { href: '/tasks', label: 'Tasks', icon: '🧩' },
  { href: '/diagnostic', label: 'Diagnostic', icon: '🎯' },
  { href: '/analytics', label: 'Analytics', icon: '📈' },
];

export default function Navbar({ studentName }: { studentName: string }) {
  const pathname = usePathname();
  const [name, setName] = useState(studentName);
  const [level, setLevel] = useState('');
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    async function loadProfile() {
      try {
        const profile = await api.getProfile();
        setName(profile.name);
        setLevel(profile.current_level);
      } catch {
        // Not logged in
      }
    }
    if (!studentName) loadProfile();
  }, [studentName]);

  function logout() {
    localStorage.removeItem('token');
    window.location.href = '/login';
  }

  return (
    <nav className="bg-slate-800 border-b border-slate-700 sticky top-0 z-50">
      <div className="max-w-6xl mx-auto px-4">
        <div className="flex items-center justify-between h-14">
          {/* Logo */}
          <Link href="/dashboard" className="flex items-center gap-2">
            <span className="text-xl font-bold bg-gradient-to-r from-primary-400 to-accent-400 bg-clip-text text-transparent">
              R-Zero
            </span>
            <span className="text-xs text-slate-500 hidden sm:inline">Learning System</span>
          </Link>

          {/* Nav Links */}
          <div className="hidden md:flex items-center gap-1">
            {navItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
                  pathname === item.href
                    ? 'bg-primary-600/20 text-primary-400'
                    : 'text-slate-400 hover:text-slate-200 hover:bg-slate-700/50'
                }`}
              >
                <span className="mr-1.5">{item.icon}</span>
                {item.label}
              </Link>
            ))}
          </div>

          {/* User Info */}
          <div className="flex items-center gap-3">
            {level && <LevelBadge level={level} />}
            <div className="relative">
              <button
                onClick={() => setMenuOpen(!menuOpen)}
                className="flex items-center gap-2 px-3 py-1.5 rounded-md text-sm text-slate-300 hover:bg-slate-700 transition-colors"
              >
                <span className="w-7 h-7 rounded-full bg-primary-600 flex items-center justify-center text-xs font-medium text-white">
                  {name ? name[0].toUpperCase() : '?'}
                </span>
                <span className="hidden sm:inline">{name || 'Student'}</span>
              </button>

              {menuOpen && (
                <div className="absolute right-0 mt-1 w-48 bg-slate-800 border border-slate-700 rounded-lg shadow-xl py-1 z-50">
                  <Link
                    href="/dashboard"
                    className="block px-4 py-2 text-sm text-slate-300 hover:bg-slate-700"
                    onClick={() => setMenuOpen(false)}
                  >
                    Dashboard
                  </Link>
                  <Link
                    href="/analytics"
                    className="block px-4 py-2 text-sm text-slate-300 hover:bg-slate-700"
                    onClick={() => setMenuOpen(false)}
                  >
                    My Analytics
                  </Link>
                  <hr className="border-slate-700 my-1" />
                  <button
                    onClick={logout}
                    className="block w-full text-left px-4 py-2 text-sm text-red-400 hover:bg-slate-700"
                  >
                    Sign Out
                  </button>
                </div>
              )}
            </div>

            {/* Mobile Menu Toggle */}
            <button
              onClick={() => setMenuOpen(!menuOpen)}
              className="md:hidden p-2 text-slate-400 hover:text-slate-200"
            >
              ☰
            </button>
          </div>
        </div>

        {/* Mobile Nav */}
        {menuOpen && (
          <div className="md:hidden border-t border-slate-700 py-2">
            {navItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMenuOpen(false)}
                className={`block px-3 py-2 rounded-md text-sm ${
                  pathname === item.href
                    ? 'text-primary-400 bg-primary-600/10'
                    : 'text-slate-400 hover:text-slate-200'
                }`}
              >
                <span className="mr-2">{item.icon}</span>
                {item.label}
              </Link>
            ))}
          </div>
        )}
      </div>
    </nav>
  );
}
