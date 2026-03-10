import type { MacroPoint } from '../types';
import { num } from '../utils/format';

export function MacroPanel({ data }: { data: MacroPoint[] }) {
  const latest = data[data.length - 1];
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="text-lg font-semibold text-slate-800">Macro Indicators</h3>
      <div className="mt-3 grid grid-cols-2 gap-3">
        <div className="rounded-md bg-slate-100 p-3">
          <p className="text-xs uppercase text-slate-500">CPI</p>
          <p className="text-xl font-semibold text-slate-800">{num(latest?.cpi, 3)}</p>
        </div>
        <div className="rounded-md bg-slate-100 p-3">
          <p className="text-xs uppercase text-slate-500">Fed Rate</p>
          <p className="text-xl font-semibold text-slate-800">{num(latest?.interest_rate, 3)}</p>
        </div>
      </div>
    </div>
  );
}
