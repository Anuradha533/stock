import type { DQ } from '../types';
import { pct } from '../utils/format';

export function DQPanel({ dq }: { dq: DQ | null }) {
  if (!dq) {
    return <div className="rounded-xl border border-slate-200 bg-white p-4 text-slate-500 shadow-sm">Data quality unavailable.</div>;
  }
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="text-lg font-semibold text-slate-800">Data Quality</h3>
      <div className="mt-3 grid grid-cols-2 gap-3 text-sm">
        <div className="rounded bg-slate-100 p-2 text-slate-700">Overall: {pct(dq.overall_score)}</div>
        <div className="rounded bg-slate-100 p-2 text-slate-700">Completeness: {pct(dq.completeness_score)}</div>
        <div className="rounded bg-slate-100 p-2 text-slate-700">Consistency: {pct(dq.consistency_score)}</div>
        <div className="rounded bg-slate-100 p-2 text-slate-700">Timeliness: {pct(dq.timeliness_score)}</div>
      </div>
    </div>
  );
}
