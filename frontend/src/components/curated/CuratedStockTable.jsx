import { useId, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowUpDown,
  ArrowUp,
  ArrowDown,
  ChevronRight,
  ShieldCheck,
  Sparkles,
  CheckCircle2,
  Star,
  Loader2,
  Eye,
} from 'lucide-react';
import InfoTooltip from '../ui/InfoTooltip';
import BusinessPhaseHelpDialog from '../ui/BusinessPhaseHelpDialog';
import LynchCategoryHelpDialog from '../ui/LynchCategoryHelpDialog';
import { getBusinessPhaseStyle } from '../../utils/businessPhaseStyles';
import { getLynchCategoryStyle } from '../../utils/lynchCategoryStyles';
import CuratedBig4Cell from './CuratedBig4Cell';
import { useAuth } from '../../context/authStore';
import { useFavorites } from '../../context/favoritesStore';
import {
  formatSignedCurrency,
  formatMetricPercent,
  formatPrice,
} from '../../utils/formatters';

const TEXT_COLLATOR = new Intl.Collator(undefined, {
  numeric: true,
  sensitivity: 'base',
});

function getReturnColorClass(pct) {
  if (pct === null || pct === undefined || !Number.isFinite(pct)) return 'text-ink-muted';
  if (pct >= 15) return 'text-emerald-700 dark:text-emerald-400';
  if (pct >= 10) return 'text-ink';
  if (pct >= 0) return 'text-amber-700 dark:text-amber-400';
  return 'text-rose-600 dark:text-rose-400';
}

function getMarginColorClass(pct) {
  if (pct === null || pct === undefined || !Number.isFinite(pct)) return 'text-ink-muted';
  if (pct >= 20) return 'text-emerald-700 dark:text-emerald-400';
  if (pct >= 10) return 'text-ink';
  if (pct >= 0) return 'text-amber-700 dark:text-amber-400';
  return 'text-rose-600 dark:text-rose-400';
}

function SortIcon() {
  return (
    <span className="inline-flex items-center flex-shrink-0" aria-hidden="true">
      <ArrowUpDown className="w-3 h-3 opacity-45 sc-sort-indicator-neutral" />
      <ArrowUp className="w-3 h-3 text-brand sc-sort-indicator-asc" />
      <ArrowDown className="w-3 h-3 text-brand sc-sort-indicator-desc" />
    </span>
  );
}

// 6 compact columns designed to fit 100% inside desktop viewports with zero horizontal scroll
const COLUMNS = [
  { key: 'ticker', label: 'Company', type: 'text', align: 'left', tooltip: null, widthClass: 'w-[28%]' },
  { key: 'revenue', label: 'Big 4 (TTM & Δ)', type: 'number', align: 'left', tooltip: 'big4Ttm', widthClass: 'w-[32%]' },
  { key: 'roic_pct', label: 'ROIC / ROE', type: 'number', align: 'right', tooltip: 'returns', widthClass: 'w-[10%]' },
  { key: 'fcf_margin_pct', label: 'NI / FCF Mgn', type: 'number', align: 'right', tooltip: 'fcfMargin', widthClass: 'w-[10%]' },
  { key: 'cash_and_equivalents', label: 'Debt / Cash', type: 'number', align: 'right', tooltip: 'debtAndCash', widthClass: 'w-[12%]' },
];

function extractSortValue(company, field) {
  if (field === 'ticker') return company.ticker || '';
  if (field === 'revenue') {
    const rev = company.big4?.revenue?.latest;
    return typeof rev === 'number' && Number.isFinite(rev) ? rev : null;
  }
  if (field === 'revenue_delta_pct') {
    const dp = company.big4?.revenue?.delta_pct;
    return typeof dp === 'number' && Number.isFinite(dp) ? dp : null;
  }
  const raw = company[field];
  return typeof raw === 'number' && Number.isFinite(raw) ? raw : null;
}

export default function CuratedStockTable({
  companies = [],
  caption = 'Curated companies financial comparison',
  showBucketTag = false,
  externalSort = null,
}) {
  const navigate = useNavigate();
  const captionId = useId();
  const { isAuthenticated } = useAuth();
  const { getFavorite, toggleFavorite, pendingTickers } = useFavorites();
  const [localSortField, setLocalSortField] = useState(null);
  const [localSortDir, setLocalSortDir] = useState('ascending');
  const [announcement, setAnnouncement] = useState('');

  const handleToggleFavorite = async (company) => {
    const normalizedTicker = String(company.ticker || '').trim().toUpperCase();
    if (!normalizedTicker) return;

    const result = await toggleFavorite({
      ticker: normalizedTicker,
      name: company.name || normalizedTicker,
      industry: company.industry && company.industry !== 'Unknown' ? company.industry : '',
      last_known_price:
        typeof company.current_price === 'number' &&
        Number.isFinite(company.current_price) &&
        company.current_price > 0
          ? company.current_price
          : null,
    });

    if (result?.status === 'added') {
      setAnnouncement(`${normalizedTicker} added to Favorites.`);
    } else if (result?.status === 'removed') {
      setAnnouncement(`${normalizedTicker} removed from Favorites.`);
    }
  };

  const activeSortField = localSortField || externalSort?.field || null;
  const activeSortDir = localSortField ? localSortDir : externalSort?.dir || 'descending';

  const sortedCompanies = useMemo(() => {
    if (!activeSortField) return companies;
    const factor = activeSortDir === 'ascending' ? 1 : -1;

    return [...companies].sort((a, b) => {
      if (activeSortField === 'ticker') {
        return factor * TEXT_COLLATOR.compare(a.ticker || '', b.ticker || '');
      }
      const valA = extractSortValue(a, activeSortField);
      const valB = extractSortValue(b, activeSortField);
      if (valA === null && valB === null) {
        return TEXT_COLLATOR.compare(a.ticker || '', b.ticker || '');
      }
      if (valA === null) return 1;
      if (valB === null) return -1;
      return factor * (valA - valB);
    });
  }, [companies, activeSortField, activeSortDir]);

  const handleSort = (col) => {
    const nextDir =
      activeSortField === col.key
        ? activeSortDir === 'ascending'
          ? 'descending'
          : 'ascending'
        : col.type === 'number'
          ? 'descending'
          : 'ascending';
    setLocalSortField(col.key);
    setLocalSortDir(nextDir);
    setAnnouncement(`Sorted by ${col.label}, ${nextDir}, ${companies.length} rows.`);
  };

  if (companies.length === 0) {
    return (
      <div className="py-10 px-4 text-center text-xs text-ink-muted">
        No companies match your active filter in this group.
      </div>
    );
  }

  return (
    <div className="relative">
      <div role="status" aria-live="polite" className="visually-hidden">
        {announcement}
      </div>

      <div
        tabIndex={0}
        role="region"
        aria-labelledby={captionId}
        className="sc-curated-table-wrapper custom-scrollbar focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/40 rounded-b-xl"
      >
        <table className="sc-curated-table text-sm text-left">
          <caption id={captionId} className="visually-hidden">
            {caption}
          </caption>

          <thead className="bg-subtle/90 backdrop-blur-sm text-[11px] font-semibold text-ink-muted uppercase tracking-wider border-b border-line">
            <tr>
              {COLUMNS.map((col) => {
                const isSorted = activeSortField === col.key;
                return (
                  <th
                    key={col.key}
                    scope="col"
                    aria-sort={isSorted ? activeSortDir : undefined}
                    className={`border-b border-line whitespace-nowrap ${col.widthClass} ${
                      col.align === 'right' ? 'text-right' : 'text-left'
                    }`}
                  >
                    <div
                      className={`inline-flex items-center gap-1 w-full ${
                        col.align === 'right' ? 'justify-end' : 'justify-start'
                      }`}
                    >
                      <button
                        type="button"
                        aria-description="Sortable"
                        onClick={() => handleSort(col)}
                        className={`inline-flex items-center gap-1 min-h-[38px] px-2.5 py-2 text-[11px] font-semibold uppercase tracking-wider hover:text-ink transition-colors cursor-pointer ${
                          col.align === 'right' ? 'justify-end' : 'justify-start'
                        } ${isSorted ? 'text-brand' : 'text-ink-muted'}`}
                      >
                        <span>{col.label}</span>
                        <SortIcon />
                      </button>
                      {col.tooltip && (
                        <span className="pr-1.5 -ml-1">
                          <InfoTooltip term={col.tooltip} />
                        </span>
                      )}
                    </div>
                  </th>
                );
              })}

              <th
                scope="col"
                className="w-[8%] px-2.5 py-2.5 text-right border-b border-line whitespace-nowrap text-[11px] font-semibold uppercase tracking-wider text-ink-muted"
              >
                Report
              </th>
            </tr>
          </thead>

          <tbody className="divide-y divide-line">
            {sortedCompanies.map((company) => {
              const normalizedTicker = String(company.ticker || '').trim().toUpperCase();
              const reportUrl = `/ticker/${encodeURIComponent(company.ticker)}`;
              const isEstablished = company.stage === 'established';
              const currency = company.reporting_currency || 'USD';
              const hasDebt = typeof company.total_debt === 'number' && Number.isFinite(company.total_debt);
              const hasCash =
                typeof company.cash_and_equivalents === 'number' &&
                Number.isFinite(company.cash_and_equivalents);
              const isNetCash = hasDebt && hasCash && company.cash_and_equivalents > company.total_debt;
              const favoriteEntry = isAuthenticated ? getFavorite(normalizedTicker) : null;
              const favorited = Boolean(favoriteEntry);
              const starBusy = pendingTickers.has(normalizedTicker);
              const businessPhase = company.business_phase;
              const hasBusinessPhase = Boolean(
                businessPhase?.phase && businessPhase.phase !== 'unavailable'
              );
              const phaseStyle = getBusinessPhaseStyle(businessPhase?.phase);
              const PhaseIcon = phaseStyle.Icon;

              const lynchCategory = company.lynch_category;
              const hasLynchCategory = Boolean(
                lynchCategory?.category && lynchCategory.category !== 'unavailable'
              );
              const categoryStyle = getLynchCategoryStyle(lynchCategory?.category);
              const CategoryIcon = categoryStyle.Icon;

              return (
                <tr
                  key={`${company.bucket_id}-${company.ticker}`}
                  data-favorited={favorited ? 'true' : undefined}
                  onClick={(e) => {
                    if (e.target.closest('a, button, input, summary')) return;
                    navigate(reportUrl);
                  }}
                  className={`transition-colors cursor-pointer group align-top ${
                    favorited
                      ? 'bg-amber-500/[0.04] hover:bg-amber-500/[0.08]'
                      : 'hover:bg-subtle/60'
                  }`}
                >
                  {/* 1. Company, Favorite Toggle, Stage & Concise Overview */}
                  <th
                    scope="row"
                    className="px-3 py-3 border-b border-line"
                  >
                    <div className="flex items-start gap-2">
                      <button
                        type="button"
                        onClick={() => handleToggleFavorite(company)}
                        disabled={starBusy}
                        aria-pressed={isAuthenticated ? favorited : undefined}
                        aria-label={
                          isAuthenticated
                            ? `Favorite ${normalizedTicker}`
                            : `Favorite ${normalizedTicker} — sign in required`
                        }
                        title={
                          isAuthenticated
                            ? favorited
                              ? `Remove ${normalizedTicker} from Favorites`
                              : `Add ${normalizedTicker} to Favorites`
                            : `Sign in to add ${normalizedTicker} to Favorites`
                        }
                        className={`sc-favorite-toggle-btn inline-flex items-center justify-center flex-shrink-0 min-w-[28px] min-h-[28px] -mt-0.5 rounded-lg border transition-colors cursor-pointer disabled:opacity-60 ${
                          favorited
                            ? 'bg-amber-500/15 border-amber-500/40 text-amber-500 hover:bg-amber-500/25'
                            : 'bg-surface border-line text-ink-muted hover:text-amber-500 hover:border-amber-500/35 hover:bg-amber-500/10'
                        }`}
                      >
                        {starBusy ? (
                          <Loader2
                            className="w-3.5 h-3.5 animate-spin text-amber-500"
                            aria-hidden="true"
                          />
                        ) : (
                          <Star
                            className={`w-3.5 h-3.5 transition-colors ${
                              favorited ? 'fill-amber-400 text-amber-500' : ''
                            }`}
                            aria-hidden="true"
                          />
                        )}
                      </button>

                      <div className="min-w-0 flex-1 space-y-1.5">
                        <div className="flex flex-wrap items-center gap-1.5">
                          <Link
                            to={reportUrl}
                            className="inline-flex items-center gap-1.5 group/link focus-visible:outline-none rounded-md"
                          >
                            <span className="font-mono font-bold text-xs px-2 py-0.5 rounded-md bg-subtle border border-line text-ink group-hover:border-brand group-hover:text-brand group-focus-visible/link:ring-2 group-focus-visible/link:ring-brand transition-colors">
                              {company.ticker}
                            </span>
                            <span className="font-semibold text-sm text-ink group-hover:text-brand transition-colors leading-snug">
                              {company.name}
                            </span>
                          </Link>

                          {currency !== 'USD' && (
                            <span
                              className="font-mono text-[10px] font-semibold px-1.5 py-0.5 rounded bg-subtle border border-line text-ink-muted"
                              title={`Financial figures reported in ${currency}`}
                            >
                              {currency}
                            </span>
                          )}
                        </div>

                        {/* Maturity Badge + In Favorites Badge + Supply Chain Role + Cached Report indicator */}
                        <div className="flex flex-wrap items-center gap-1.5">
                          <span
                            title={company.stage_rationale}
                            className={`inline-flex items-center gap-1 text-[10px] font-semibold px-1.5 py-0.5 rounded-md border ${
                              isEstablished
                                ? 'bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/25'
                                : 'bg-violet-500/10 text-violet-700 dark:text-violet-300 border-violet-500/25'
                            }`}
                          >
                            {isEstablished ? (
                              <ShieldCheck className="w-3 h-3 flex-shrink-0" aria-hidden="true" />
                            ) : (
                              <Sparkles className="w-3 h-3 flex-shrink-0" aria-hidden="true" />
                            )}
                            <span>{isEstablished ? 'Established' : 'Future Potential'}</span>
                          </span>

                          {hasLynchCategory && (
                            <span className="inline-flex items-center gap-1">
                              <span
                                title={lynchCategory.explanation}
                                className={`inline-flex items-center gap-1 text-[10px] font-semibold px-1.5 py-0.5 rounded-md border ${categoryStyle.badgeClass}`}
                              >
                                <CategoryIcon className="w-3 h-3 flex-shrink-0" aria-hidden="true" />
                                <span>{lynchCategory.short_label || categoryStyle.shortLabel}</span>
                              </span>
                              <LynchCategoryHelpDialog
                                compact
                                activeCategory={lynchCategory.category}
                              />
                            </span>
                          )}

                          {hasBusinessPhase && (
                            <span className="inline-flex items-center gap-1">
                              <span
                                title={businessPhase.summary}
                                className={`inline-flex items-center gap-1 text-[10px] font-semibold px-1.5 py-0.5 rounded-md border ${phaseStyle.badgeClass}`}
                              >
                                <PhaseIcon className="w-3 h-3 flex-shrink-0" aria-hidden="true" />
                                <span>{businessPhase.short_label || phaseStyle.shortLabel}</span>
                                {businessPhase.watch_transition && (
                                  <Eye
                                    className="w-2.5 h-2.5 text-amber-600 dark:text-amber-300"
                                    aria-label="Late-Stage Watch"
                                  />
                                )}
                              </span>
                              <BusinessPhaseHelpDialog
                                compact
                                activePhase={businessPhase.phase}
                              />
                            </span>
                          )}

                          {isAuthenticated && favorited && (
                            <Link
                              to="/favorites"
                              title={
                                favoriteEntry?.margin_of_safety_price > 0
                                  ? `Already in your Favorites · Personal MOS buy price: ${formatPrice(
                                      favoriteEntry.margin_of_safety_price
                                    )}`
                                  : 'Already in your Favorites watchlist — open Favorites'
                              }
                              className="inline-flex items-center gap-1 text-[10px] font-semibold px-1.5 py-0.5 rounded-md bg-amber-500/15 text-amber-700 dark:text-amber-300 border border-amber-500/30 hover:bg-amber-500/25 transition-colors"
                            >
                              <Star
                                className="w-2.5 h-2.5 fill-amber-400 text-amber-500 flex-shrink-0"
                                aria-hidden="true"
                              />
                              <span>In Favorites</span>
                              {favoriteEntry?.margin_of_safety_price > 0 && (
                                <span className="font-mono num text-[10px] pl-1 border-l border-amber-500/30">
                                  MOS {formatPrice(favoriteEntry.margin_of_safety_price)}
                                </span>
                              )}
                            </Link>
                          )}

                          {showBucketTag && company.bucket_name && (
                            <span className="text-[10px] font-medium px-1.5 py-0.5 rounded bg-subtle text-ink-muted border border-line truncate max-w-[160px]">
                              {company.bucket_name}
                            </span>
                          )}

                          {company.has_full_report && (
                            <span
                              className="inline-flex items-center gap-0.5 text-[10px] font-medium text-emerald-700 dark:text-emerald-400"
                              title="Full 4-M equity research report already cached for instant loading"
                            >
                              <CheckCircle2 className="w-3 h-3" aria-hidden="true" />
                              <span>Cached</span>
                            </span>
                          )}
                        </div>

                        {/* Concise Company Overview */}
                        <p className="text-xs text-ink-secondary leading-snug">
                          {company.overview}
                        </p>

                        {/* Thesis Callout */}
                        {company.stage_rationale && (
                          <p className="text-[11px] text-ink-muted leading-snug italic">
                            {company.stage_rationale}
                          </p>
                        )}
                      </div>
                    </div>
                  </th>

                  {/* 2. Big 4 TTM/MRQ Numbers, Delta Change & Multi-Year Trends */}
                  <td className="px-2.5 py-3 border-b border-line">
                    <CuratedBig4Cell
                      big4={company.big4}
                      currency={currency}
                      ticker={company.ticker}
                    />
                  </td>

                  {/* 3. ROIC & ROE Paired Cell */}
                  <td className="px-2.5 py-3 border-b border-line text-right whitespace-nowrap">
                    <div className="space-y-2">
                      <div>
                        <span className="text-[10px] font-semibold uppercase tracking-wider text-ink-muted block">
                          ROIC
                        </span>
                        <span
                          className={`font-mono font-bold text-xs sm:text-sm num ${getReturnColorClass(
                            company.roic_pct
                          )}`}
                        >
                          {formatMetricPercent(company.roic_pct, 1)}
                        </span>
                        {company.roic_5y_avg_pct !== null &&
                          company.roic_5y_avg_pct !== undefined && (
                            <span className="block text-[10px] font-mono text-ink-muted num">
                              5Y {formatMetricPercent(company.roic_5y_avg_pct, 1)}
                            </span>
                          )}
                      </div>

                      <div className="pt-1.5 border-t border-line/60">
                        <span className="text-[10px] font-semibold uppercase tracking-wider text-ink-muted block">
                          ROE
                        </span>
                        <span
                          className={`font-mono font-bold text-xs sm:text-sm num ${getReturnColorClass(
                            company.roe_pct
                          )}`}
                        >
                          {formatMetricPercent(company.roe_pct, 1)}
                        </span>
                      </div>
                    </div>
                  </td>

                  {/* 4. Net Income Margin & FCF Margin Paired Cell */}
                  <td className="px-2.5 py-3 border-b border-line text-right whitespace-nowrap">
                    <div className="space-y-2">
                      <div>
                        <span className="text-[10px] font-semibold uppercase tracking-wider text-ink-muted block">
                          NI Mgn
                        </span>
                        <span
                          className={`font-mono font-bold text-xs sm:text-sm num ${getMarginColorClass(
                            company.net_income_margin_pct
                          )}`}
                        >
                          {formatMetricPercent(company.net_income_margin_pct, 1)}
                        </span>
                      </div>

                      <div className="pt-1.5 border-t border-line/60">
                        <span className="text-[10px] font-semibold uppercase tracking-wider text-ink-muted block">
                          FCF Mgn
                        </span>
                        <span
                          className={`font-mono font-bold text-xs sm:text-sm num ${getMarginColorClass(
                            company.fcf_margin_pct
                          )}`}
                        >
                          {formatMetricPercent(company.fcf_margin_pct, 1)}
                        </span>
                      </div>
                    </div>
                  </td>

                  {/* 5. Total Debt & Cash Equivalents Paired Cell */}
                  <td className="px-2.5 py-3 border-b border-line text-right whitespace-nowrap">
                    <div className="space-y-2">
                      <div>
                        <span className="text-[10px] font-semibold uppercase tracking-wider text-ink-muted block">
                          Debt
                        </span>
                        <span className="font-mono font-semibold text-xs sm:text-sm text-ink num">
                          {formatSignedCurrency(company.total_debt, currency)}
                        </span>
                      </div>

                      <div className="pt-1.5 border-t border-line/60">
                        <span className="text-[10px] font-semibold uppercase tracking-wider text-ink-muted block">
                          Cash
                        </span>
                        <span className="font-mono font-semibold text-xs sm:text-sm text-ink num">
                          {formatSignedCurrency(company.cash_and_equivalents, currency)}
                        </span>
                        {isNetCash ? (
                          <span className="inline-block text-[9px] font-semibold px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-700 dark:text-emerald-400 mt-0.5">
                            Net Cash
                          </span>
                        ) : hasDebt && hasCash && company.total_debt > company.cash_and_equivalents ? (
                          <span className="block text-[9px] font-mono text-ink-muted num mt-0.5">
                            Net {formatSignedCurrency(company.total_debt - company.cash_and_equivalents, currency)}
                          </span>
                        ) : null}
                      </div>
                    </div>
                  </td>

                  {/* 6. Open Full Report Action (Always Visible Inside Table) */}
                  <td
                    className="px-2.5 py-3 border-b border-line text-right whitespace-nowrap align-middle"
                    onClick={(e) => e.stopPropagation()}
                  >
                    <Link
                      to={reportUrl}
                      aria-label={`Open full research report for ${company.ticker}`}
                      className="inline-flex items-center justify-center gap-0.5 min-h-[32px] px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-brand-soft hover:bg-brand text-brand hover:text-white border border-brand/20 transition-colors"
                    >
                      <span>Report</span>
                      <ChevronRight className="w-3.5 h-3.5" aria-hidden="true" />
                    </Link>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}
