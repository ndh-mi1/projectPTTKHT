export function ModulePlaceholder({
  moduleCode,
  title,
  description,
  ownerHint,
}: {
  moduleCode: string;
  title: string;
  description: string;
  ownerHint: string;
}) {
  return (
    <div className="mx-auto max-w-4xl rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
      <div className="mb-3 inline-flex items-center rounded-md bg-amber-100 px-2.5 py-1 text-xs font-semibold text-amber-800">
        {moduleCode}
      </div>
      <h1 className="text-2xl font-bold text-slate-900">{title}</h1>
      <p className="mt-2 text-sm text-slate-600">{description}</p>
      <div className="mt-5 rounded-lg border border-dashed border-slate-300 bg-slate-50 p-4 text-xs text-slate-500">
        Khung giao diện đã sẵn sàng. Thành viên phụ trách: <strong className="text-slate-700">{ownerHint}</strong>
      </div>
    </div>
  );
}
