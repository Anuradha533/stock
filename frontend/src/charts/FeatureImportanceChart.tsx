import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

export function FeatureImportanceChart({ data }: { data: Record<string, number> }) {
  const rows = Object.entries(data)
    .map(([name, value]) => ({ name, value }))
    .sort((a, b) => b.value - a.value)
    .slice(0, 12);

  return (
    <div className="h-[260px] rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="mb-2 text-lg font-semibold text-slate-800">Feature Importance</h3>
      <ResponsiveContainer width="100%" height="86%">
        <BarChart data={rows} layout="vertical">
          <CartesianGrid stroke="#e2e8f0" strokeDasharray="3 3" />
          <XAxis type="number" tick={{ fill: '#334155' }} />
          <YAxis width={150} type="category" dataKey="name" tick={{ fill: '#334155', fontSize: 11 }} />
          <Tooltip />
          <Bar dataKey="value" fill="#1e90ff" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
