import {
  Activity,
  Brain,
  ChartNoAxesCombined,
  ClipboardCheck,
  FlaskConical,
  Lightbulb,
} from "lucide-react";

import SuggestedPrompt from "./SuggestedPrompt";

interface SuggestedPromptGridProps {
  onPromptSelect?: (prompt: string) => void;
}

export default function SuggestedPromptGrid({ onPromptSelect }: SuggestedPromptGridProps) {
  const prompts = [
    {
      icon: ChartNoAxesCombined,
      title: "Overall Performance",
      description: "How am I doing overall?",
    },
    {
      icon: ClipboardCheck,
      title: "Weakest Topics",
      description: "What are my weakest topics?",
    },
    {
      icon: Lightbulb,
      title: "Revision Priority",
      description: "What should I revise next based on my performance?",
    },
    {
      icon: Activity,
      title: "Physics Performance",
      description: "How has my Physics performance been?",
    },
    {
      icon: Brain,
      title: "Explain a Concept",
      description: "Teach me DNA replication in simple words with an easy example.",
    },
    {
      icon: FlaskConical,
      title: "Solve a Question",
      description: "Explain an MDCAT Chemistry concept step-by-step.",
    },
  ];

  return (
    <section>
      {/* Heading */}

      <div className="mb-6">
        <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Suggested Prompts</h2>

        <p className="mt-2 text-slate-500 dark:text-slate-400">
          Not sure what to ask? Start with one of these.
        </p>
      </div>

      {/* Grid */}

      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        {prompts.map((prompt) => (
          <div key={prompt.title} className="group relative">
            {/* Decorative Icon */}

            <div className="pointer-events-none absolute right-5 top-5 flex h-10 w-10 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 transition-all duration-300 group-hover:scale-110 dark:bg-blue-500/10 dark:text-blue-300">
              <prompt.icon size={18} />
            </div>

            <SuggestedPrompt
              title={prompt.title}
              description={prompt.description}
              onClick={() => onPromptSelect?.(prompt.description)}
            />
          </div>
        ))}
      </div>
    </section>
  );
}
