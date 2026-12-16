"use client";

import { useCallback, useEffect, useState } from "react";
import { errorMessage } from "@/lib/m4/api";

/** Cập nhật state từ kết quả I/O; bỏ phản hồi cũ khi bộ lọc/token thay đổi. */
export function useM4Resource<T>(loader: (signal: AbortSignal) => Promise<T>) {
  const [state, setState] = useState<{ data: T | null; error: string; loading: boolean; source: typeof loader }>({ data: null, error: "", loading: true, source: loader });
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    loader(controller.signal).then(data => {
      if (!controller.signal.aborted) setState({ data, error: "", loading: false, source: loader });
    }).catch(error => {
      if (!controller.signal.aborted) setState({ data: null, error: errorMessage(error), loading: false, source: loader });
    });
    return () => controller.abort();
  }, [loader, revision]);
  const refresh = useCallback(() => {
    setState(old => ({ ...old, loading: true, error: "" }));
    setRevision(old => old + 1);
  }, []);
  const matches = state.source === loader;
  return { data: matches ? state.data : null, error: matches ? state.error : "", loading: state.loading || !matches, refresh };
}
