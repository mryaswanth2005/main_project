'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import Navbar from '@/components/Navbar';
import LevelBadge from '@/components/LevelBadge';
import type { Student, MetricSnapshot } from '@/lib/types';

export default function DashboardPage() {
  const router = useRouter();
  const [student, setStudent] = useState<Student | null>(null);
  const [metrics, setMetrics] = useState<MetricSnapshot | null>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadData();
  }, []);

  async function loadData() {
    try {
      const [profile, metricsData, historyData] = await Promise.all([
        api.getProfile(),
        api.getMetrics().catch(() => null),
        api.getTaskHistory(5).catch(() => ({ history: [] })),
      ]);
      setStudent(profile);
      setMetrics(metricsData);
      setHistory(historyData.history || []);
    } catch {
      router.push('/login');
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!student) return null;

  const levelProgress = student.level_score;

  return (
    <div className="min-h-screen bg-slate-900">
      <Navbar studentName={student.full_name || student.username} />

      <main className="max-w-7xl mx-auto px-4 py-8">
        {/* Welcome Banner */}
        <div className="card mb-8 bg-gradient-to-r from-primary-900/50 to-accent-900/30 border-primary-800">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-slate-100">
                Welcome back, {student.full_name || student.username}!
              </h1>
              <p className="text-slate-400 mt-1">
                {!student.diagnostic_completed
                  ? 'Complete your diagnostic test to get started'
                  : `Continue your journey to master reasoning • ${student.total_tasks_completed} tasks completed`}
              </p>
            </div>
            <div className="text-right">
              <LevelBadge level={student.current_level} />
              <div className="mt-2">
                <div className="w-40 bg-slate-700 rounded-full h-2">
                  <div
                    className="bg-gradient-to-r from-primary-500 to-accent-500 h-2 rounded-full transition-all duration-500"
                    style={{ width: `${levelProgress}%` }}
                  />
                </div>
                <p className="text-xs text-slate-500 mt-1">Level Progress: {levelProgress.toFixed(1)}%</p>
              </div>
            </div>
          </div>
        </div>

        {/* Action Buttons */}
        {!student.diagnostic_completed ? (
          <div className="card text-center py-12 mb-8">
            <div className="w-16 h-16 mx-auto mb-4 bg-primary-900/50 rounded-full flex items-center justify-center">
              <span className="text-3xl">🧠</span>
            </div>
            <h2 className="text-xl font-bold text-slate-200 mb-2">Start Your Journey</h2>
            <p className="text-slate-400 mb-6 max-w-md mx-auto">
              Take a short diagnostic test so our AI can understand your reasoning abilities and
              create a personalized learning path.
            </p>
            <button onClick={() => router.push('/diagnostic')} className="btn-primary text-lg px-8 py-3">
              Begin Diagnostic Test
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
            <button
              onClick={() => router.push('/tasks')}
              className="card hover:border-primary-600 transition-colors text-left group"
            >
              <span className="text-3xl mb-3 block">⚡</span>
              <h3 className="font-semibold text-slate-200 group-hover:text-primary-300">Practice Tasks</h3>
              <p className="text-sm text-slate-400 mt-1">AI-generated reasoning challenges</p>
            </button>
            <button
              onClick={() => router.push('/analytics')}
              className="card hover:border-accent-600 transition-colors text-left group"
            >
              <span className="text-3xl mb-3 block">📊</span>
              <h3 className="font-semibold text-slate-200 group-hover:text-accent-300">Analytics</h3>
              <p className="text-sm text-slate-400 mt-1">Track your reasoning growth</p>
            </button>
            <div className="card">
              <span className="text-3xl mb-3 block">🔥</span>
              <h3 className="font-semibold text-slate-200">Streak</h3>
              <p className="text-3xl font-bold text-accent-400 mt-1">
                {metrics?.tasks_completed || 0}
              </p>
              <p className="text-sm text-slate-400">tasks this week</p>
            </div>
          </div>
        )}

        {/* Metrics Grid */}
        {metrics && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <MetricCard label="Accuracy" value={`${(metrics.accuracy * 100).toFixed(1)}%`} icon="🎯" />
            <MetricCard label="Reasoning Depth" value={`${(metrics.avg_reasoning_depth * 100).toFixed(0)}%`} icon="🧠" />
            <MetricCard label="Retention" value={`${(metrics.knowledge_retention_rate * 100).toFixed(0)}%`} icon="💡" />
            <MetricCard label="Efficiency" value={`${(metrics.adaptive_efficiency * 100).toFixed(0)}%`} icon="⚡" />
          </div>
        )}

        {/* Cognitive Profile */}
        {student.diagnostic_completed && (
          <div className="card mb-8">
            <h3 className="font-semibold text-slate-200 mb-4">Cognitive Profile</h3>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
              {Object.entries(student.cognitive_profile).map(([skill, value]) => (
                <div key={skill} className="flex items-center gap-3">
                  <span className="text-sm text-slate-400 w-20 capitalize">{skill}</span>
                  <div className="flex-1 bg-slate-700 rounded-full h-2.5">
                    <div
                      className="bg-primary-500 h-2.5 rounded-full transition-all duration-500"
                      style={{ width: `${(value as number) * 100}%` }}
                    />
                  </div>
                  <span className="text-sm text-slate-300 w-10 text-right">
                    {((value as number) * 100).toFixed(0)}%
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Recent History */}
        {history.length > 0 && (
          <div className="card">
            <h3 className="font-semibold text-slate-200 mb-4">Recent Activity</h3>
            <div className="space-y-3">
              {history.map((item: any, i: number) => (
                <div
                  key={i}
                  className="flex items-center justify-between py-2 border-b border-slate-700 last:border-0"
                >
                  <div>
                    <p className="text-sm text-slate-300">{item.title}</p>
                    <p className="text-xs text-slate-500 capitalize">{item.domain} • Difficulty {(item.difficulty * 100).toFixed(0)}%</p>
                  </div>
                  <div className="text-right">
                    <span className={`text-sm font-medium ${item.is_correct ? 'text-accent-400' : 'text-red-400'}`}>
                      {(item.overall_score * 100).toFixed(0)}%
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function MetricCard({ label, value, icon }: { label: string; value: string; icon: string }) {
  return (
    <div className="card text-center">
      <span className="text-2xl">{icon}</span>
      <p className="text-2xl font-bold text-slate-100 mt-2">{value}</p>
      <p className="text-xs text-slate-400 mt-1">{label}</p>
    </div>
  );
}
