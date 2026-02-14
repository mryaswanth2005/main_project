'use client';

import { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import Navbar from '@/components/Navbar';
import ProgressChart from '@/components/ProgressChart';
import type { ProgressAnalytics, MetricSnapshot } from '@/lib/types';

interface RetentionData {
  domain: string;
  retention: number;
  days_since_practice: number;
  stability: number;
  optimal_review_in_days: number;
}

interface SystemStatus {
  challenger_elo: number;
  solver_elo: number;
  total_matches: number;
  evolution_epoch: number;
  framework_version: string;
}

export default function AnalyticsPage() {
  const [progress, setProgress] = useState<ProgressAnalytics | null>(null);
  const [metrics, setMetrics] = useState<MetricSnapshot[]>([]);
  const [retention, setRetention] = useState<RetentionData[]>([]);
  const [systemStatus, setSystemStatus] = useState<SystemStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'progress' | 'metrics' | 'retention' | 'system'>('progress');

  useEffect(() => {
    loadAll();
  }, []);

  async function loadAll() {
    try {
      const [p, m, r, s] = await Promise.all([
        api.getProgress(),
        api.getMetrics(),
        api.getRetention(),
        api.getSystemStatus(),
      ]);
      setProgress(p);
      setMetrics(m);
      setRetention(r);
      setSystemStatus(s);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center">
        <div className="text-slate-400 text-lg">Loading analytics...</div>
      </div>
    );
  }

  const tabs = [
    { key: 'progress' as const, label: 'Progress' },
    { key: 'metrics' as const, label: 'Metrics' },
    { key: 'retention' as const, label: 'Retention' },
    { key: 'system' as const, label: 'System' },
  ];

  return (
    <div className="min-h-screen bg-slate-900">
      <Navbar studentName="" />

      <main className="max-w-6xl mx-auto px-4 py-8">
        <h1 className="text-2xl font-bold text-slate-100 mb-6">Analytics & Insights</h1>

        {/* Tabs */}
        <div className="flex gap-1 mb-6 bg-slate-800 rounded-lg p-1 w-fit">
          {tabs.map((tab) => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
                activeTab === tab.key
                  ? 'bg-primary-600 text-white'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        {/* Progress Tab */}
        {activeTab === 'progress' && progress && (
          <div className="space-y-6 animate-fade-in">
            {/* Summary Cards */}
            <div className="grid grid-cols-4 gap-4">
              <SummaryCard label="Total Tasks" value={(progress.total_tasks_attempted ?? 0).toString()} />
              <SummaryCard label="Accuracy" value={`${((progress.overall_accuracy ?? 0) * 100).toFixed(1)}%`} />
              <SummaryCard label="Avg Reasoning" value={(progress.average_reasoning_score ?? 0).toFixed(2)} />
              <SummaryCard label="Improvement" value={`${(progress.improvement_rate ?? 0) >= 0 ? '+' : ''}${((progress.improvement_rate ?? 0) * 100).toFixed(1)}%`} />
            </div>

            {/* Charts */}
            <div className="grid grid-cols-2 gap-6">
              <div className="card">
                <h3 className="font-semibold text-slate-200 mb-4">Accuracy Over Time</h3>
                <ProgressChart
                  data={(progress.accuracy_over_time ?? []).map((d, i) => ({
                    name: `W${i + 1}`,
                    value: d.accuracy * 100,
                  }))}
                  color="#6366f1"
                  yLabel="Accuracy %"
                />
              </div>
              <div className="card">
                <h3 className="font-semibold text-slate-200 mb-4">Reasoning Depth</h3>
                <ProgressChart
                  data={(progress.reasoning_depth_over_time ?? []).map((d, i) => ({
                    name: `W${i + 1}`,
                    value: d.value * 100,
                  }))}
                  color="#22c55e"
                  yLabel="Score %"
                />
              </div>
            </div>

            {/* Domain Performance */}
            <div className="card">
              <h3 className="font-semibold text-slate-200 mb-4">Performance by Domain</h3>
              <div className="grid grid-cols-3 gap-4">
                {Object.entries(progress.domain_performance ?? {}).map(([domain, data]: [string, any]) => (
                  <div key={domain} className="bg-slate-700/50 rounded-lg p-4">
                    <h4 className="text-sm font-medium text-slate-300 capitalize mb-2">
                      {domain.replace('_', ' ')}
                    </h4>
                    <div className="flex justify-between text-xs text-slate-400 mb-1">
                      <span>Accuracy</span>
                      <span>{(data.accuracy * 100).toFixed(0)}%</span>
                    </div>
                    <div className="w-full bg-slate-600 rounded-full h-1.5 mb-2">
                      <div
                        className="bg-primary-500 h-1.5 rounded-full"
                        style={{ width: `${data.accuracy * 100}%` }}
                      />
                    </div>
                    <div className="flex justify-between text-xs text-slate-400 mb-1">
                      <span>Reasoning</span>
                      <span>{(data.avg_reasoning * 100).toFixed(0)}%</span>
                    </div>
                    <div className="w-full bg-slate-600 rounded-full h-1.5">
                      <div
                        className="bg-accent-500 h-1.5 rounded-full"
                        style={{ width: `${data.avg_reasoning * 100}%` }}
                      />
                    </div>
                    <p className="text-xs text-slate-500 mt-2">{data.attempts} attempts</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Level History */}
            <div className="card">
              <h3 className="font-semibold text-slate-200 mb-4">Level Progression</h3>
              <div className="flex items-center gap-2">
                {(progress.level_history ?? []).map((entry: any, i: number) => (
                  <div key={i} className="flex items-center">
                    <div className="bg-slate-700 rounded-lg px-3 py-2 text-center">
                      <p className="text-xs text-slate-400">{new Date(entry.date).toLocaleDateString()}</p>
                      <p className="text-sm font-medium text-primary-400 capitalize">
                        {entry.level.replace('_', ' ')}
                      </p>
                    </div>
                    {i < progress.level_history.length - 1 && (
                      <span className="text-slate-600 mx-1">→</span>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Metrics Tab */}
        {activeTab === 'metrics' && (
          <div className="space-y-6 animate-fade-in">
            {metrics.length === 0 ? (
              <div className="card text-center py-12">
                <p className="text-slate-400">No metric snapshots yet. Complete more tasks to generate metrics.</p>
              </div>
            ) : (
              <>
                <div className="card">
                  <h3 className="font-semibold text-slate-200 mb-4">Performance Metrics Over Time</h3>
                  <ProgressChart
                    data={metrics.map((m, i) => ({
                      name: `S${i + 1}`,
                      value: m.accuracy * 100,
                    }))}
                    color="#6366f1"
                    yLabel="Accuracy %"
                  />
                </div>
                <div className="grid grid-cols-2 gap-6">
                  <div className="card">
                    <h3 className="font-semibold text-slate-200 mb-4">Precision & Recall</h3>
                    <ProgressChart
                      data={metrics.map((m, i) => ({
                        name: `S${i + 1}`,
                        value: m.f1_score * 100,
                      }))}
                      color="#f59e0b"
                      yLabel="F1 %"
                    />
                  </div>
                  <div className="card">
                    <h3 className="font-semibold text-slate-200 mb-4">Adaptive Efficiency</h3>
                    <ProgressChart
                      data={metrics.map((m, i) => ({
                        name: `S${i + 1}`,
                        value: m.adaptive_efficiency * 100,
                      }))}
                      color="#22c55e"
                      yLabel="Efficiency %"
                    />
                  </div>
                </div>
                <div className="card">
                  <h3 className="font-semibold text-slate-200 mb-4">Metric Snapshots</h3>
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b border-slate-700 text-left text-slate-400">
                          <th className="pb-2 pr-4">#</th>
                          <th className="pb-2 pr-4">Window</th>
                          <th className="pb-2 pr-4">Accuracy</th>
                          <th className="pb-2 pr-4">Precision</th>
                          <th className="pb-2 pr-4">Recall</th>
                          <th className="pb-2 pr-4">F1</th>
                          <th className="pb-2">Efficiency</th>
                        </tr>
                      </thead>
                      <tbody>
                        {metrics.map((m, i) => (
                          <tr key={i} className="border-b border-slate-800 text-slate-300">
                            <td className="py-2 pr-4">{i + 1}</td>
                            <td className="py-2 pr-4">{m.window_size}</td>
                            <td className="py-2 pr-4">{(m.accuracy * 100).toFixed(1)}%</td>
                            <td className="py-2 pr-4">{(m.precision * 100).toFixed(1)}%</td>
                            <td className="py-2 pr-4">{(m.recall * 100).toFixed(1)}%</td>
                            <td className="py-2 pr-4">{(m.f1_score * 100).toFixed(1)}%</td>
                            <td className="py-2">{(m.adaptive_efficiency * 100).toFixed(1)}%</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* Retention Tab */}
        {activeTab === 'retention' && (
          <div className="space-y-6 animate-fade-in">
            {retention.length === 0 ? (
              <div className="card text-center py-12">
                <p className="text-slate-400">No retention data yet. Practice more to build memory profiles.</p>
              </div>
            ) : (
              <>
                <div className="grid grid-cols-3 gap-4">
                  {retention.map((r) => (
                    <div key={r.domain} className="card">
                      <h4 className="font-medium text-slate-200 capitalize mb-3">
                        {r.domain.replace('_', ' ')}
                      </h4>
                      <div className="relative w-full h-32 flex items-end justify-center">
                        <div className="w-20 bg-slate-700 rounded-t-lg relative" style={{ height: '100%' }}>
                          <div
                            className={`absolute bottom-0 left-0 right-0 rounded-t-lg transition-all duration-500 ${
                              r.retention >= 0.7
                                ? 'bg-accent-500'
                                : r.retention >= 0.4
                                ? 'bg-yellow-500'
                                : 'bg-red-500'
                            }`}
                            style={{ height: `${r.retention * 100}%` }}
                          />
                          <span className="absolute inset-0 flex items-center justify-center text-lg font-bold text-white">
                            {(r.retention * 100).toFixed(0)}%
                          </span>
                        </div>
                      </div>
                      <div className="mt-3 space-y-1 text-xs text-slate-400">
                        <div className="flex justify-between">
                          <span>Days since practice:</span>
                          <span className="text-slate-300">{r.days_since_practice.toFixed(1)}</span>
                        </div>
                        <div className="flex justify-between">
                          <span>Memory stability:</span>
                          <span className="text-slate-300">{r.stability.toFixed(1)}</span>
                        </div>
                        <div className="flex justify-between">
                          <span>Review in:</span>
                          <span className="text-primary-400 font-medium">{r.optimal_review_in_days.toFixed(1)} days</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="card">
                  <h3 className="font-semibold text-slate-200 mb-2">About Retention Tracking</h3>
                  <p className="text-sm text-slate-400">
                    The system uses an exponential forgetting curve model: $R(t) = e^{'{-t/S}'}$ where R is retention,
                    t is time elapsed, and S is stability (strengthened by practice). Optimal review intervals
                    are calculated when retention drops to 85%.
                  </p>
                </div>
              </>
            )}
          </div>
        )}

        {/* System Tab */}
        {activeTab === 'system' && systemStatus && (
          <div className="space-y-6 animate-fade-in">
            <div className="card">
              <h3 className="font-semibold text-slate-200 mb-4">R-Zero System Status</h3>
              <div className="grid grid-cols-2 gap-6">
                <div>
                  <h4 className="text-sm text-slate-400 mb-3">Agent ELO Ratings</h4>
                  <div className="space-y-4">
                    <div>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="text-slate-300">Challenger Agent</span>
                        <span className="text-red-400 font-medium">{systemStatus.challenger_elo.toFixed(0)}</span>
                      </div>
                      <div className="w-full bg-slate-700 rounded-full h-3">
                        <div
                          className="bg-red-500 h-3 rounded-full"
                          style={{ width: `${Math.min((systemStatus.challenger_elo / 2000) * 100, 100)}%` }}
                        />
                      </div>
                    </div>
                    <div>
                      <div className="flex justify-between text-sm mb-1">
                        <span className="text-slate-300">Solver Agent</span>
                        <span className="text-blue-400 font-medium">{systemStatus.solver_elo.toFixed(0)}</span>
                      </div>
                      <div className="w-full bg-slate-700 rounded-full h-3">
                        <div
                          className="bg-blue-500 h-3 rounded-full"
                          style={{ width: `${Math.min((systemStatus.solver_elo / 2000) * 100, 100)}%` }}
                        />
                      </div>
                    </div>
                  </div>
                </div>

                <div>
                  <h4 className="text-sm text-slate-400 mb-3">Evolution Statistics</h4>
                  <div className="space-y-3">
                    <div className="bg-slate-700/50 rounded-lg p-3 flex justify-between">
                      <span className="text-slate-300 text-sm">Total Self-Play Matches</span>
                      <span className="text-slate-100 font-medium">{systemStatus.total_matches}</span>
                    </div>
                    <div className="bg-slate-700/50 rounded-lg p-3 flex justify-between">
                      <span className="text-slate-300 text-sm">Evolution Epoch</span>
                      <span className="text-slate-100 font-medium">{systemStatus.evolution_epoch}</span>
                    </div>
                    <div className="bg-slate-700/50 rounded-lg p-3 flex justify-between">
                      <span className="text-slate-300 text-sm">Framework Version</span>
                      <span className="text-slate-100 font-medium">{systemStatus.framework_version}</span>
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div className="card bg-slate-800/50 border border-slate-700">
              <h3 className="font-semibold text-slate-200 mb-2">How Self-Evolution Works</h3>
              <div className="text-sm text-slate-400 space-y-2">
                <p>
                  The R-Zero framework uses a dual-agent self-play paradigm. The <strong className="text-red-400">Challenger</strong> generates
                  increasingly difficult reasoning tasks, while the <strong className="text-blue-400">Solver</strong> attempts to evaluate them.
                </p>
                <p>
                  Through competitive self-play with ELO-rated tournaments, both agents evolve their capabilities.
                  A PID controller maintains optimal difficulty (targeting 60% solver success rate), ensuring the system
                  stays in the zone of productive learning.
                </p>
                <p>
                  The meta-cognitive loop orchestrates three levels: task-level (individual interactions),
                  session-level (aggregate patterns), and evolution-level (self-play + model updates).
                </p>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function SummaryCard({ label, value }: { label: string; value: string }) {
  return (
    <div className="card text-center">
      <p className="text-2xl font-bold text-slate-100">{value}</p>
      <p className="text-xs text-slate-400 mt-1">{label}</p>
    </div>
  );
}
