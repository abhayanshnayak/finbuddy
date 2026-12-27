import { useEffect, useId, useRef, useCallback } from 'react';
import { HelpCircle, X, BookOpen } from 'lucide-react';
import { getLynchCategoryStyle } from '../../utils/lynchCategoryStyles';

const CATEGORIES_GUIDE = [
  {
    key: 'fast_grower',
    name: 'Fast Grower',
    phaseLink: 'Phase 2 · Rapid Expansion',
    growthBand: '~20%+ growth',
    description:
      'Small to scaling enterprises compounding earnings rapidly (often in slow-growth industries). Primary hunting ground for "tenbaggers."',
    playbook: 'Check expansion runway, balance-sheet debt, and PEG; watch closely for deceleration.',
  },
  {
    key: 'stalwart',
    name: 'Stalwart',
    phaseLink: 'Phase 3 · Early / Strong Mature',
    growthBand: '~10–12% growth',
    description:
      'Large, established leaders with durable profitability and recession resilience (e.g., Coca-Cola, P&G, Apple).',
    playbook: 'Buy at reasonable P/E on pullbacks; Lynch typically aimed for 30–50% gains and rotated.',
  },
  {
    key: 'slow_grower',
    name: 'Slow Grower',
    phaseLink: 'Phase 3 · Late / Saturated Mature',
    growthBand: '~2–4% growth',
    description:
      'Large, aging incumbents with limited organic expansion left, held mainly for generous, reliable dividends.',
    playbook: 'Focus on dividend yield and payout ratio safety; avoid paying high multiples.',
  },
  {
    key: 'cyclical',
    name: 'Cyclical',
    phaseLink: 'Moves with economic cycles',
    growthBand: 'Boom-bust swings',
    description:
      'Autos, airlines, energy, metals, chemicals, and industrial firms whose sales and profits rise and fall with macro cycles.',
    playbook: 'Timing is everything—a low P/E often marks a cycle peak, not a bargain. Watch inventories.',
  },
  {
    key: 'turnaround',
    name: 'Turnaround',
    phaseLink: 'Off the growth curve / Recovery',
    growthBand: 'Depressed / Negative',
    description:
      'Battered companies experiencing losses or severe earnings drops attempting an operational or balance-sheet recovery.',
    playbook: 'Check cash vs. debt survival runway first, then look for tangible operational inflection.',
  },
  {
    key: 'asset_play',
    name: 'Asset Play',
    phaseLink: 'Typically Mature / Discounted',
    growthBand: 'Asset-driven value',
    description:
      'Companies sitting on overlooked balance-sheet value (net cash, real estate, patents, book equity) exceeding market cap.',
    playbook: 'Verify tangible asset backing (low P/B or high net cash) and ensure debt will not erode it.',
  },
];

let supportsDisplayTransition;
function canTransitionDisplay() {
  if (supportsDisplayTransition !== undefined) return supportsDisplayTransition;
  if (!window.CSS?.supports?.('transition-behavior', 'allow-discrete') || !document.body) {
    return false;
  }
  const probe = document.createElement('div');
  probe.style.cssText = 'transition: display 1s allow-discrete !important; display: block;';
  document.body.appendChild(probe);
  getComputedStyle(probe).display;
  probe.style.display = 'none';
  supportsDisplayTransition = getComputedStyle(probe).display === 'block';
  probe.remove();
  return supportsDisplayTransition;
}

function supportsTopLayerExit() {
  return Boolean(window.CSS?.supports?.('overlay', 'auto') && canTransitionDisplay());
}

async function closeTopLayerDialog(dialog) {
  if (!dialog || !dialog.open) return;
  if (!supportsTopLayerExit()) {
    dialog.setAttribute('data-closing', '');
    const animations = dialog.getAnimations({ subtree: true });
    if (animations.length > 0) {
      await Promise.race([
        Promise.allSettled(animations.map((a) => a.finished)),
        new Promise((resolve) => setTimeout(resolve, 350)),
      ]);
    }
    if (!dialog.hasAttribute('data-closing')) return;
    dialog.removeAttribute('data-closing');
  }
  if (dialog.open) {
    dialog.close();
  }
}

/**
 * Accessible Help Button + Native <dialog> Modal explaining Peter Lynch's 6 Stock Categories
 * and how they tie into the 3 Business Phases.
 */
export default function LynchCategoryHelpDialog({
  activeCategory = null,
  compact = false,
  label = '6 Categories',
  className = '',
}) {
  const dialogRef = useRef(null);
  const titleId = useId();
  const descId = useId();

  const openModal = useCallback((e) => {
    e.stopPropagation();
    const dialog = dialogRef.current;
    if (!dialog || dialog.open) return;
    dialog.removeAttribute('data-closing');
    dialog.showModal();
  }, []);

  const closeModal = useCallback((e) => {
    e?.stopPropagation?.();
    const dialog = dialogRef.current;
    if (!dialog || !dialog.open) return;
    closeTopLayerDialog(dialog);
  }, []);

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return undefined;

    const onClose = () => {
      dialog.returnValue = '';
      dialog.removeAttribute('data-closing');
    };

    const onCancel = (event) => {
      if (!supportsTopLayerExit()) {
        event.preventDefault();
        closeTopLayerDialog(dialog);
      }
    };

    dialog.addEventListener('close', onClose);
    dialog.addEventListener('cancel', onCancel);

    // Pointer-bounds light-dismiss fallback when `closedby="any"` is unsupported (e.g., Safari)
    let cleanupLightDismiss;
    if (!('closedBy' in HTMLDialogElement.prototype)) {
      const isOutside = (e) => {
        const rect = dialog.getBoundingClientRect();
        return (
          e.clientX < rect.left ||
          e.clientX > rect.right ||
          e.clientY < rect.top ||
          e.clientY > rect.bottom
        );
      };
      let pressedOutside = false;
      const onPointerDown = (e) => {
        pressedOutside = isOutside(e);
      };
      const onPointerUp = (e) => {
        if (pressedOutside && isOutside(e)) {
          closeTopLayerDialog(dialog);
        }
        pressedOutside = false;
      };
      dialog.addEventListener('pointerdown', onPointerDown);
      dialog.addEventListener('pointerup', onPointerUp);
      cleanupLightDismiss = () => {
        dialog.removeEventListener('pointerdown', onPointerDown);
        dialog.removeEventListener('pointerup', onPointerUp);
      };
    }

    return () => {
      dialog.removeEventListener('close', onClose);
      dialog.removeEventListener('cancel', onCancel);
      cleanupLightDismiss?.();
    };
  }, []);

  return (
    <span
      className={`inline-flex items-center align-middle no-print ${className}`}
      onClick={(e) => e.stopPropagation()}
    >
      <button
        type="button"
        onClick={openModal}
        aria-label="Learn about Peter Lynch's 6 stock categories"
        title="Explain Peter Lynch's 6 stock categories"
        className={
          compact
            ? 'inline-flex items-center justify-center w-4 h-4 rounded-full text-ink-muted hover:text-brand hover:bg-subtle transition-colors cursor-pointer'
            : 'inline-flex items-center gap-1 px-2 py-0.5 rounded-md text-[11px] font-semibold text-ink-muted hover:text-brand bg-subtle/80 hover:bg-brand-soft border border-line hover:border-brand/30 transition-colors cursor-pointer'
        }
      >
        <HelpCircle className={compact ? 'w-3.5 h-3.5' : 'w-3 h-3'} aria-hidden="true" />
        {!compact && <span>{label}</span>}
      </button>

      <dialog
        ref={dialogRef}
        closedby="any"
        aria-labelledby={titleId}
        aria-describedby={descId}
        className="sc-dialog w-[calc(100%-2rem)] max-w-2xl max-h-[88dvh] rounded-2xl bg-surface text-ink border border-line-strong shadow-2xl p-0 overflow-hidden text-left whitespace-normal normal-case tracking-normal font-normal no-print"
      >
        <div className="flex flex-col max-h-[88dvh]">
          {/* Header */}
          <div className="px-6 py-4 border-b border-line flex items-start justify-between gap-4 bg-subtle/40">
            <div className="space-y-1">
              <div className="inline-flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-brand">
                <BookOpen className="w-3.5 h-3.5" aria-hidden="true" />
                <span>Peter Lynch · One Up on Wall Street</span>
              </div>
              <h1 id={titleId} className="text-lg font-bold tracking-tight text-ink">
                The 6 Stock Categories
              </h1>
              <p id={descId} className="text-xs text-ink-secondary leading-relaxed">
                While the <strong>3 Business Phases</strong> show where a company sits on its
                operational timeline, Lynch&apos;s <strong>6 Categories</strong> define the
                investing playbook—how to value it, what returns to expect, and what risks to watch.
              </p>
            </div>

            <button
              type="button"
              onClick={closeModal}
              aria-label="Close 6 categories guide"
              className="p-1.5 -mr-1 -mt-1 rounded-lg text-ink-muted hover:text-ink hover:bg-subtle transition-colors cursor-pointer flex-shrink-0"
            >
              <X className="w-4 h-4" aria-hidden="true" />
            </button>
          </div>

          {/* Scrollable Body */}
          <div className="px-6 py-5 overflow-y-auto custom-scrollbar">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {CATEGORIES_GUIDE.map((item) => {
                const style = getLynchCategoryStyle(item.key);
                const Icon = style.Icon;
                const isCurrent = activeCategory === item.key;

                return (
                  <div
                    key={item.key}
                    className={`rounded-xl border p-3.5 space-y-2 flex flex-col justify-between ${
                      isCurrent
                        ? `bg-subtle/75 ${style.borderClass} ring-1 ring-brand/25`
                        : 'bg-subtle/35 border-line'
                    }`}
                  >
                    <div className="space-y-2">
                      <div className="flex flex-wrap items-center justify-between gap-1.5">
                        <span
                          className={`inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-xs font-bold border ${style.badgeClass}`}
                        >
                          <Icon className="w-3.5 h-3.5" aria-hidden="true" />
                          <span>{item.name}</span>
                        </span>
                        {isCurrent ? (
                          <span className="px-1.5 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider bg-brand text-white">
                            Current
                          </span>
                        ) : (
                          <span className="text-[10px] font-mono font-semibold text-ink-muted">
                            {item.growthBand}
                          </span>
                        )}
                      </div>

                      <p className="text-[11px] font-medium text-brand">{item.phaseLink}</p>
                      <p className="text-xs text-ink-secondary leading-relaxed">
                        {item.description}
                      </p>
                    </div>

                    <p className="text-[11px] text-ink pt-2 border-t border-line/70 leading-snug">
                      <strong className="text-ink-muted">Playbook:</strong> {item.playbook}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Footer */}
          <div className="px-6 py-3.5 border-t border-line bg-subtle/30 flex items-center justify-between gap-3">
            <p className="text-[11px] text-ink-muted">
              Companies evolve across categories over time (typically Fast Grower → Stalwart → Slow
              Grower, or Turnaround if they stumble).
            </p>
            <button
              type="button"
              autoFocus
              onClick={closeModal}
              className="px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-brand hover:bg-brand/90 text-white transition-colors cursor-pointer flex-shrink-0"
            >
              Got it
            </button>
          </div>
        </div>
      </dialog>
    </span>
  );
}
