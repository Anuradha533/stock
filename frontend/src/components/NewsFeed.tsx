import type { NewsItem } from '../types';

export function NewsFeed({ items }: { items: NewsItem[] }) {
  return (
    <div className="h-[420px] overflow-y-auto rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="mb-3 text-lg font-semibold text-slate-800">Latest News</h3>
      <div className="space-y-3">
        {items.slice(0, 25).map((item) => (
          <article key={`${item.headline}-${item.published_at}`} className="rounded-md border border-slate-200 bg-slate-50 p-3">
            <p className="text-sm font-semibold text-slate-800">{item.headline}</p>
            {item.summary && <p className="mt-1 text-xs text-slate-600 line-clamp-3">{item.summary}</p>}
            <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
              <span>{new Date(item.published_at).toLocaleString()}</span>
              {item.url && (
                <a className="text-blue-600 hover:underline" href={item.url} target="_blank" rel="noreferrer">
                  Open
                </a>
              )}
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
