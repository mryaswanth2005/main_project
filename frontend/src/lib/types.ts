/* API Client & Type Definitions */

export interface Student {
  id: string;
  username: string;
  email: string;
  full_name: string | null;
  current_level: Level;
  level_score: number;
  reasoning_depth_avg: number;
  total_tasks_completed: number;
  total_study_time_minutes: number;
  cognitive_profile: CognitiveProfile;
  difficulty_comfort_zone: number;
  learning_velocity: number;
  diagnostic_completed: boolean;
  created_at: string;
  last_active: string;
}

export type Level = 'beginner' | 'elementary' | 'intermediate' | 'advanced' | 'expert';

export interface CognitiveProfile {
  logical: number;
  spatial: number;
  verbal: number;
  abstract: number;
  analytical: number;
  creative: number;
}

export interface Task {
  id: string;
  domain: string;
  difficulty: number;
  title: string;
  problem_statement: string;
  constraints: string[];
  hints: string[];
  reasoning_steps_expected: number;
  target_cognitive_skills: string[];
  created_at: string;
}

export interface Evaluation {
  attempt_id: string;
  is_correct: boolean;
  correctness_score: number;
  reasoning_depth_score: number;
  reasoning_quality_score: number;
  creativity_score: number;
  efficiency_score: number;
  overall_score: number;
  feedback: Feedback;
  level_change: string | null;
}

export interface Feedback {
  summary: string;
  overall_score: number;
  strengths: string[];
  weaknesses: string[];
  growth_areas: string[];
  next_steps: string[];
  reasoning_type_analysis: Record<string, number>;
}

export interface DiagnosticQuestion {
  question_id: number;
  domain: string;
  difficulty: number;
  problem_statement: string;
  options: string[] | null;
  requires_reasoning: boolean;
}

export interface ProgressAnalytics {
  accuracy_over_time: { date: string; accuracy: number; avg_reasoning?: number }[];
  reasoning_depth_over_time: { date: string; value: number }[];
  time_to_solution_trend: { date: string; value: number }[];
  knowledge_retention_rate: number;
  level_progression: { date: string; accuracy: number }[];
  level_history: { date: string; level: string }[];
  current_streak: number;
  total_reasoning_steps: number;
  total_tasks_attempted: number;
  overall_accuracy: number;
  average_reasoning_score: number;
  improvement_rate: number;
  domain_performance: Record<string, any>;
}

export interface MetricSnapshot {
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  avg_reasoning_depth: number;
  avg_time_to_solution: number;
  knowledge_retention_rate: number;
  adaptive_efficiency: number;
  tasks_completed: number;
  current_level: Level;
  level_score: number;
  window_size: number;
}
