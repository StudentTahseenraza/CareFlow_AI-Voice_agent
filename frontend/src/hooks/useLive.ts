import { useCallback, useEffect, useState } from "react";
import { useEvents } from "@/context/EventsContext";

/** Fetch data and transparently refetch whenever the server pushes a booking/cancellation. */
export function useLive<T>(fetcher: () => Promise<T>, deps: unknown[] = []) {
  const { revision } = useEvents();
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  // eslint-disable-next-line react-hooks/exhaustive-deps
  const load = useCallback(
    () =>
      fetcher()
        .then((d) => {
          setData(d);
          setError(null);
        })
        .catch((e) => setError(e.message ?? "Request failed"))
        .finally(() => setLoading(false)),
    deps,
  );

  useEffect(() => {
    void load();
  }, [load, revision]);

  return { data, error, loading, reload: load };
}
