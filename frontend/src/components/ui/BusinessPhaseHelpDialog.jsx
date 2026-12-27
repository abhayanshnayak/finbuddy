import { useEffect, useId, useRef, useCallback } from 'react';
import { HelpCircle, X, Eye, BookOpen } from 'lucide-react';
import { getBusinessPhaseStyle } from '../../utils/businessPhaseStyles';

const PHASES_GUIDE = [
  {
    key: 'startup',
    step: 'Phase 1',
    name: 'Start-Up',
    lynchTake: 'Riskiest phase — wait until unit economics are proven.',
    description:
      'The company is still working out the kinks in its core business model and investing heavily ahead of profitability.',
    signals: [
      'Operating Margin < 0% or Operating Cash Flow (OCF) < $0',
      'Revenue Growth > 15% off a smaller base',
      'Often raising capital (Financing CF > $0) or diluting share count',
    ],
  },
  {
    key: 'rapid_expansion',
    step: 'Phase 2',
    name: 'Rapid Expansion',
    lynchTake: "Lynch's sweet spot — safest and most lucrative phase to invest.",
    description:
      'The concept is proven and self-funding; management is aggressively replicating it into new markets or products.',
    signals: [
      'Positive OCF and positive Operating Margin (proven unit economics)',
      'Revenue Growth ≥ 15% sustained expansion',
      'Heavy reinvestment: CapEx / D&A > 1.3×, R&D / Revenue > 10%, or Dividend Payout < 15%',
    ],
  },
  {
    key: 'mature',
    step: 'Phase 3',
    name: 'Mature (Saturation)',
    lynchTake: 'Growth slows — returns hinge on valuation, yield, and capital allocation.',
    description:
      'The company has expanded across most of its core addressable market and shifts toward cash harvesting and shareholder returns.',
    signals: [
      'Positive OCF with Revenue Growth < 12% (or decelerating)',
      'CapEx / D&A near ~1.0× (mostly maintenance spending)',
      'Returning capital via negative Financing CF, dividends, or net share buybacks',
    ],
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
 * Accessible Help Button + Native <dialog> Modal explaining Peter Lynch's 3 Business Phases
 * from One Up on Wall Street and the quantitative signals Finbuddy uses to detect them.
 */
export default function BusinessPhaseHelpDialog({
  activePhase = null,
  compact = false,
  label = '3 Phases',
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

    // Fallback light-dismiss for browsers without native `closedby="any"` (e.g., Safari)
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
        aria-label="Learn about Peter Lynch's 3 phases of a business"
        title="Explain the 3 phases of a business (Peter Lynch)"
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
                The 3 Phases of a Business
              </h1>
              <p id={descId} className="text-xs text-ink-secondary leading-relaxed">
                Peter Lynch broke a growth company&apos;s lifecycle into three phases—from unproven
                start-up to rapid expansion and eventual maturity—using cash flows, margins,
                reinvestment, and revenue velocity to spot where a business stands.
              </p>
            </div>

            <button
              type="button"
              onClick={closeModal}
              aria-label="Close 3 phases guide"
              className="p-1.5 -mr-1 -mt-1 rounded-lg text-ink-muted hover:text-ink hover:bg-subtle transition-colors cursor-pointer flex-shrink-0"
            >
              <X className="w-4 h-4" aria-hidden="true" />
            </button>
          </div>

          {/* Scrollable Body */}
          <div className="px-6 py-5 overflow-y-auto custom-scrollbar space-y-4">
            <div className="space-y-3">
              {PHASES_GUIDE.map((item) => {
                const style = getBusinessPhaseStyle(item.key);
                const Icon = style.Icon;
                const isCurrent = activePhase === item.key;

                return (
                  <div
                    key={item.key}
                    className={`rounded-xl border p-4 space-y-2.5 transition-colors ${
                      isCurrent
                        ? `bg-subtle/70 ${style.borderClass} ring-1 ring-brand/20`
                        : 'bg-subtle/35 border-line'
                    }`}
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span
                          className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-md text-xs font-bold border ${style.badgeClass}`}
                        >
                          <Icon className="w-3.5 h-3.5" aria-hidden="true" />
                          <span>
                            {item.step}: {item.name}
                          </span>
                        </span>
                        {isCurrent && (
                          <span className="px-2 py-0.5 rounded-md text-[10px] font-bold uppercase tracking-wider bg-brand text-white">
                            Current Signal
                          </span>
                        )}
                      </div>
                      <span className="text-[11px] font-semibold text-ink-secondary">
                        {item.lynchTake}
                      </span>
                    </div>

                    <p className="text-xs text-ink-secondary leading-relaxed">{item.description}</p>

                    <ul className="space-y-1 pt-0.5">
                      {item.signals.map((sig, idx) => (
                        <li
                          key={idx}
                          className="text-xs text-ink flex items-start gap-2 leading-snug"
                        >
                          <span
                            className={`w-1.5 h-1.5 rounded-full mt-1.5 flex-shrink-0 ${
                              item.key === 'startup'
                                ? 'bg-violet-500'
                                : item.key === 'rapid_expansion'
                                  ? 'bg-emerald-500'
                                  : 'bg-sky-500'
                            }`}
                            aria-hidden="true"
                          />
                          <span>{sig}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                );
              })}
            </div>

            {/* Watch / Late-Stage Transition Callout */}
            <div className="rounded-xl border border-amber-500/30 bg-amber-500/8 p-4 space-y-1.5">
              <div className="flex items-center gap-1.5 text-xs font-bold text-amber-800 dark:text-amber-300">
                <Eye className="w-3.5 h-3.5 flex-shrink-0" aria-hidden="true" />
                <span>Late-Stage Watch Badge (Expansion → Mature Warning)</span>
              </div>
              <p className="text-xs text-ink-secondary leading-relaxed">
                Lynch watched closely for early signs that a Rapid Expansion stock is saturating.
                Finbuddy flags a <strong>Late-Stage Watch</strong> badge when a Rapid Expansion
                company shows <strong>revenue deceleration</strong> vs. its multi-year CAGR or{' '}
                <strong>inventories growing faster than sales</strong>.
              </p>
            </div>
          </div>

          {/* Footer */}
          <div className="px-6 py-3.5 border-t border-line bg-subtle/30 flex items-center justify-between gap-3">
            <p className="text-[11px] text-ink-muted">
              Note: Unprofitable businesses with ≤15% revenue growth are flagged separately as{' '}
              <strong className="text-ink-secondary">Turnaround / Pressured</strong>.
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
