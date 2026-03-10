import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

export function RSIChart({ data }: { data: Array<{ date: string; rsi: number }> }) {
  return (
    <div className="h-[220px] rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="mb-2 text-lg font-semibold text-slate-800">RSI</h3>
      <ResponsiveContainer width="100%" height="86%">
        <LineChart data={data}>
          <CartesianGrid stroke="#e2e8f0" strokeDasharray="3 3" />
          <XAxis dataKey="date" tick={{ fill: '#334155', fontSize: 11 }} />
          <YAxis domain={[0, 100]} tick={{ fill: '#334155' }} />
          <Tooltip />
          <ReferenceLine y={70} stroke="#ee4266" strokeDasharray="5 5" />
          <ReferenceLine y={30} stroke="#4ecdc4" strokeDasharray="5 5" />
          <Line type="monotone" dataKey="rsi" stroke="#f6ae2d" dot={false} strokeWidth={2} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
