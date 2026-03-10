from __future__ import annotations

from dataclasses import asdict
from datetime import date

import numpy as np

from app.core.config import settings
from app.ingestion.sources import CanonicalPricePoint


class PriceHarmonizer:
    def merge_sources(
        self,
        yahoo_rows: list[CanonicalPricePoint],
        alpha_rows: list[CanonicalPricePoint],
    ) -> tuple[list[dict], list[dict]]:
        by_date: dict[date, dict[str, CanonicalPricePoint]] = {}
        for row in yahoo_rows:
            by_date.setdefault(row.date, {})["yahoo"] = row
        for row in alpha_rows:
            by_date.setdefault(row.date, {})["alpha_vantage"] = row

        merged: list[dict] = []
        conflicts: list[dict] = []

        for dt, sources in sorted(by_date.items()):
            yahoo = sources.get("yahoo")
            alpha = sources.get("alpha_vantage")

            if yahoo and alpha:
                variance_pct = self._variance_pct(yahoo.close, alpha.close)
                if variance_pct < settings.price_conflict_threshold_pct:
                    resolved = self._median_point(yahoo, alpha)
                    conflict_score = variance_pct
                    resolution = "median"
                else:
                    trusted = yahoo if settings.trusted_price_source == "yahoo" else alpha
                    resolved = asdict(trusted)
                    conflict_score = variance_pct
                    resolution = f"trusted:{settings.trusted_price_source}"

                conflicts.append(
                    {
                        "date": dt,
                        "source_a": "yahoo",
                        "source_b": "alpha_vantage",
                        "value_a": yahoo.close,
                        "value_b": alpha.close,
                        "variance_pct": variance_pct,
                        "resolution": resolution,
                    }
                )
                resolved["source"] = "harmonized"
                resolved["conflict_score"] = conflict_score
                merged.append(resolved)
            else:
                row = yahoo or alpha
                if row:
                    item = asdict(row)
                    item["source"] = "yahoo" if yahoo else "alpha_vantage"
                    item["conflict_score"] = 0.0
                    merged.append(item)

        return merged, conflicts

    @staticmethod
    def _variance_pct(a: float, b: float) -> float:
        denom = max(abs(a), abs(b), 1e-9)
        return abs(a - b) / denom

    @staticmethod
    def _median_point(a: CanonicalPricePoint, b: CanonicalPricePoint) -> dict:
        def med(x: float, y: float) -> float:
            return float(np.median([x, y]))

        return {
            "date": a.date,
            "open": med(a.open, b.open),
            "high": med(a.high, b.high),
            "low": med(a.low, b.low),
            "close": med(a.close, b.close),
            "adjusted_close": med(a.adjusted_close, b.adjusted_close),
            "volume": med(a.volume, b.volume),
        }
