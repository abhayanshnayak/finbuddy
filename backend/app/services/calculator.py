import statistics
from typing import Dict, Any, List, Optional

class FinancialCalculator:
    def __init__(self):
        self.marr = 0.15
        self.terminal_growth_rate = 0.12
        self.max_start_growth_rate = 0.40
        self.revenue_growth_buffer = 0.05
        self.max_terminal_pe = 30.0

    def calculate_cagr(self, start_val: float, end_val: float, years: int) -> float:
        if start_val <= 0 or end_val < 0 or years <= 0:
            return 0.0
        return (end_val / start_val) ** (1 / years) - 1

    def calculate_growth_rates(self, history: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculates 1, 3, 5, 10 yr growth rates given a list of historical values sorted by year."""
        if not history or len(history) < 2:
            return {"1_yr": 0.0, "3_yr": 0.0, "5_yr": 0.0, "10_yr": 0.0}
            
        current = history[-1]["value"]
        rates = {"1_yr": 0.0, "3_yr": 0.0, "5_yr": 0.0, "10_yr": 0.0}
        
        def safe_cagr(years_back, key):
            if len(history) > years_back:
                start = history[-(years_back + 1)]["value"]
                rates[key] = self.calculate_cagr(start, current, years_back)
                
        safe_cagr(1, "1_yr")
        safe_cagr(3, "3_yr")
        safe_cagr(5, "5_yr")
        safe_cagr(10, "10_yr")
        return rates

    def calculate_averages(self, history: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculates 3, 5, 10 yr simple averages given a list of historical values sorted by year (oldest to newest)."""
        if not history:
            return {"3_yr": 0.0, "5_yr": 0.0, "10_yr": 0.0}
            
        rates = {"3_yr": 0.0, "5_yr": 0.0, "10_yr": 0.0}
        
        # Determine the key for the value (could be 'v' from metrics.json or 'value' from extracted history)
        val_key = "v" if "v" in history[0] else "value"
        
        def safe_avg(years_back, key):
            # Take up to `years_back` most recent records
            subset = history[-years_back:] if len(history) >= years_back else history
            vals = [x.get(val_key, 0.0) for x in subset]
            if vals:
                rates[key] = sum(vals) / len(vals)
                
        safe_avg(3, "3_yr")
        safe_avg(5, "5_yr")
        safe_avg(10, "10_yr")
        return rates

    def calculate_windage_growth_rate(self, ocf_history: List[Dict[str, Any]]) -> tuple[float, str, Dict[str, Any]]:
        """Calculates the 10-year Compound Annual Growth Rate (CAGR) of Operating Cash Flow.
        
        For companies that transitioned from negative to positive OCF (e.g. Uber),
        the function scans forward to find the first year with positive OCF and
        computes CAGR from that shorter window instead of giving up entirely.
        """
        if len(ocf_history) < 2:
            empty_details = {
                "start_year": None,
                "start_value": 0.0,
                "end_year": None,
                "end_value": 0.0,
                "years": 0,
                "cagr": 0.0,
                "is_cagr": True,
                "history": [],
                "final_rate": 0.0,
                # Backward compatibility keys:
                "steps": [],
                "stats": {"mean": 0.0, "stdev": 0.0, "lower_bound": 0.0, "upper_bound": 0.0, "is_filtered": False}
            }
            return 0.0, "Not enough OCF history.", empty_details

        # Extract the last 10 years of OCF data
        subset = ocf_history[-10:] if len(ocf_history) >= 10 else ocf_history

        end_idx = len(subset) - 1
        end_val = subset[end_idx]["value"]
        end_year = subset[end_idx]["year"]

        # If ending OCF is negative, CAGR is undefined regardless — trigger fallback
        if end_val < 0:
            start_val = subset[0]["value"]
            start_year = subset[0]["year"]
            years = end_year - start_year
            cagr = -0.01
            rationale = (
                f"Operating Cash Flow CAGR is mathematically undefined because the ending value "
                f"was negative (${end_val:,.2f} in {end_year}). Falling back to Net Income CAGR."
            )
            details = self._build_windage_details(subset, start_year, start_val, end_year, end_val, years, cagr)
            return cagr, rationale, details

        # Find the first year with positive OCF for a valid CAGR starting point.
        # This handles companies like Uber that went from negative to positive OCF.
        start_idx = 0
        while start_idx < end_idx and subset[start_idx]["value"] <= 0:
            start_idx += 1

        # If no valid positive-to-positive window exists, trigger fallback
        if start_idx >= end_idx:
            start_val = subset[0]["value"]
            start_year = subset[0]["year"]
            years = end_year - start_year
            cagr = -0.01
            rationale = (
                f"Operating Cash Flow CAGR is mathematically undefined because no year in the "
                f"window had positive OCF to use as a starting point. Falling back to Net Income CAGR."
            )
            details = self._build_windage_details(subset, start_year, start_val, end_year, end_val, years, cagr)
            return cagr, rationale, details

        start_val = subset[start_idx]["value"]
        start_year = subset[start_idx]["year"]
        years = end_year - start_year

        if years <= 0:
            cagr = -0.01
            rationale = "Operating Cash Flow CAGR requires at least 1 year of history."
            details = self._build_windage_details(subset, start_year, start_val, end_year, end_val, years, cagr)
            return cagr, rationale, details

        cagr = (end_val / start_val) ** (1 / years) - 1

        skipped_years = start_idx
        if skipped_years > 0:
            rationale = (
                f"Compound Annual Growth Rate (CAGR) of Operating Cash Flow over {years} years "
                f"({start_year} to {end_year}): {cagr:.2%}. "
                f"Note: {skipped_years} earlier year(s) with non-positive OCF were excluded."
            )
        else:
            rationale = (
                f"Compound Annual Growth Rate (CAGR) of Operating Cash Flow over the last {years} years "
                f"({start_year} to {end_year}): {cagr:.2%}"
            )

        details = self._build_windage_details(subset, start_year, start_val, end_year, end_val, years, cagr)
        return cagr, rationale, details

    def _build_windage_details(self, subset, start_year, start_val, end_year, end_val, years, cagr):
        """Helper to build the windage details dict with consistent structure."""
        return {
            "start_year": start_year,
            "start_value": start_val,
            "end_year": end_year,
            "end_value": end_val,
            "years": years,
            "cagr": cagr,
            "is_cagr": True,
            "history": [{"year": x["year"], "value": x["value"]} for x in subset],
            "final_rate": cagr,
            # Backward compatibility keys:
            "steps": [],
            "stats": {
                "mean": cagr,
                "stdev": 0.0,
                "lower_bound": cagr,
                "upper_bound": cagr,
                "is_filtered": False
            }
        }

    def _format_large(self, num: float, decimals: int = 2) -> str:
        abs_num = abs(num)
        if abs_num >= 1e12:
            return f"{abs_num/1e12:.{decimals}f}T"
        elif abs_num >= 1e9:
            return f"{abs_num/1e9:.{decimals}f}B"
        elif abs_num >= 1e6:
            return f"{abs_num/1e6:.{decimals}f}M"
        elif abs_num >= 1e3:
            return f"{abs_num/1e3:.{decimals}f}K"
        else:
            return f"{abs_num:.2f}"

    def _format_currency(self, num: float) -> str:
        prefix = "-$" if num < 0 else "$"
        return f"{prefix}{self._format_large(num)}"

    def calculate_10_cap(
        self,
        net_income: float,
        da: float,
        capex: float,
        market_cap: float,
        shares_outstanding: float = 0.0,
        fiscal_year: str = "TTM",
        working_capital_change: float = 0.0,
        working_capital_source: str = "unavailable",
    ) -> tuple[float, float, str, Dict[str, Any]]:
        """Method A: 10-Cap Owner Earnings (Buffett Owner's Value with Working Capital)"""
        # CapEx may be reported as negative or positive in cash flow statements; normalize via abs()
        # working_capital_change (ΔWC): positive = WC increased (cash outflow), negative = WC decreased (cash inflow)
        ni_val = float(net_income) if net_income is not None else 0.0
        da_val = float(da) if da is not None else 0.0
        wc_change_val = float(working_capital_change) if working_capital_change is not None else 0.0
        capex_val = abs(float(capex)) if capex else 0.0
        market_cap_val = float(market_cap) if market_cap else 0.0
        shares_val = float(shares_outstanding) if shares_outstanding else 0.0
        year_label = str(fiscal_year) if fiscal_year else "TTM"
        wc_source = working_capital_source or "unavailable"

        owner_earnings = ni_val + da_val - wc_change_val - capex_val
        cap_multiplier = 10
        target_cap_rate = 0.10

        if owner_earnings <= 0:
            owners_value = 0.0
            owners_value_per_share = 0.0
            cap_rate = 0.0
            price_to_owner_earnings = 0.0
            is_undervalued = False
            step_2 = "Owner Earnings are zero or negative — a positive 10-Cap Owner's Value cannot be computed."
            step_3 = "N/A (Owner Earnings <= $0)"
            step_4 = "N/A (Owner Earnings <= $0)"
            rationale = (
                f"Owner Earnings ({year_label}) = Net Income ({self._format_currency(ni_val)}) + "
                f"D&A ({self._format_currency(da_val)}) - ΔWC ({self._format_currency(wc_change_val)}) - "
                f"CapEx ({self._format_currency(capex_val)}) = {self._format_currency(owner_earnings)}. "
                f"Owner earnings are zero or negative."
            )
        else:
            owners_value = owner_earnings * cap_multiplier
            owners_value_per_share = (owners_value / shares_val) if shares_val > 0 else 0.0
            cap_rate = (owner_earnings / market_cap_val) if market_cap_val > 0 else 0.0
            price_to_owner_earnings = (market_cap_val / owner_earnings) if market_cap_val > 0 else 0.0
            is_undervalued = (owners_value >= market_cap_val) if market_cap_val > 0 else False

            step_2 = (
                f"Owner Earnings ({self._format_currency(owner_earnings)}) × {cap_multiplier} "
                f"(10% Cap Rate) = Owner's Value ({self._format_currency(owners_value)})"
            )
            step_3 = (
                f"Owner's Value ({self._format_currency(owners_value)}) / "
                f"Shares Outstanding ({self._format_large(shares_val)}) = ${owners_value_per_share:,.2f} / share"
                if shares_val > 0
                else "Shares outstanding unavailable for per-share calculation."
            )
            step_4 = (
                f"Owner Earnings ({self._format_currency(owner_earnings)}) / "
                f"Market Cap ({self._format_currency(market_cap_val)}) = "
                f"{cap_rate:.2%} Cap Rate ({price_to_owner_earnings:.1f}x Owner Earnings)"
                if market_cap_val > 0
                else "Market Cap unavailable for Cap Rate comparison."
            )
            rationale = (
                f"Owner Earnings ({year_label}) = Net Income ({self._format_currency(ni_val)}) + "
                f"D&A ({self._format_currency(da_val)}) - ΔWC ({self._format_currency(wc_change_val)}) - "
                f"CapEx ({self._format_currency(capex_val)}) = {self._format_currency(owner_earnings)}. "
                f"Owner's Value (10-Cap) = {self._format_currency(owner_earnings)} × {cap_multiplier} = "
                f"{self._format_currency(owners_value)}. "
                f"Cap Rate = Owner Earnings / Market Cap = {cap_rate:.2%}."
            )

        step_1 = (
            f"Net Income ({self._format_currency(ni_val)}) + "
            f"D&A ({self._format_currency(da_val)}) - "
            f"ΔWC ({self._format_currency(wc_change_val)}) - "
            f"CapEx ({self._format_currency(capex_val)}) = "
            f"Owner Earnings ({self._format_currency(owner_earnings)})"
        )

        details = {
            "fiscal_year": year_label,
            "net_income": ni_val,
            "depreciation_amortization": da_val,
            "working_capital_change": wc_change_val,
            "working_capital_source": wc_source,
            "has_working_capital_data": wc_source != "unavailable",
            "capex": capex_val,
            "owner_earnings": owner_earnings,
            "cap_multiplier": cap_multiplier,
            "target_cap_rate": target_cap_rate,
            "owners_value": owners_value,
            "shares_outstanding": shares_val,
            "owners_value_per_share": owners_value_per_share,
            "market_cap": market_cap_val,
            "cap_rate": cap_rate,
            "price_to_owner_earnings": price_to_owner_earnings,
            "is_undervalued": is_undervalued,
            "steps": {
                "step_1_owner_earnings": step_1,
                "step_2_owners_value": step_2,
                "step_3_per_share": step_3,
                "step_4_cap_rate": step_4,
            },
        }
        return owner_earnings, cap_rate, rationale, details

    def calculate_longest_cagr(
        self,
        history: List[Dict[str, Any]],
        max_years: int = 10,
    ) -> tuple[Optional[float], int, Optional[int], Optional[int]]:
        """Computes CAGR over the longest valid positive-to-positive window within the last `max_years` records."""
        if not history or len(history) < 2:
            return None, 0, None, None

        subset = history[-max_years:] if len(history) >= max_years else history
        end_idx = len(subset) - 1
        end_val = subset[end_idx].get("value", 0.0)
        end_year = subset[end_idx].get("year")

        if end_val is None or end_val <= 0:
            return None, 0, None, None

        start_idx = 0
        while start_idx < end_idx and (subset[start_idx].get("value") is None or subset[start_idx].get("value", 0.0) <= 0):
            start_idx += 1

        if start_idx >= end_idx:
            return None, 0, None, None

        start_val = subset[start_idx]["value"]
        start_year = subset[start_idx].get("year")
        if start_year is None or end_year is None:
            years = end_idx - start_idx
        else:
            years = end_year - start_year

        if years <= 0:
            return None, 0, None, None

        cagr = (end_val / start_val) ** (1 / years) - 1
        return cagr, years, start_year, end_year

    def extract_implied_forward_growth(
        self,
        forward_pe: Optional[float],
        forward_peg: Optional[float],
    ) -> Optional[float]:
        """Derives implied consensus forward EPS growth from Finnhub forwardPE / (forwardPEG * 100)."""
        if (
            forward_pe is None
            or forward_peg is None
            or isinstance(forward_pe, bool)
            or isinstance(forward_peg, bool)
            or forward_pe <= 0
            or forward_peg <= 0
        ):
            return None

        implied = float(forward_pe) / (float(forward_peg) * 100.0)
        # Guard against corrupted or extreme ratio outliers (e.g. near-zero PEG)
        if implied <= 0 or implied > 1.5:
            return None
        return implied

    def calculate_combined_growth_projection(
        self,
        historical_gr: float,
        historical_label: str = "Historical OCF CAGR",
        forward_pe: Optional[float] = None,
        forward_peg: Optional[float] = None,
        revenue_cagr: Optional[float] = None,
        revenue_years: int = 0,
        revenue_start_year: Optional[int] = None,
        revenue_end_year: Optional[int] = None,
        years: int = 10,
        terminal_gr: Optional[float] = None,
        max_start_gr: Optional[float] = None,
        revenue_buffer: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Combined 2-step growth projection:
        1. Anchor Year-1 growth to the most conservative valid signal among:
           - Historical OCF CAGR (or Net Income fallback)
           - Implied Forward Consensus Growth (forwardPE / forwardPEG)
           - Revenue Guardrail (Revenue CAGR + 5% operating-leverage buffer)
           - Hyper-Growth Ceiling (40% max starting rate)
        2. Linearly decay Year-1 growth down to `terminal_gr` (12%) by Year 10
           whenever Year-1 growth exceeds `terminal_gr` (downward-only).
        """
        term_target = self.terminal_growth_rate if terminal_gr is None else terminal_gr
        start_cap = self.max_start_growth_rate if max_start_gr is None else max_start_gr
        rev_buf = self.revenue_growth_buffer if revenue_buffer is None else revenue_buffer

        raw_hist = max(0.0, float(historical_gr)) if historical_gr is not None else 0.0
        forward_gr = self.extract_implied_forward_growth(forward_pe, forward_peg)
        rev_guardrail = (
            max(0.0, float(revenue_cagr) + rev_buf)
            if revenue_cagr is not None
            else None
        )

        # Build transparent anchor candidate list
        candidates: List[Dict[str, Any]] = [
            {
                "key": "historical",
                "label": historical_label,
                "rate": raw_hist,
                "available": raw_hist > 0,
                "detail": f"{raw_hist:.2%}" if raw_hist > 0 else "No positive historical CAGR",
                "is_selected": False,
            },
            {
                "key": "forward_consensus",
                "label": "Forward Consensus Growth",
                "rate": forward_gr,
                "available": forward_gr is not None,
                "detail": (
                    f"Forward P/E ({forward_pe:.2f}) ÷ Forward PEG ({forward_peg:.2f}) = {forward_gr:.2%}"
                    if forward_gr is not None
                    else "Unavailable (Forward P/E or PEG missing)"
                ),
                "is_selected": False,
            },
            {
                "key": "revenue_guardrail",
                "label": "Revenue Guardrail (+5% Buffer)",
                "rate": rev_guardrail,
                "available": rev_guardrail is not None,
                "detail": (
                    f"{revenue_years}Y Rev CAGR ({revenue_cagr:.2%}, {revenue_start_year}–{revenue_end_year}) + {rev_buf:.0%} = {rev_guardrail:.2%}"
                    if rev_guardrail is not None and revenue_start_year and revenue_end_year
                    else (
                        f"Rev CAGR ({revenue_cagr:.2%}) + {rev_buf:.0%} = {rev_guardrail:.2%}"
                        if rev_guardrail is not None
                        else "Unavailable (insufficient revenue history)"
                    )
                ),
                "is_selected": False,
            },
            {
                "key": "hyper_growth_cap",
                "label": "Hyper-Growth Ceiling",
                "rate": start_cap,
                "available": True,
                "detail": f"Hard Year-1 cap at {start_cap:.0%} to prevent extreme outlier blow-up",
                "is_selected": False,
            },
        ]

        if raw_hist <= 0:
            start_rate = 0.0
            anchor_key = "historical"
            anchor_label = historical_label
            candidates[0]["is_selected"] = True
            was_anchored = False
        else:
            valid_candidates = [c for c in candidates if c["available"] and c["rate"] is not None]
            winner = min(valid_candidates, key=lambda c: c["rate"])
            winner["is_selected"] = True
            start_rate = float(winner["rate"])
            anchor_key = winner["key"]
            anchor_label = winner["label"]
            was_anchored = anchor_key != "historical" and start_rate < raw_hist - 1e-9

        # Step 2: Downward-only linear decay over `years`
        if start_rate > term_target:
            decay_applied = True
            terminal_rate = term_target
            annual_step = (start_rate - terminal_rate) / max(1, years - 1)
        else:
            decay_applied = False
            terminal_rate = start_rate
            annual_step = 0.0

        yearly_schedule: List[Dict[str, Any]] = []
        cumulative_factor = 1.0
        for yr in range(1, years + 1):
            rate = start_rate - (yr - 1) * annual_step if decay_applied else start_rate
            cumulative_factor *= (1.0 + rate)
            yearly_schedule.append({
                "year": yr,
                "rate": rate,
                "cumulative_factor": cumulative_factor,
            })

        effective_cagr = (cumulative_factor ** (1.0 / years)) - 1.0 if years > 0 else 0.0

        # Human-readable summary for banners & rationales
        adjustment_reasons: List[str] = []
        if was_anchored:
            adjustment_reasons.append(
                f"Year-1 growth anchored from {raw_hist:.1%} ({historical_label}) down to {start_rate:.1%} via {anchor_label}"
            )
        if decay_applied:
            adjustment_reasons.append(
                f"linearly decayed from {start_rate:.1%} (Yr 1) to {terminal_rate:.1%} (Yr {years}), yielding {effective_cagr:.1%} effective 10Y CAGR ({cumulative_factor:.2f}×)"
            )

        if adjustment_reasons:
            adjustment_summary = "; ".join(adjustment_reasons) + "."
            adjustment_summary = adjustment_summary[0].upper() + adjustment_summary[1:]
        else:
            adjustment_summary = (
                f"Flat {start_rate:.1%} annual growth applied across all {years} years "
                f"(within ≤{term_target:.0%} sustainable threshold; {cumulative_factor:.2f}× cumulative)."
            )

        return {
            "method": "combined_anchor_linear_decay",
            "raw_historical_rate": raw_hist,
            "historical_label": historical_label,
            "forward_pe": forward_pe,
            "forward_peg": forward_peg,
            "forward_growth_rate": forward_gr,
            "revenue_cagr": revenue_cagr,
            "revenue_years": revenue_years,
            "revenue_guardrail_rate": rev_guardrail,
            "revenue_buffer": rev_buf,
            "max_start_growth_rate": start_cap,
            "start_rate": start_rate,
            "terminal_target_rate": term_target,
            "terminal_rate": terminal_rate,
            "effective_cagr": effective_cagr,
            "cumulative_factor": cumulative_factor,
            "anchor_key": anchor_key,
            "anchor_label": anchor_label,
            "was_anchored": was_anchored,
            "decay_applied": decay_applied,
            "annual_decay_step": annual_step,
            "anchor_candidates": candidates,
            "yearly_schedule": yearly_schedule,
            "adjustment_summary": adjustment_summary,
        }

    def calculate_conservative_exit_pe(
        self,
        pe_history_records: List[Dict[str, Any]],
        terminal_gr: float,
        fallback_pe_ttm: Optional[float] = None,
        max_terminal_pe: Optional[float] = None,
    ) -> tuple[float, Dict[str, Any]]:
        """Computes Year-10 Windage Exit P/E as min(5Y Median P/E, 2 × Terminal Growth, Terminal P/E Cap)."""
        pe_cap = self.max_terminal_pe if max_terminal_pe is None else max_terminal_pe

        sorted_pe = sorted(pe_history_records or [], key=lambda x: x.get("period", ""), reverse=True)
        last_5_pe_records = sorted_pe[:5]
        positive_pe_values = [
            float(x["v"])
            for x in last_5_pe_records
            if x.get("v") is not None and not isinstance(x.get("v"), bool) and float(x["v"]) > 0
        ]

        if positive_pe_values:
            median_pe_5yr = float(statistics.median(positive_pe_values))
            max_pe_5yr = float(max(positive_pe_values))
            pe_source = "5Y Median P/E"
        elif fallback_pe_ttm is not None and float(fallback_pe_ttm) > 0:
            median_pe_5yr = float(fallback_pe_ttm)
            max_pe_5yr = float(fallback_pe_ttm)
            pe_source = "TTM P/E (Fallback)"
        else:
            median_pe_5yr = 15.0
            max_pe_5yr = 15.0
            pe_source = "Default P/E (15x)"

        two_x_growth = max(0.0, float(terminal_gr)) * 100.0 * 2.0
        final_pe = min(median_pe_5yr, two_x_growth, pe_cap)

        if final_pe == two_x_growth and two_x_growth <= median_pe_5yr and two_x_growth <= pe_cap:
            selected_bound = "two_x_terminal_growth"
            selected_bound_label = f"2× Yr-10 Terminal Growth ({terminal_gr:.1%})"
        elif final_pe == median_pe_5yr and median_pe_5yr <= pe_cap:
            selected_bound = "median_pe_5yr"
            selected_bound_label = pe_source
        else:
            selected_bound = "terminal_pe_cap"
            selected_bound_label = f"Mature Exit P/E Cap ({pe_cap:.0f}x)"

        details = {
            "last_5_years_pe": [
                {
                    "date": x.get("period", ""),
                    "pe": x.get("v", 0.0),
                }
                for x in last_5_pe_records
            ],
            "median_pe_5yr": median_pe_5yr,
            "max_pe_5yr": max_pe_5yr,
            "pe_source": pe_source,
            "terminal_growth_rate": max(0.0, float(terminal_gr)),
            "two_x_growth": two_x_growth,
            "terminal_pe_cap": pe_cap,
            "selected_bound": selected_bound,
            "selected_bound_label": selected_bound_label,
            "final_pe": final_pe,
        }
        return final_pe, details

    def calculate_payback_time(
        self,
        owner_earnings: float,
        windage_gr: float,
        market_cap: float,
        period_label: str = "FY",
        yearly_growth_rates: Optional[List[float]] = None,
        growth_projection: Optional[Dict[str, Any]] = None,
    ) -> tuple[int, List[Dict[str, Any]], str]:
        """Method B: Payback Time (Owner Earnings) supporting flat or combined decaying growth schedules."""
        label = str(period_label) if period_label else "FY"
        if owner_earnings <= 0:
            return 0, [], f"Starting Owner Earnings ({label}) is zero or negative."

        rates = (
            list(yearly_growth_rates)
            if yearly_growth_rates and len(yearly_growth_rates) == 10
            else [windage_gr] * 10
        )

        projected_cash_flows = []
        accumulated_oe = 0.0
        payback_years = 0
        running_oe = float(owner_earnings)

        for year in range(1, 11):
            yr_rate = float(rates[year - 1])
            running_oe = running_oe * (1.0 + yr_rate)
            accumulated_oe += running_oe
            is_payback_year = False
            if market_cap > 0 and accumulated_oe >= market_cap and payback_years == 0:
                payback_years = year
                is_payback_year = True

            projected_cash_flows.append({
                "year": year,
                "growth_rate": yr_rate,
                "owner_earnings": running_oe,
                "cumulative_owner_earnings": accumulated_oe,
                # Legacy aliases preserved for backward compatibility
                "fcf": running_oe,
                "cumulative_fcf": accumulated_oe,
                "is_payback_year": is_payback_year,
            })

        rationale = f"1. Start with {label} Owner Earnings of {self._format_currency(owner_earnings)}.\n"
        if growth_projection:
            start_r = growth_projection["start_rate"]
            term_r = growth_projection["terminal_rate"]
            eff_r = growth_projection["effective_cagr"]
            if growth_projection.get("decay_applied"):
                rationale += (
                    f"2. Compound Owner Earnings over 10 years using combined growth: anchored at {start_r:.1%} "
                    f"({growth_projection['anchor_label']}) and linearly faded to {term_r:.1%} by Year 10 "
                    f"(effective 10Y CAGR: {eff_r:.1%}).\n"
                )
            elif growth_projection.get("was_anchored"):
                rationale += (
                    f"2. Compound Owner Earnings at a flat {start_r:.1%} (anchored from {growth_projection['raw_historical_rate']:.1%} "
                    f"via {growth_projection['anchor_label']}).\n"
                )
            else:
                rationale += f"2. Project Owner Earnings for the next 10 years at a flat {start_r:.2%} annual growth rate.\n"
        else:
            rationale += f"2. Project Owner Earnings for the next 10 years by applying the Windage Growth Rate of {windage_gr:.2%}.\n"

        rationale += "3. Accumulate these projected Owner Earnings values year by year.\n"

        if market_cap <= 0:
            rationale += (
                f"4. Market Cap is unavailable to determine payback year "
                f"(10Y total projected Owner Earnings: {self._format_currency(accumulated_oe)})."
            )
        elif payback_years == 0:
            rationale += (
                f"4. The accumulated Owner Earnings over 10 years ({self._format_currency(accumulated_oe)}) "
                f"does not reach the Market Cap of {self._format_currency(market_cap)}."
            )
        else:
            rationale += (
                f"4. The accumulated Owner Earnings reaches the Market Cap of {self._format_currency(market_cap)} "
                f"by Year {payback_years} (10Y total: {self._format_currency(accumulated_oe)})."
            )

        return payback_years, projected_cash_flows, rationale

    def calculate_margin_of_safety(
        self,
        current_eps: float,
        windage_gr: float,
        windage_pe: float,
        yearly_growth_rates: Optional[List[float]] = None,
        growth_projection: Optional[Dict[str, Any]] = None,
        pe_details: Optional[Dict[str, Any]] = None,
        shares_outstanding: float = 0.0,
    ) -> tuple[float, Dict[str, Any]]:
        """Method C: Margin of Safety (Sticker Price) supporting flat or combined decaying growth schedules."""
        if yearly_growth_rates and len(yearly_growth_rates) == 10:
            compound_factor = 1.0
            for r in yearly_growth_rates:
                compound_factor *= (1.0 + float(r))
            effective_gr = (compound_factor ** (1.0 / 10.0)) - 1.0
        else:
            compound_factor = (1.0 + float(windage_gr)) ** 10
            effective_gr = float(windage_gr)

        step_1_future_eps = current_eps * compound_factor
        step_2_future_price = step_1_future_eps * windage_pe
        step_3_sticker_price = step_2_future_price / ((1.0 + self.marr) ** 10)
        mos_price = step_3_sticker_price / 2.0
        implied_future_market_cap = (
            step_2_future_price * float(shares_outstanding)
            if shares_outstanding and shares_outstanding > 0 and step_2_future_price > 0
            else 0.0
        )

        if growth_projection and growth_projection.get("decay_applied"):
            start_r = growth_projection["start_rate"]
            term_r = growth_projection["terminal_rate"]
            step_1_text = (
                f"Current EPS (${current_eps:.2f}) × {compound_factor:.2f}× "
                f"[Linear Fade: {start_r:.1%} → {term_r:.1%}; {effective_gr:.1%} eff. CAGR] "
                f"= Future EPS (${step_1_future_eps:.2f})"
            )
        else:
            step_1_text = (
                f"Current EPS (${current_eps:.2f}) × (1 + {effective_gr:.2%})^10 "
                f"({compound_factor:.2f}×) = Future EPS (${step_1_future_eps:.2f})"
            )

        pe_source_tag = (
            f" [{pe_details['selected_bound_label']}]"
            if pe_details and pe_details.get("selected_bound_label")
            else ""
        )

        details: Dict[str, Any] = {
            "step_1_future_eps": step_1_text,
            "step_2_future_price": f"Future EPS (${step_1_future_eps:.2f}) × Exit P/E ({windage_pe:.2f}x){pe_source_tag} = Future Price (${step_2_future_price:.2f})",
            "step_3_sticker_price": f"Future Price (${step_2_future_price:.2f}) / (1 + MARR ({self.marr:.0%}))^10 = Sticker Price (${step_3_sticker_price:.2f})",
            "step_4_mos_price": f"Sticker Price (${step_3_sticker_price:.2f}) / 2 = MOS Buy Price (${mos_price:.2f})",
            "current_eps": current_eps,
            "compound_factor": compound_factor,
            "effective_growth_rate": effective_gr,
            "future_eps": step_1_future_eps,
            "windage_pe": windage_pe,
            "future_price": step_2_future_price,
            "sticker_price": step_3_sticker_price,
            "mos_price": mos_price,
            "implied_future_market_cap": implied_future_market_cap,
        }

        return mos_price, details

    def classify_business_phase(
        self,
        ocf: Optional[float] = None,
        operating_margin_pct: Optional[float] = None,
        revenue_growth_recent: Optional[float] = None,
        revenue_cagr_3y: Optional[float] = None,
        revenue_cagr_5y: Optional[float] = None,
        capex_to_da: Optional[float] = None,
        rd_to_revenue_pct: Optional[float] = None,
        dividend_payout_pct: Optional[float] = None,
        dividend_yield_pct: Optional[float] = None,
        financing_cf: Optional[float] = None,
        share_count_growth_yoy: Optional[float] = None,
        inventory_growth_yoy: Optional[float] = None,
        inventory_turnover_change_yoy: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Classifies a company into Peter Lynch's 3 Business Phases (One Up on Wall Street):
        1. Start-Up: Operating Margin < 0 (or OCF < 0) and Revenue Growth > 15% (and/or raising capital).
        2. Rapid Expansion: OCF > 0, Operating Margin > 0, Revenue Growth >= 15%, and heavy reinvestment
           (CapEx / D&A > 1.3x, R&D / Rev > 10%, or Dividend Payout < 15%).
        3. Mature: OCF > 0, Revenue Growth < 12% (or decelerating), returning capital (Financing CF < 0,
           dividends, or net buybacks) with CapEx / D&A near 1.0x.

        Also flags a Late-Stage Transition Watch badge when a Rapid Expansion company shows
        revenue deceleration or inventory growing faster than sales.
        """
        def _clean(val: Optional[float]) -> Optional[float]:
            if val is None or isinstance(val, bool):
                return None
            try:
                f = float(val)
            except (TypeError, ValueError):
                return None
            return f if (f == f and abs(f) != float("inf")) else None

        ocf_v = _clean(ocf)
        op_mgn = _clean(operating_margin_pct)
        rev_recent = _clean(revenue_growth_recent)
        rev_3y = _clean(revenue_cagr_3y)
        rev_5y = _clean(revenue_cagr_5y)
        capex_da = _clean(capex_to_da)
        rd_pct = _clean(rd_to_revenue_pct)
        payout_pct = _clean(dividend_payout_pct)
        div_yield = _clean(dividend_yield_pct)
        fin_cf = _clean(financing_cf)
        share_gr = _clean(share_count_growth_yoy)
        inv_gr = _clean(inventory_growth_yoy)
        inv_turn_chg = _clean(inventory_turnover_change_yoy)

        primary_growth = (
            rev_recent
            if rev_recent is not None
            else (rev_3y if rev_3y is not None else rev_5y)
        )
        baseline_growth = rev_5y if rev_5y is not None else rev_3y
        baseline_label = "5Y" if rev_5y is not None else ("3Y" if rev_3y is not None else None)

        # Deceleration: recent growth dropped at least 5pp AND >20% relative to multi-year CAGR
        is_decelerating = bool(
            rev_recent is not None
            and baseline_growth is not None
            and baseline_growth > 0.08
            and (baseline_growth - rev_recent) >= 0.05
            and rev_recent < (baseline_growth * 0.80)
        )

        # Inventory outpacing sales (direct XBRL inventory YoY vs revenue YoY, or turnover slowdown fallback)
        is_inventory_outpacing_sales = False
        inventory_watch_detail: Optional[str] = None
        if inv_gr is not None and rev_recent is not None and inv_gr > max(rev_recent, 0.0) + 0.05:
            is_inventory_outpacing_sales = True
            inventory_watch_detail = (
                f"Inventory grew {inv_gr:.1%} YoY vs. {rev_recent:.1%} revenue growth."
            )
        elif inv_gr is None and inv_turn_chg is not None and inv_turn_chg <= -0.12:
            is_inventory_outpacing_sales = True
            inventory_watch_detail = (
                f"Inventory turnover slowed {inv_turn_chg:.1%} YoY, indicating inventory buildup."
            )

        # Reinvestment & capital allocation flags
        reinvest_signals: List[str] = []
        if capex_da is not None and capex_da > 1.3:
            reinvest_signals.append(f"CapEx/D&A at {capex_da:.2f}× (>1.3×)")
        if rd_pct is not None and rd_pct > 10.0:
            reinvest_signals.append(f"R&D at {rd_pct:.1f}% of revenue (>10%)")
        if payout_pct is not None and 0.0 <= payout_pct < 15.0:
            reinvest_signals.append(f"low dividend payout ({payout_pct:.1f}%)")
        elif payout_pct is None and (div_yield is None or div_yield < 0.5):
            reinvest_signals.append("retaining earnings (minimal/no dividend)")

        is_heavy_reinvestment = bool(reinvest_signals)

        capital_return_signals: List[str] = []
        if fin_cf is not None and fin_cf < 0:
            capital_return_signals.append(f"negative Financing CF ({self._format_currency(fin_cf)})")
        if payout_pct is not None and payout_pct >= 15.0:
            capital_return_signals.append(f"dividend payout of {payout_pct:.1f}%")
        elif div_yield is not None and div_yield >= 0.5:
            capital_return_signals.append(f"{div_yield:.2f}% dividend yield")
        if share_gr is not None and share_gr <= -0.005:
            capital_return_signals.append(f"net share buybacks ({share_gr:.1%} YoY shares)")

        is_returning_capital = bool(capital_return_signals)

        capital_raise_signals: List[str] = []
        if fin_cf is not None and fin_cf > 0:
            capital_raise_signals.append(f"positive Financing CF ({self._format_currency(fin_cf)})")
        if share_gr is not None and share_gr >= 0.02:
            capital_raise_signals.append(f"rising share count (+{share_gr:.1%} YoY)")

        is_raising_capital = bool(capital_raise_signals)

        signals_payload = {
            "ocf": ocf_v,
            "operating_margin_pct": round(op_mgn, 2) if op_mgn is not None else None,
            "revenue_growth_recent": round(rev_recent, 4) if rev_recent is not None else None,
            "revenue_cagr_3y": round(rev_3y, 4) if rev_3y is not None else None,
            "revenue_cagr_5y": round(rev_5y, 4) if rev_5y is not None else None,
            "capex_to_da": round(capex_da, 2) if capex_da is not None else None,
            "rd_to_revenue_pct": round(rd_pct, 2) if rd_pct is not None else None,
            "dividend_payout_pct": round(payout_pct, 2) if payout_pct is not None else None,
            "dividend_yield_pct": round(div_yield, 2) if div_yield is not None else None,
            "financing_cf": fin_cf,
            "share_count_growth_yoy": round(share_gr, 4) if share_gr is not None else None,
            "inventory_growth_yoy": round(inv_gr, 4) if inv_gr is not None else None,
            "is_decelerating": is_decelerating,
            "is_inventory_outpacing_sales": is_inventory_outpacing_sales,
            "is_heavy_reinvestment": is_heavy_reinvestment,
            "is_returning_capital": is_returning_capital,
            "is_raising_capital": is_raising_capital,
        }

        if ocf_v is None and op_mgn is None and primary_growth is None:
            return {
                "phase": "unavailable",
                "label": "Unavailable",
                "short_label": "N/A",
                "tagline": "Insufficient financial statement history to classify business phase.",
                "watch_transition": False,
                "watch_label": None,
                "watch_reasons": [],
                "summary": "Operating cash flow, operating margin, and revenue growth data are unavailable for phase classification.",
                "criteria_matched": [],
                "signals": signals_payload,
            }

        is_unprofitable = (op_mgn is not None and op_mgn < 0) or (ocf_v is not None and ocf_v < 0)
        is_cash_profitable = (ocf_v is not None and ocf_v > 0) and (op_mgn is None or op_mgn > 0)

        phase = "mature"
        label = "Mature"
        short_label = "Mature"
        tagline = "Core expansion slowing; harvesting cash flow and returning capital."
        watch_transition = False
        watch_label: Optional[str] = None
        watch_reasons: List[str] = []
        criteria_matched: List[str] = []

        # 1. Start-Up Phase
        if is_unprofitable and (
            (primary_growth is not None and primary_growth > 0.15)
            or (
                ocf_v is not None
                and ocf_v < 0
                and (op_mgn is not None and op_mgn < 0)
                and is_raising_capital
                and (primary_growth is None or primary_growth >= 0.0)
            )
        ):
            phase = "startup"
            label = "Start-Up"
            short_label = "Start-Up"
            tagline = "Proving the business model and unit economics — highest execution risk."
            if op_mgn is not None and op_mgn < 0:
                criteria_matched.append(f"Negative operating margin ({op_mgn:.1f}%)")
            if ocf_v is not None and ocf_v < 0:
                criteria_matched.append(f"Negative OCF ({self._format_currency(ocf_v)})")
            if primary_growth is not None:
                criteria_matched.append(f"Revenue growth at {primary_growth:.1%}")
            if capital_raise_signals:
                criteria_matched.append("Capital funding: " + ", ".join(capital_raise_signals))

            parts = []
            if op_mgn is not None and op_mgn < 0:
                parts.append(f"negative operating margin ({op_mgn:.1f}%)")
            if ocf_v is not None and ocf_v < 0:
                parts.append(f"negative OCF ({self._format_currency(ocf_v)})")
            profit_clause = " and ".join(parts) if parts else "pre-profit unit economics"
            growth_clause = (
                f" with {primary_growth:.1%} revenue growth"
                if primary_growth is not None
                else ""
            )
            funding_clause = (
                f", supported by {', '.join(capital_raise_signals)}"
                if capital_raise_signals
                else ""
            )
            summary = (
                f"Classified as Start-Up due to {profit_clause}{growth_clause}{funding_clause}. "
                f"Peter Lynch considered this the riskiest phase until cash flow turns sustainably positive."
            )

        # 2. Rapid Expansion Phase
        elif (
            is_cash_profitable
            and primary_growth is not None
            and primary_growth >= 0.15
            and is_heavy_reinvestment
        ):
            phase = "rapid_expansion"
            label = "Rapid Expansion"
            short_label = "Expansion"
            tagline = "Proven business scaling into new markets — Lynch's sweet spot."

            criteria_matched.append(f"Positive OCF ({self._format_currency(ocf_v)})")
            if op_mgn is not None:
                criteria_matched.append(f"Positive operating margin ({op_mgn:.1f}%)")
            criteria_matched.append(f"Strong revenue growth ({primary_growth:.1%} ≥ 15%)")
            criteria_matched.append("Heavy reinvestment: " + ", ".join(reinvest_signals[:2]))

            if is_decelerating and baseline_growth is not None and rev_recent is not None:
                watch_reasons.append(
                    f"Revenue growth decelerated to {rev_recent:.1%} vs. {baseline_growth:.1%} {baseline_label} CAGR."
                )
            if is_inventory_outpacing_sales and inventory_watch_detail:
                watch_reasons.append(inventory_watch_detail)

            if watch_reasons:
                watch_transition = True
                watch_label = "Late-Stage Watch"

            mgn_clause = f" and {op_mgn:.1f}% operating margin" if op_mgn is not None else ""
            reinvest_clause = ", ".join(reinvest_signals[:2])
            summary = (
                f"Classified as Rapid Expansion: positive OCF ({self._format_currency(ocf_v)}){mgn_clause} "
                f"paired with {primary_growth:.1%} revenue growth and active reinvestment ({reinvest_clause})."
            )
            if watch_transition:
                summary += " Late-Stage Watch triggered—monitor for signs of growth maturing."

        # 3. Turnaround / Pressured (unprofitable + slow/contracting top line)
        elif is_unprofitable and (primary_growth is None or primary_growth <= 0.15):
            phase = "turnaround"
            label = "Turnaround / Pressured"
            short_label = "Turnaround"
            tagline = "Cash flow or operating margins are negative without hyper-growth offset."
            if op_mgn is not None and op_mgn < 0:
                criteria_matched.append(f"Negative operating margin ({op_mgn:.1f}%)")
            if ocf_v is not None and ocf_v < 0:
                criteria_matched.append(f"Negative OCF ({self._format_currency(ocf_v)})")
            if primary_growth is not None:
                criteria_matched.append(f"Revenue growth at {primary_growth:.1%} (≤ 15%)")

            profit_bits = []
            if ocf_v is not None and ocf_v < 0:
                profit_bits.append(f"negative OCF ({self._format_currency(ocf_v)})")
            if op_mgn is not None and op_mgn < 0:
                profit_bits.append(f"negative operating margin ({op_mgn:.1f}%)")
            growth_txt = (
                f" with {primary_growth:.1%} revenue growth"
                if primary_growth is not None
                else ""
            )
            summary = (
                f"Outside Lynch's three healthy growth phases: {' and '.join(profit_bits)}{growth_txt}. "
                f"Evaluate balance-sheet cash vs. debt before treating as a turnaround."
            )

        # 4. Mature / Saturation Phase (default for cash-generative companies below 15% growth or returning heavy capital)
        else:
            phase = "mature"
            label = "Mature"
            short_label = "Mature"
            tagline = "Core expansion slowing; harvesting cash flow and returning capital."
            if ocf_v is not None and ocf_v > 0:
                criteria_matched.append(f"Positive OCF ({self._format_currency(ocf_v)})")
            if primary_growth is not None:
                if primary_growth < 0.12:
                    criteria_matched.append(f"Moderate/slowing revenue growth ({primary_growth:.1%} < 12%)")
                elif is_decelerating:
                    criteria_matched.append(f"Decelerating revenue growth ({primary_growth:.1%})")
                else:
                    criteria_matched.append(f"Revenue growth at {primary_growth:.1%}")
            if capex_da is not None:
                capex_desc = (
                    "maintenance range"
                    if 0.7 <= capex_da <= 1.3
                    else ("below replacement" if capex_da < 0.7 else "elevated reinvestment")
                )
                criteria_matched.append(f"CapEx/D&A at {capex_da:.2f}× ({capex_desc})")
            if capital_return_signals:
                criteria_matched.append("Capital return: " + ", ".join(capital_return_signals[:2]))

            ocf_txt = f"positive OCF ({self._format_currency(ocf_v)})" if ocf_v is not None else "cash generation"
            growth_txt = (
                f" and {primary_growth:.1%} revenue growth"
                if primary_growth is not None
                else ""
            )
            capex_txt = f", CapEx/D&A at {capex_da:.2f}×" if capex_da is not None else ""
            ret_txt = (
                f", and capital returns ({', '.join(capital_return_signals[:2])})"
                if capital_return_signals
                else ""
            )
            summary = (
                f"Classified as Mature: {ocf_txt}{growth_txt}{capex_txt}{ret_txt}. "
                f"At this stage, returns depend more on valuation discipline, cash yield, and capital allocation than rapid market expansion."
            )

        return {
            "phase": phase,
            "label": label,
            "short_label": short_label,
            "tagline": tagline,
            "watch_transition": watch_transition,
            "watch_label": watch_label,
            "watch_reasons": watch_reasons,
            "summary": summary,
            "criteria_matched": criteria_matched,
            "signals": signals_payload,
        }

    CYCLICAL_INDUSTRY_KEYWORDS = (
        "automobile",
        "auto component",
        "airline",
        "metals",
        "mining",
        "steel",
        "oil",
        "energy",
        "chemical",
        "construction",
        "building",
        "homebuild",
        "machinery",
        "marine",
        "shipping",
        "paper",
        "forest",
        "packaging",
        "commodity",
    )

    CYCLICAL_PRONE_KEYWORDS = (
        "semiconductor",
        "hotel",
        "restaurant",
        "leisure",
        "travel",
        "cruise",
        "resort",
        "material",
        "industrial",
        "transport",
        "freight",
        "logistics",
        "retail",
        "apparel",
    )

    def classify_lynch_category(
        self,
        industry: Optional[str] = None,
        sector: Optional[str] = None,
        market_cap: Optional[float] = None,
        earnings_growth_recent: Optional[float] = None,
        earnings_cagr_3y: Optional[float] = None,
        earnings_cagr_5y: Optional[float] = None,
        revenue_growth_recent: Optional[float] = None,
        revenue_cagr_3y: Optional[float] = None,
        revenue_cagr_5y: Optional[float] = None,
        net_income_latest: Optional[float] = None,
        net_income_history: Optional[List[Dict[str, Any]]] = None,
        revenue_history: Optional[List[Dict[str, Any]]] = None,
        ocf: Optional[float] = None,
        operating_margin_pct: Optional[float] = None,
        dividend_yield_pct: Optional[float] = None,
        dividend_payout_pct: Optional[float] = None,
        pb_ratio: Optional[float] = None,
        total_cash: Optional[float] = None,
        total_debt: Optional[float] = None,
        book_value: Optional[float] = None,
        pe_ttm: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Classifies a company into Peter Lynch's 6 Stock Categories (One Up on Wall Street):
        Fast Grower, Stalwart, Slow Grower, Cyclical, Turnaround, or Asset Play,
        along with a data-backed explanation of why the category was chosen.
        """
        def _clean(val: Optional[float]) -> Optional[float]:
            if val is None or isinstance(val, bool):
                return None
            try:
                f = float(val)
            except (TypeError, ValueError):
                return None
            return f if (f == f and abs(f) != float("inf")) else None

        mc = _clean(market_cap)
        eps_1y = _clean(earnings_growth_recent)
        eps_3y = _clean(earnings_cagr_3y)
        eps_5y = _clean(earnings_cagr_5y)
        rev_1y = _clean(revenue_growth_recent)
        rev_3y = _clean(revenue_cagr_3y)
        rev_5y = _clean(revenue_cagr_5y)
        ni_val = _clean(net_income_latest)
        ocf_v = _clean(ocf)
        op_mgn = _clean(operating_margin_pct)
        div_yield = _clean(dividend_yield_pct)
        payout_pct = _clean(dividend_payout_pct)
        pb = _clean(pb_ratio)
        cash_v = _clean(total_cash)
        debt_v = _clean(total_debt)
        bv_v = _clean(book_value)
        pe_v = _clean(pe_ttm)

        ind_raw = str(industry or "").strip()
        sec_raw = str(sector or "").strip()
        ind_text = f"{ind_raw} {sec_raw}".lower()

        if pb is None and mc is not None and mc > 0 and bv_v is not None and bv_v > 0:
            pb = mc / bv_v

        net_cash = (
            (cash_v - debt_v)
            if (cash_v is not None and debt_v is not None)
            else None
        )
        net_cash_to_mcap = (
            (net_cash / mc)
            if (net_cash is not None and mc is not None and mc > 0)
            else None
        )

        # Anchor earnings & revenue growth rates (prefer multi-year 3Y/5Y for structural trend)
        eps_anchor = eps_3y if eps_3y is not None else (eps_5y if eps_5y is not None else eps_1y)
        eps_anchor_label = (
            "3Y EPS/NI CAGR"
            if eps_3y is not None
            else ("5Y EPS/NI CAGR" if eps_5y is not None else ("1Y EPS growth" if eps_1y is not None else None))
        )
        rev_anchor = rev_3y if rev_3y is not None else (rev_5y if rev_5y is not None else rev_1y)
        rev_anchor_label = (
            "3Y revenue CAGR"
            if rev_3y is not None
            else ("5Y revenue CAGR" if rev_5y is not None else ("1Y revenue growth" if rev_1y is not None else None))
        )

        # Effective growth balances earnings growth against revenue growth (prevents low-base EPS distortion)
        if eps_anchor is not None and rev_anchor is not None:
            if eps_anchor > 0 and rev_anchor > 0 and eps_anchor > (rev_anchor * 2.0 + 0.15):
                effective_growth = (eps_anchor + rev_anchor) / 2.0
            else:
                effective_growth = eps_anchor
        elif eps_anchor is not None:
            effective_growth = eps_anchor
        else:
            effective_growth = rev_anchor

        # Inspect historical earnings & revenue swings for cyclicality / profit collapse
        ni_vals = [
            _clean(item.get("value"))
            for item in (net_income_history or [])[-6:]
            if isinstance(item, dict)
        ]
        ni_vals = [v for v in ni_vals if v is not None]

        rev_vals = [
            _clean(item.get("value"))
            for item in (revenue_history or [])[-6:]
            if isinstance(item, dict)
        ]
        rev_vals = [v for v in rev_vals if v is not None and v > 0]

        has_rev_down_year = False
        has_rev_rebound_year = False
        for idx in range(1, len(rev_vals)):
            yoy = (rev_vals[idx] / rev_vals[idx - 1]) - 1.0
            if yoy <= -0.10:
                has_rev_down_year = True
            if yoy >= 0.15:
                has_rev_rebound_year = True

        ni_large_drops = 0
        ni_large_rebounds = 0
        for idx in range(1, len(ni_vals)):
            prev_n, curr_n = ni_vals[idx - 1], ni_vals[idx]
            if prev_n > 0 and curr_n < prev_n * 0.60:
                ni_large_drops += 1
            elif prev_n > 0 and curr_n > prev_n * 1.40:
                ni_large_rebounds += 1
            elif prev_n < 0 and curr_n > 0:
                ni_large_rebounds += 1

        has_cyclical_swings = bool(
            (has_rev_down_year and has_rev_rebound_year)
            or (ni_large_drops >= 1 and ni_large_rebounds >= 1 and (rev_anchor is None or rev_anchor < 0.18))
        )

        is_classic_cyclical_industry = any(kw in ind_text for kw in self.CYCLICAL_INDUSTRY_KEYWORDS)
        is_cyclical_prone_industry = any(kw in ind_text for kw in self.CYCLICAL_PRONE_KEYWORDS)

        # Detect severe earnings collapse from a recent profitable peak
        recent_ni_peak = max((v for v in ni_vals[:-1] if v > 0), default=None) if len(ni_vals) >= 2 else None
        latest_ni_effective = ni_val if ni_val is not None else (ni_vals[-1] if ni_vals else None)
        severe_profit_collapse = bool(
            recent_ni_peak is not None
            and latest_ni_effective is not None
            and latest_ni_effective < recent_ni_peak * 0.35
            and (rev_1y is None or rev_1y < 0.05)
        )

        is_unprofitable = (
            (latest_ni_effective is not None and latest_ni_effective < 0)
            or (ocf_v is not None and ocf_v < 0)
            or (op_mgn is not None and op_mgn < 0)
        )

        is_asset_backed = bool(
            (net_cash_to_mcap is not None and net_cash_to_mcap >= 0.35)
            or (
                pb is not None
                and 0 < pb <= 0.85
                and (debt_v is None or bv_v is None or bv_v <= 0 or debt_v <= bv_v * 1.5)
            )
        )

        signals_payload = {
            "industry": ind_raw or None,
            "market_cap": mc,
            "effective_growth": round(effective_growth, 4) if effective_growth is not None else None,
            "earnings_growth": round(eps_anchor, 4) if eps_anchor is not None else None,
            "revenue_growth": round(rev_anchor, 4) if rev_anchor is not None else None,
            "operating_margin_pct": round(op_mgn, 2) if op_mgn is not None else None,
            "dividend_yield_pct": round(div_yield, 2) if div_yield is not None else None,
            "dividend_payout_pct": round(payout_pct, 2) if payout_pct is not None else None,
            "pb_ratio": round(pb, 2) if pb is not None else None,
            "pe_ttm": round(pe_v, 2) if pe_v is not None else None,
            "net_cash": net_cash,
            "net_cash_to_mcap": round(net_cash_to_mcap, 4) if net_cash_to_mcap is not None else None,
            "is_cyclical_industry": is_classic_cyclical_industry,
            "has_cyclical_swings": has_cyclical_swings,
        }

        if (
            effective_growth is None
            and latest_ni_effective is None
            and ocf_v is None
            and op_mgn is None
            and not is_classic_cyclical_industry
            and not is_asset_backed
        ):
            return {
                "category": "unavailable",
                "label": "Unavailable",
                "short_label": "N/A",
                "playbook": "Insufficient financial history to assign a Peter Lynch stock category.",
                "explanation": "Growth, profitability, industry, and balance-sheet signals are unavailable for Lynch classification.",
                "reasons": [],
                "signals": signals_payload,
            }

        reasons: List[str] = []

        # 1. Turnaround: Unprofitable without hyper-growth, OR severe profit collapse on stalled sales
        if (is_unprofitable and (rev_anchor is None or rev_anchor < 0.15) and (rev_1y is None or rev_1y < 0.15)) or (
            severe_profit_collapse and (rev_anchor is None or rev_anchor < 0.08)
        ):
            category = "turnaround"
            label = "Turnaround"
            short_label = "Turnaround"
            playbook = "Check cash vs. debt survival runway first, then look for early signs of operational recovery."

            if latest_ni_effective is not None and latest_ni_effective < 0:
                reasons.append(f"Negative net income ({self._format_currency(latest_ni_effective)})")
            if ocf_v is not None and ocf_v < 0:
                reasons.append(f"Negative operating cash flow ({self._format_currency(ocf_v)})")
            if op_mgn is not None and op_mgn < 0:
                reasons.append(f"Negative operating margin ({op_mgn:.1f}%)")
            if severe_profit_collapse and recent_ni_peak is not None and latest_ni_effective is not None:
                reasons.append(
                    f"Profit dropped sharply from {self._format_currency(recent_ni_peak)} peak to {self._format_currency(latest_ni_effective)}"
                )
            if rev_1y is not None:
                reasons.append(f"Subdued top-line momentum ({rev_1y:.1%} YoY revenue growth)")

            balance_clause = ""
            if cash_v is not None and debt_v is not None:
                if cash_v >= debt_v:
                    balance_clause = f" Balance sheet holds {self._format_currency(cash_v)} cash vs. {self._format_currency(debt_v)} debt (net cash cushion)."
                else:
                    balance_clause = f" Watch balance-sheet risk: {self._format_currency(debt_v)} total debt vs. {self._format_currency(cash_v)} cash."

            explanation = (
                f"Classified as a Turnaround because earnings/cash flow are under pressure "
                f"({'; '.join(reasons[:2])}) without hyper-growth to offset the losses.{balance_clause}"
            )

        # 2. Asset Play: Overlooked balance-sheet value (Net Cash >= 35% of Market Cap or P/B <= 0.85x)
        elif is_asset_backed and (effective_growth is None or effective_growth < 0.20):
            category = "asset_play"
            label = "Asset Play"
            short_label = "Asset Play"
            playbook = "Compare Market Cap to net cash, book equity, or hidden assets—ensure debt isn't eroding asset value."

            if net_cash_to_mcap is not None and net_cash_to_mcap >= 0.35 and net_cash is not None:
                reasons.append(
                    f"Net cash ({self._format_currency(net_cash)}) equals {net_cash_to_mcap:.0%} of market cap"
                )
            if pb is not None and 0 < pb <= 0.85:
                reasons.append(f"Trading below book value at {pb:.2f}× P/B")
            if effective_growth is not None:
                reasons.append(f"Modest operating growth ({effective_growth:.1%}) puts focus on balance-sheet value")

            explanation = (
                f"Classified as an Asset Play because the market prices the stock at a steep discount to tangible backing "
                f"({'; '.join(reasons[:2])}). Under Lynch's framework, value realization depends on asset monetization or re-rating."
            )

        # 3. Cyclical: Classic cyclical industry OR cyclical-prone sector with boom-bust swings
        elif (
            is_classic_cyclical_industry
            or (is_cyclical_prone_industry and has_cyclical_swings)
        ) and not (
            not is_classic_cyclical_industry
            and effective_growth is not None
            and effective_growth >= 0.22
            and not has_rev_down_year
        ):
            category = "cyclical"
            label = "Cyclical"
            short_label = "Cyclical"
            playbook = "Timing matters most: watch inventories and economic cycles—a low P/E often signals a cycle peak, not a bargain."

            if ind_raw:
                reasons.append(f"Operates in a cyclical industry ({ind_raw})")
            if has_cyclical_swings:
                reasons.append("Historical revenue/earnings show multi-year boom-bust swings")
            if pe_v is not None and pe_v > 0:
                reasons.append(f"Current P/E of {pe_v:.1f}× (evaluate against mid-cycle earnings)")
            if div_yield is not None and div_yield >= 1.5:
                reasons.append(f"Dividend yield of {div_yield:.1f}%")

            ind_clause = f"in the cyclical {ind_raw} industry" if ind_raw else "with cyclical economics"
            swing_clause = (
                " with pronounced multi-year profit/revenue swings"
                if has_cyclical_swings
                else " where sales and margins move closely with macroeconomic and commodity cycles"
            )
            explanation = (
                f"Classified as a Cyclical because the company operates {ind_clause}{swing_clause}. "
                f"Lynch warned not to mistake cyclical rebound years for permanent Fast Grower compounding."
            )

        # 4. Fast Grower: 18%+ sustained growth (or 15%+ small/mid-cap, or 25%+ pre-profit rapid scaler)
        elif (
            (effective_growth is not None and effective_growth >= 0.18)
            or (
                effective_growth is not None
                and effective_growth >= 0.15
                and (mc is None or mc < 50e9)
            )
            or (
                rev_anchor is not None
                and rev_anchor >= 0.20
                and (latest_ni_effective is None or latest_ni_effective > 0 or rev_1y is not None and rev_1y >= 0.20)
            )
        ):
            category = "fast_grower"
            label = "Fast Grower"
            short_label = "Fast Grower"
            playbook = "Lynch's favorite tenbagger hunt: verify expansion runway, low debt, and reasonable PEG—watch for growth slowing."

            if eps_anchor is not None and eps_anchor_label:
                reasons.append(f"{eps_anchor_label} of {eps_anchor:.1%}")
            if rev_anchor is not None and rev_anchor_label:
                reasons.append(f"{rev_anchor_label} of {rev_anchor:.1%}")
            if mc is not None and mc > 0:
                scale_desc = (
                    "mega-cap scale"
                    if mc >= 200e9
                    else ("large-cap scale" if mc >= 50e9 else "mid/small-cap runway")
                )
                reasons.append(f"Market cap of {self._format_currency(mc)} ({scale_desc})")
            if is_unprofitable:
                reasons.append("Early/pre-profit stage—higher execution risk until OCF and margins stay positive")

            growth_bits = []
            if rev_anchor is not None and rev_anchor_label:
                growth_bits.append(f"{rev_anchor:.1%} {rev_anchor_label}")
            if eps_anchor is not None and eps_anchor_label:
                growth_bits.append(f"{eps_anchor:.1%} {eps_anchor_label}")
            growth_txt = " and ".join(growth_bits) if growth_bits else f"{effective_growth:.1%} growth"
            size_caveat = (
                " Note: at mega-cap scale, sustaining 20%+ compounding gets harder over time."
                if (mc is not None and mc >= 250e9)
                else (
                    " Note: profitability is still developing, so watch cash burn closely."
                    if is_unprofitable
                    else " Fits Lynch's 20%+ Fast Grower profile when backed by a healthy balance sheet."
                )
            )
            explanation = (
                f"Classified as a Fast Grower driven by rapid expansion ({growth_txt}).{size_caveat}"
            )

        # 5. Stalwart: Established, profitable 7%–18% steady compounder (Lynch's ~10–12% band)
        elif (
            effective_growth is not None
            and effective_growth >= 0.07
        ) or (
            mc is not None
            and mc >= 50e9
            and (effective_growth is not None and effective_growth >= 0.05)
            and (op_mgn is None or op_mgn >= 12.0)
        ):
            category = "stalwart"
            label = "Stalwart"
            short_label = "Stalwart"
            playbook = "Durable recession-resistant compounder: buy at a reasonable P/E on dips and consider trimming after 30–50% gains."

            if eps_anchor is not None and eps_anchor_label:
                reasons.append(f"{eps_anchor_label} of {eps_anchor:.1%} (steady compounder band)")
            if rev_anchor is not None and rev_anchor_label:
                reasons.append(f"{rev_anchor_label} of {rev_anchor:.1%}")
            if mc is not None and mc > 0:
                reasons.append(f"Established scale ({self._format_currency(mc)} market cap)")
            if op_mgn is not None:
                reasons.append(f"Durable profitability ({op_mgn:.1f}% operating margin)")

            scale_txt = f"established scale ({self._format_currency(mc)} market cap)" if (mc is not None and mc >= 10e9) else "profitable scale"
            g_val = effective_growth if effective_growth is not None else 0.0
            mgn_txt = f" and {op_mgn:.1f}% operating margin" if op_mgn is not None else ""
            explanation = (
                f"Classified as a Stalwart because the company combines {scale_txt} with steady "
                f"{g_val:.1%} growth{mgn_txt}—matching Lynch's ~10–12% reliable compounder profile rather than hyper-growth."
            )

        # 6. Slow Grower: Low single-digit growth (< 7%), typically mature dividend payers
        else:
            category = "slow_grower"
            label = "Slow Grower"
            short_label = "Slow Grower"
            playbook = "Owned primarily for steady dividends and capital preservation—check payout ratio safety and avoid overpaying."

            if effective_growth is not None:
                reasons.append(f"Low structural growth ({effective_growth:.1%} < 7%)")
            if div_yield is not None and div_yield > 0:
                reasons.append(f"Dividend yield of {div_yield:.2f}%")
            if payout_pct is not None and payout_pct > 0:
                reasons.append(f"Dividend payout ratio of {payout_pct:.0f}%")
            if ocf_v is not None and ocf_v > 0:
                reasons.append(f"Steady cash generation ({self._format_currency(ocf_v)} OCF)")

            g_txt = f"{effective_growth:.1%} growth" if effective_growth is not None else "low single-digit growth"
            div_txt = (
                f" alongside a {div_yield:.2f}% dividend yield"
                if (div_yield is not None and div_yield >= 1.0)
                else ""
            )
            explanation = (
                f"Classified as a Slow Grower due to mature, low-single-digit expansion ({g_txt}){div_txt}. "
                f"In Lynch's framework, Slow Growers are held mainly for reliable income rather than rapid share-price appreciation."
            )

        return {
            "category": category,
            "label": label,
            "short_label": short_label,
            "playbook": playbook,
            "explanation": explanation,
            "reasons": reasons,
            "signals": signals_payload,
        }

