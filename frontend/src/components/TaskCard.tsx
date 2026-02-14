import LevelBadge from './LevelBadge';

interface TaskCardProps {
  title: string;
  domain: string;
  difficulty: number;
  reasoning_steps_expected: number;
  status?: string;
  score?: number;
  onClick?: () => void;
}

const domainIcons: Record<string, string> = {
  mathematics: '🔢',
  logic: '🧩',
  science: '🔬',
  critical_thinking: '💭',
  abstract_reasoning: '🔮',
  language: '📝',
};

export default function TaskCard({
  title,
  domain,
  difficulty,
  reasoning_steps_expected,
  status,
  score,
  onClick,
}: TaskCardProps) {
  const icon = domainIcons[domain] || '📋';
  const diffPct = difficulty * 100;
  const diffLabel = diffPct < 30 ? 'Easy' : diffPct < 60 ? 'Medium' : diffPct < 80 ? 'Hard' : 'Expert';
  const diffColor = diffPct < 30 ? 'text-green-400' : diffPct < 60 ? 'text-yellow-400' : diffPct < 80 ? 'text-orange-400' : 'text-red-400';

  return (
    <div
      onClick={onClick}
      className={`card hover:border-primary-600/50 transition-all cursor-pointer ${
        status === 'completed' ? 'opacity-75' : ''
      }`}
    >
      <div className="flex items-start gap-3">
        <span className="text-2xl">{icon}</span>
        <div className="flex-1 min-w-0">
          <h3 className="font-medium text-slate-200 truncate">{title}</h3>
          <div className="flex items-center gap-2 mt-1">
            <span className="text-xs text-slate-400 capitalize">{domain.replace('_', ' ')}</span>
            <span className="text-xs text-slate-600">•</span>
            <span className={`text-xs font-medium ${diffColor}`}>{diffLabel}</span>
            <span className="text-xs text-slate-600">•</span>
            <span className="text-xs text-slate-400">{reasoning_steps_expected} steps</span>
          </div>
        </div>

        {score !== undefined && (
          <div className="text-right flex-shrink-0">
            <p className={`text-lg font-bold ${score >= 0.7 ? 'text-accent-400' : score >= 0.4 ? 'text-yellow-400' : 'text-red-400'}`}>
              {(score * 100).toFixed(0)}%
            </p>
            <p className="text-xs text-slate-500">score</p>
          </div>
        )}

        {status && !score && (
          <span className={`text-xs px-2 py-0.5 rounded-full ${
            status === 'completed' ? 'bg-accent-800 text-accent-300' :
            status === 'in_progress' ? 'bg-yellow-800 text-yellow-300' :
            'bg-slate-700 text-slate-400'
          }`}>
            {status.replace('_', ' ')}
          </span>
        )}
      </div>

      {/* Difficulty bar */}
      <div className="mt-3">
        <div className="w-full bg-slate-700 rounded-full h-1">
          <div
            className={`h-1 rounded-full transition-all ${
              diffPct < 30 ? 'bg-green-500' : diffPct < 60 ? 'bg-yellow-500' : diffPct < 80 ? 'bg-orange-500' : 'bg-red-500'
            }`}
            style={{ width: `${diffPct}%` }}
          />
        </div>
      </div>
    </div>
  );
}
