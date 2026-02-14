'use client';

import { useEffect, useState, useRef } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import Navbar from '@/components/Navbar';
import type { Task, Evaluation } from '@/lib/types';

interface ReasoningStep {
  step: number;
  description: string;
  logic_type: string;
}

export default function TasksPage() {
  const router = useRouter();
  const [task, setTask] = useState<Task | null>(null);
  const [evaluation, setEvaluation] = useState<Evaluation | null>(null);
  const [answer, setAnswer] = useState('');
  const [reasoningSteps, setReasoningSteps] = useState<ReasoningStep[]>([
    { step: 1, description: '', logic_type: 'deductive' },
  ]);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [domain, setDomain] = useState<string>('');
  const [showHints, setShowHints] = useState(false);
  const timerRef = useRef<number>(0);
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  useEffect(() => {
    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, []);

  async function generateTask() {
    setLoading(true);
    setEvaluation(null);
    setAnswer('');
    setReasoningSteps([{ step: 1, description: '', logic_type: 'deductive' }]);
    setShowHints(false);
    timerRef.current = 0;

    try {
      const t = await api.generateTask(domain || undefined);
      setTask(t);
      // Start timer
      intervalRef.current = setInterval(() => { timerRef.current += 1; }, 1000);
    } catch (err: any) {
      alert(err.message);
    } finally {
      setLoading(false);
    }
  }

  async function submitAnswer() {
    if (!task || !answer.trim()) return;
    setSubmitting(true);
    if (intervalRef.current) clearInterval(intervalRef.current);

    try {
      const result = await api.submitTask(
        task.id,
        answer,
        reasoningSteps.filter(s => s.description.trim()),
        timerRef.current,
      );
      setEvaluation(result);
    } catch (err: any) {
      alert(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  function addStep() {
    setReasoningSteps(prev => [
      ...prev,
      { step: prev.length + 1, description: '', logic_type: 'deductive' },
    ]);
  }

  function updateStep(index: number, field: string, value: string) {
    setReasoningSteps(prev =>
      prev.map((s, i) => (i === index ? { ...s, [field]: value } : s))
    );
  }

  function removeStep(index: number) {
    if (reasoningSteps.length <= 1) return;
    setReasoningSteps(prev => prev.filter((_, i) => i !== index).map((s, i) => ({ ...s, step: i + 1 })));
  }

  return (
    <div className="min-h-screen bg-slate-900">
      <Navbar studentName="" />

      <main className="max-w-4xl mx-auto px-4 py-8">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-bold text-slate-100">Reasoning Tasks</h1>
          <div className="flex gap-3">
            <select
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              className="input-field w-48"
            >
              <option value="">Any Domain</option>
              <option value="mathematics">Mathematics</option>
              <option value="logic">Logic</option>
              <option value="science">Science</option>
              <option value="critical_thinking">Critical Thinking</option>
              <option value="abstract_reasoning">Abstract Reasoning</option>
            </select>
            <button onClick={generateTask} disabled={loading} className="btn-primary">
              {loading ? 'Generating...' : task ? 'New Task' : 'Generate Task'}
            </button>
          </div>
        </div>

        {/* Task Display */}
        {task && !evaluation && (
          <div className="animate-fade-in space-y-6">
            <div className="card">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-lg font-semibold text-slate-200">{task.title}</h2>
                  <div className="flex gap-2 mt-1">
                    <span className="badge badge-intermediate capitalize">{task.domain.replace('_', ' ')}</span>
                    <span className="badge bg-slate-700 text-slate-300">
                      Difficulty: {(task.difficulty * 100).toFixed(0)}%
                    </span>
                    <span className="badge bg-slate-700 text-slate-300">
                      Expected steps: {task.reasoning_steps_expected}
                    </span>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-2xl font-mono text-primary-400">
                    {Math.floor(timerRef.current / 60)}:{(timerRef.current % 60).toString().padStart(2, '0')}
                  </p>
                  <p className="text-xs text-slate-500">elapsed</p>
                </div>
              </div>

              <div className="bg-slate-900 rounded-lg p-4 mb-4">
                <p className="text-slate-200 whitespace-pre-wrap">{task.problem_statement}</p>
              </div>

              {task.constraints.length > 0 && (
                <div className="mb-4">
                  <p className="text-sm font-medium text-slate-400 mb-1">Constraints:</p>
                  <ul className="list-disc list-inside text-sm text-slate-400">
                    {task.constraints.map((c, i) => <li key={i}>{c}</li>)}
                  </ul>
                </div>
              )}

              {task.hints.length > 0 && (
                <button
                  onClick={() => setShowHints(!showHints)}
                  className="text-sm text-primary-400 hover:text-primary-300"
                >
                  {showHints ? 'Hide Hints' : 'Show Hints'}
                </button>
              )}
              {showHints && (
                <ul className="list-disc list-inside text-sm text-yellow-400 mt-2">
                  {task.hints.map((h, i) => <li key={i}>{h}</li>)}
                </ul>
              )}
            </div>

            {/* Reasoning Steps */}
            <div className="card">
              <h3 className="font-semibold text-slate-200 mb-4">Your Reasoning (Step by Step)</h3>
              <div className="space-y-3">
                {reasoningSteps.map((step, i) => (
                  <div key={i} className="flex gap-3 items-start">
                    <span className="text-sm text-slate-500 mt-3 w-8">#{step.step}</span>
                    <div className="flex-1">
                      <textarea
                        value={step.description}
                        onChange={(e) => updateStep(i, 'description', e.target.value)}
                        placeholder={`Describe reasoning step ${step.step}...`}
                        className="input-field min-h-[60px] text-sm"
                        rows={2}
                      />
                    </div>
                    <select
                      value={step.logic_type}
                      onChange={(e) => updateStep(i, 'logic_type', e.target.value)}
                      className="input-field w-36 text-sm mt-0"
                    >
                      <option value="deductive">Deductive</option>
                      <option value="inductive">Inductive</option>
                      <option value="abductive">Abductive</option>
                      <option value="analogical">Analogical</option>
                    </select>
                    {reasoningSteps.length > 1 && (
                      <button
                        onClick={() => removeStep(i)}
                        className="text-red-400 hover:text-red-300 mt-3 text-sm"
                      >
                        ✕
                      </button>
                    )}
                  </div>
                ))}
              </div>
              <button onClick={addStep} className="btn-secondary text-sm mt-3">
                + Add Step
              </button>
            </div>

            {/* Final Answer */}
            <div className="card">
              <h3 className="font-semibold text-slate-200 mb-3">Your Answer</h3>
              <textarea
                value={answer}
                onChange={(e) => setAnswer(e.target.value)}
                placeholder="Enter your final answer..."
                className="input-field min-h-[80px]"
                rows={3}
              />
              <button
                onClick={submitAnswer}
                disabled={submitting || !answer.trim()}
                className="btn-primary w-full mt-4"
              >
                {submitting ? 'Evaluating...' : 'Submit for Evaluation'}
              </button>
            </div>
          </div>
        )}

        {/* Evaluation Results */}
        {evaluation && (
          <div className="animate-fade-in space-y-6">
            <div className={`card border-2 ${evaluation.is_correct ? 'border-accent-600' : 'border-yellow-600'}`}>
              <div className="flex items-center gap-3 mb-4">
                <span className="text-4xl">{evaluation.is_correct ? '✅' : '🔄'}</span>
                <div>
                  <h2 className="text-xl font-bold text-slate-200">
                    {evaluation.is_correct ? 'Correct!' : 'Keep Improving'}
                  </h2>
                  <p className="text-slate-400">{evaluation.feedback.summary}</p>
                </div>
                <div className="ml-auto text-right">
                  <p className="text-3xl font-bold text-primary-400">
                    {(evaluation.overall_score * 100).toFixed(0)}%
                  </p>
                  <p className="text-xs text-slate-500">Overall Score</p>
                </div>
              </div>

              {evaluation.level_change === 'promoted' && (
                <div className="bg-accent-900/30 border border-accent-700 rounded-lg p-3 mb-4 text-center">
                  <p className="text-accent-300 font-medium">🎉 Level Up! You&apos;ve been promoted!</p>
                </div>
              )}

              {/* Score Breakdown */}
              <div className="grid grid-cols-5 gap-3 mb-6">
                <ScoreBar label="Correct" score={evaluation.correctness_score} />
                <ScoreBar label="Depth" score={evaluation.reasoning_depth_score} />
                <ScoreBar label="Quality" score={evaluation.reasoning_quality_score} />
                <ScoreBar label="Creative" score={evaluation.creativity_score} />
                <ScoreBar label="Efficient" score={evaluation.efficiency_score} />
              </div>

              {/* Feedback Sections */}
              {evaluation.feedback.strengths.length > 0 && (
                <div className="mb-4">
                  <h4 className="text-sm font-medium text-accent-400 mb-1">💪 Strengths</h4>
                  <ul className="text-sm text-slate-300 space-y-1">
                    {evaluation.feedback.strengths.map((s, i) => <li key={i}>• {s}</li>)}
                  </ul>
                </div>
              )}
              {evaluation.feedback.weaknesses.length > 0 && (
                <div className="mb-4">
                  <h4 className="text-sm font-medium text-yellow-400 mb-1">🔧 Areas to Improve</h4>
                  <ul className="text-sm text-slate-300 space-y-1">
                    {evaluation.feedback.weaknesses.map((s, i) => <li key={i}>• {s}</li>)}
                  </ul>
                </div>
              )}
              {evaluation.feedback.next_steps.length > 0 && (
                <div className="mb-4">
                  <h4 className="text-sm font-medium text-primary-400 mb-1">🎯 Next Steps</h4>
                  <ul className="text-sm text-slate-300 space-y-1">
                    {evaluation.feedback.next_steps.map((s, i) => <li key={i}>• {s}</li>)}
                  </ul>
                </div>
              )}
            </div>

            <button onClick={generateTask} className="btn-primary w-full">
              Next Challenge →
            </button>
          </div>
        )}

        {/* Empty State */}
        {!task && !loading && (
          <div className="card text-center py-16">
            <span className="text-6xl mb-4 block">🧠</span>
            <h2 className="text-xl font-bold text-slate-200 mb-2">Ready to Reason?</h2>
            <p className="text-slate-400 mb-6 max-w-md mx-auto">
              Generate an AI-crafted reasoning challenge. The system adapts to your level
              and targets your growth areas.
            </p>
            <button onClick={generateTask} className="btn-primary text-lg px-8 py-3">
              Generate Your First Task
            </button>
          </div>
        )}
      </main>
    </div>
  );
}

function ScoreBar({ label, score }: { label: string; score: number }) {
  const pct = score * 100;
  const color = pct >= 70 ? 'bg-accent-500' : pct >= 40 ? 'bg-yellow-500' : 'bg-red-500';
  return (
    <div className="text-center">
      <div className="h-24 bg-slate-700 rounded-lg relative overflow-hidden">
        <div
          className={`absolute bottom-0 left-0 right-0 ${color} transition-all duration-500 rounded-lg`}
          style={{ height: `${pct}%` }}
        />
        <span className="absolute inset-0 flex items-center justify-center text-sm font-bold text-white">
          {pct.toFixed(0)}%
        </span>
      </div>
      <p className="text-xs text-slate-400 mt-1">{label}</p>
    </div>
  );
}
