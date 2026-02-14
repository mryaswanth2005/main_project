const levelConfig: Record<string, { color: string; bg: string; icon: string }> = {
  novice: { color: 'text-slate-300', bg: 'bg-slate-600', icon: '🌱' },
  beginner: { color: 'text-green-300', bg: 'bg-green-800', icon: '🌿' },
  intermediate: { color: 'text-blue-300', bg: 'bg-blue-800', icon: '⚡' },
  advanced: { color: 'text-purple-300', bg: 'bg-purple-800', icon: '🔮' },
  expert: { color: 'text-yellow-300', bg: 'bg-yellow-800', icon: '👑' },
};

export default function LevelBadge({ level, size = 'sm' }: { level: string; size?: 'sm' | 'lg' }) {
  const config = levelConfig[level] || levelConfig.novice;
  const sizeClasses = size === 'lg' ? 'px-3 py-1.5 text-sm' : 'px-2 py-0.5 text-xs';

  return (
    <span className={`inline-flex items-center gap-1 rounded-full font-medium ${sizeClasses} ${config.bg} ${config.color}`}>
      <span>{config.icon}</span>
      <span className="capitalize">{level.replace('_', ' ')}</span>
    </span>
  );
}
