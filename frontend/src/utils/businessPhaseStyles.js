import {
  HelpCircle,
  Rocket,
  TrendingUp,
  Building2,
  AlertTriangle,
} from 'lucide-react';

/**
 * Shared visual tokens for Peter Lynch's 3 Business Phases (+ Turnaround / Unavailable fallbacks).
 */
export function getBusinessPhaseStyle(phase) {
  switch (phase) {
    case 'startup':
      return {
        label: 'Start-Up',
        shortLabel: 'Start-Up',
        Icon: Rocket,
        badgeClass:
          'bg-violet-500/12 text-violet-700 dark:text-violet-300 border-violet-500/30',
        accentClass: 'text-violet-600 dark:text-violet-400',
        borderClass: 'border-violet-500/30',
      };
    case 'rapid_expansion':
      return {
        label: 'Rapid Expansion',
        shortLabel: 'Expansion',
        Icon: TrendingUp,
        badgeClass:
          'bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border-emerald-500/30',
        accentClass: 'text-emerald-600 dark:text-emerald-400',
        borderClass: 'border-emerald-500/30',
      };
    case 'mature':
      return {
        label: 'Mature',
        shortLabel: 'Mature',
        Icon: Building2,
        badgeClass: 'bg-sky-500/12 text-sky-700 dark:text-sky-300 border-sky-500/30',
        accentClass: 'text-sky-600 dark:text-sky-400',
        borderClass: 'border-sky-500/30',
      };
    case 'turnaround':
      return {
        label: 'Turnaround / Pressured',
        shortLabel: 'Turnaround',
        Icon: AlertTriangle,
        badgeClass:
          'bg-amber-500/12 text-amber-700 dark:text-amber-300 border-amber-500/30',
        accentClass: 'text-amber-600 dark:text-amber-400',
        borderClass: 'border-amber-500/30',
      };
    default:
      return {
        label: 'Unavailable',
        shortLabel: 'N/A',
        Icon: HelpCircle,
        badgeClass: 'bg-subtle text-ink-muted border-line',
        accentClass: 'text-ink-muted',
        borderClass: 'border-line',
      };
  }
}
