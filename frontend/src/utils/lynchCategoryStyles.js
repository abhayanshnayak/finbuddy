import {
  Zap,
  Shield,
  Coins,
  Activity,
  Wrench,
  Gem,
  HelpCircle,
} from 'lucide-react';

/**
 * Shared visual tokens for Peter Lynch's 6 Stock Categories (One Up on Wall Street).
 */
export function getLynchCategoryStyle(category) {
  switch (category) {
    case 'fast_grower':
      return {
        label: 'Fast Grower',
        shortLabel: 'Fast Grower',
        Icon: Zap,
        badgeClass:
          'bg-emerald-500/12 text-emerald-700 dark:text-emerald-300 border-emerald-500/30',
        dotClass: 'bg-emerald-500',
        borderClass: 'border-emerald-500/30',
      };
    case 'stalwart':
      return {
        label: 'Stalwart',
        shortLabel: 'Stalwart',
        Icon: Shield,
        badgeClass: 'bg-blue-500/12 text-blue-700 dark:text-blue-300 border-blue-500/30',
        dotClass: 'bg-blue-500',
        borderClass: 'border-blue-500/30',
      };
    case 'slow_grower':
      return {
        label: 'Slow Grower',
        shortLabel: 'Slow Grower',
        Icon: Coins,
        badgeClass: 'bg-slate-500/12 text-slate-700 dark:text-slate-300 border-slate-500/30',
        dotClass: 'bg-slate-500',
        borderClass: 'border-slate-500/30',
      };
    case 'cyclical':
      return {
        label: 'Cyclical',
        shortLabel: 'Cyclical',
        Icon: Activity,
        badgeClass: 'bg-amber-500/12 text-amber-800 dark:text-amber-300 border-amber-500/30',
        dotClass: 'bg-amber-500',
        borderClass: 'border-amber-500/30',
      };
    case 'turnaround':
      return {
        label: 'Turnaround',
        shortLabel: 'Turnaround',
        Icon: Wrench,
        badgeClass: 'bg-rose-500/12 text-rose-700 dark:text-rose-300 border-rose-500/30',
        dotClass: 'bg-rose-500',
        borderClass: 'border-rose-500/30',
      };
    case 'asset_play':
      return {
        label: 'Asset Play',
        shortLabel: 'Asset Play',
        Icon: Gem,
        badgeClass:
          'bg-violet-500/12 text-violet-700 dark:text-violet-300 border-violet-500/30',
        dotClass: 'bg-violet-500',
        borderClass: 'border-violet-500/30',
      };
    default:
      return {
        label: 'Unavailable',
        shortLabel: 'N/A',
        Icon: HelpCircle,
        badgeClass: 'bg-subtle text-ink-muted border-line',
        dotClass: 'bg-slate-400',
        borderClass: 'border-line',
      };
  }
}
