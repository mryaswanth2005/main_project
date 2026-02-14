'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { api } from '@/lib/api';
import Navbar from '@/components/Navbar';
import type { DiagnosticQuestion } from '@/lib/types';

interface DiagnosticAnswer {
  question_id: string;
  answer: string;
  reasoning: string;
  time_spent: number;
}

interface DiagnosticResult {
  estimated_level: string;
  cognitive_profile: Record<string, number>;
  domain_scores: Record<string, number>;
  overall_ability: number;
  recommendations: string[];
}

export default function DiagnosticPage() {
  const router = useRouter();
  const [questions, setQuestions] = useState<DiagnosticQuestion[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answers, setAnswers] = useState<DiagnosticAnswer[]>([]);
  const [currentAnswer, setCurrentAnswer] = useState('');
  const [currentReasoning, setCurrentReasoning] = useState('');
  const [timer, setTimer] = useState(0);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<DiagnosticResult | null>(null);

  useEffect(() => {
    loadQuestions();
  }, []);

  useEffect(() => {
    if (questions.length > 0 && !result) {
      const interval = setInterval(() => setTimer((t) => t + 1), 1000);
      return () => clearInterval(interval);
    }
  }, [currentIndex, questions.length, result]);

  async function loadQuestions() {
    try {
      const data = await api.getDiagnosticQuestions();
      setQuestions(data.questions || data);
    } catch (err: any) {
      alert(err.message);
    } finally {
      setLoading(false);
    }
  }

  function nextQuestion() {
    if (!currentAnswer.trim()) return;

    const newAnswer: DiagnosticAnswer = {
      question_id: String(questions[currentIndex].question_id),
      answer: currentAnswer,
      reasoning: currentReasoning,
      time_spent: timer,
    };

    const updatedAnswers = [...answers, newAnswer];
    setAnswers(updatedAnswers);
    setCurrentAnswer('');
    setCurrentReasoning('');
    setTimer(0);

    if (currentIndex < questions.length - 1) {
      setCurrentIndex((i) => i + 1);
    } else {
      submitDiagnostic(updatedAnswers);
    }
  }

  async function submitDiagnostic(allAnswers: DiagnosticAnswer[]) {
    setSubmitting(true);
    try {
      const totalTime = allAnswers.reduce((sum, a) => sum + a.time_spent, 0);
      const res = await api.submitDiagnostic(allAnswers, totalTime);
      setResult(res);
    } catch (err: any) {
      alert(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center">
        <div className="text-slate-400 text-lg">Loading diagnostic questions...</div>
      </div>
    );
  }

  if (result) {
    return (
      <div className="min-h-screen bg-slate-900">
        <Navbar studentName="" />
        <main className="max-w-3xl mx-auto px-4 py-8">
          <div className="card text-center mb-8">
            <span className="text-6xl block mb-4">🎯</span>
            <h1 className="text-2xl font-bold text-slate-100 mb-2">Diagnostic Complete!</h1>
            <p className="text-slate-400">Your cognitive profile has been established.</p>
          </div>

          <div className="card mb-6">
            <div className="flex items-center justify-between mb-6">
              <div>
                <h2 className="text-lg font-semibold text-slate-200">Your Level</h2>
                <p className="text-primary-400 text-2xl font-bold capitalize mt-1">
                  {(result.estimated_level ?? 'pending').replace('_', ' ')}
                </p>
              </div>
              <div className="text-right">
                <p className="text-sm text-slate-400">Overall Ability</p>
                <p className="text-3xl font-bold text-accent-400">{((result.overall_ability ?? 0) * 100).toFixed(0)}%</p>
              </div>
            </div>
          </div>

          {/* Domain Scores */}
          <div className="card mb-6">
            <h3 className="font-semibold text-slate-200 mb-4">Domain Performance</h3>
            <div className="space-y-3">
              {Object.entries(result.domain_scores ?? {}).map(([domain, score]) => (
                <div key={domain}>
                  <div className="flex justify-between text-sm mb-1">
                    <span className="text-slate-300 capitalize">{domain.replace('_', ' ')}</span>
                    <span className="text-slate-400">{(score * 100).toFixed(0)}%</span>
                  </div>
                  <div className="w-full bg-slate-700 rounded-full h-2">
                    <div
                      className="bg-primary-500 h-2 rounded-full transition-all duration-700"
                      style={{ width: `${score * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Cognitive Profile */}
          <div className="card mb-6">
            <h3 className="font-semibold text-slate-200 mb-4">Cognitive Profile</h3>
            <div className="grid grid-cols-2 gap-4">
              {Object.entries(result.cognitive_profile ?? {}).map(([trait, score]) => (
                <div key={trait} className="bg-slate-700/50 rounded-lg p-3">
                  <p className="text-xs text-slate-400 capitalize mb-1">{trait.replace('_', ' ')}</p>
                  <div className="flex items-center gap-2">
                    <div className="flex-1 bg-slate-600 rounded-full h-2">
                      <div
                        className="bg-accent-500 h-2 rounded-full"
                        style={{ width: `${score * 100}%` }}
                      />
                    </div>
                    <span className="text-sm font-medium text-slate-300">{(score * 100).toFixed(0)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Recommendations */}
          {result.recommendations.length > 0 && (
            <div className="card mb-6">
              <h3 className="font-semibold text-slate-200 mb-3">Recommendations</h3>
              <ul className="space-y-2">
                {result.recommendations.map((rec, i) => (
                  <li key={i} className="flex gap-2 text-sm text-slate-300">
                    <span className="text-primary-400">→</span>
                    <span>{rec}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <button onClick={() => router.push('/dashboard')} className="btn-primary w-full text-lg py-3">
            Go to Dashboard →
          </button>
        </main>
      </div>
    );
  }

  const question = questions[currentIndex];
  const progress = ((currentIndex) / questions.length) * 100;

  return (
    <div className="min-h-screen bg-slate-900">
      <Navbar studentName="" />

      <main className="max-w-3xl mx-auto px-4 py-8">
        {/* Progress Bar */}
        <div className="mb-6">
          <div className="flex justify-between text-sm text-slate-400 mb-2">
            <span>Question {currentIndex + 1} of {questions.length}</span>
            <span>{Math.floor(timer / 60)}:{(timer % 60).toString().padStart(2, '0')}</span>
          </div>
          <div className="w-full bg-slate-700 rounded-full h-2">
            <div
              className="bg-primary-500 h-2 rounded-full transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>

        {/* Question Card */}
        <div className="card mb-6 animate-fade-in">
          <div className="flex gap-2 mb-4">
            <span className="badge badge-intermediate capitalize">{question.domain.replace('_', ' ')}</span>
            <span className="badge bg-slate-700 text-slate-300 capitalize">{question.difficulty}</span>
          </div>

          <h2 className="text-lg font-semibold text-slate-100 mb-6">{question.problem_statement}</h2>

          <div className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">Your Answer</label>
              <textarea
                value={currentAnswer}
                onChange={(e) => setCurrentAnswer(e.target.value)}
                placeholder="Enter your answer..."
                className="input-field min-h-[80px]"
                rows={3}
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Your Reasoning <span className="text-slate-500">(optional but recommended)</span>
              </label>
              <textarea
                value={currentReasoning}
                onChange={(e) => setCurrentReasoning(e.target.value)}
                placeholder="Explain how you arrived at your answer..."
                className="input-field min-h-[60px]"
                rows={2}
              />
            </div>
          </div>
        </div>

        <button
          onClick={nextQuestion}
          disabled={!currentAnswer.trim() || submitting}
          className="btn-primary w-full text-lg py-3"
        >
          {submitting
            ? 'Analyzing Results...'
            : currentIndex < questions.length - 1
            ? 'Next Question →'
            : 'Submit Diagnostic'}
        </button>

        {/* Question Dots */}
        <div className="flex justify-center gap-2 mt-6">
          {questions.map((_, i) => (
            <div
              key={i}
              className={`w-2.5 h-2.5 rounded-full transition-colors ${
                i < currentIndex
                  ? 'bg-accent-500'
                  : i === currentIndex
                  ? 'bg-primary-500'
                  : 'bg-slate-700'
              }`}
            />
          ))}
        </div>
      </main>
    </div>
  );
}
