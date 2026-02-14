interface ReasoningStep {
  step: number;
  description: string;
  logic_type: string;
  confidence?: number;
}

const logicColors: Record<string, string> = {
  deductive: 'border-blue-500 bg-blue-500/10',
  inductive: 'border-green-500 bg-green-500/10',
  abductive: 'border-purple-500 bg-purple-500/10',
  analogical: 'border-yellow-500 bg-yellow-500/10',
};

const logicIcons: Record<string, string> = {
  deductive: '⟹',
  inductive: '↗',
  abductive: '💡',
  analogical: '≈',
};

export default function ReasoningTrace({ steps }: { steps: ReasoningStep[] }) {
  if (!steps || steps.length === 0) {
    return <p className="text-sm text-slate-500">No reasoning steps recorded.</p>;
  }

  return (
    <div className="relative">
      {/* Vertical connector line */}
      <div className="absolute left-5 top-3 bottom-3 w-0.5 bg-slate-700" />

      <div className="space-y-3">
        {steps.map((step, i) => {
          const colorClass = logicColors[step.logic_type] || logicColors.deductive;
          const icon = logicIcons[step.logic_type] || '→';

          return (
            <div key={i} className="flex gap-3 relative">
              {/* Step marker */}
              <div className="w-10 h-10 rounded-full bg-slate-800 border-2 border-slate-600 flex items-center justify-center text-xs font-bold text-slate-300 z-10 flex-shrink-0">
                {step.step}
              </div>

              {/* Step content */}
              <div className={`flex-1 rounded-lg border-l-4 p-3 ${colorClass}`}>
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-sm">{icon}</span>
                  <span className="text-xs font-medium text-slate-400 capitalize">
                    {step.logic_type} reasoning
                  </span>
                  {step.confidence !== undefined && (
                    <span className="ml-auto text-xs text-slate-500">
                      {(step.confidence * 100).toFixed(0)}% confidence
                    </span>
                  )}
                </div>
                <p className="text-sm text-slate-200">{step.description}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
