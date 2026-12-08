import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";

const MAX_CACHED_QUERIES = 80;

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      gcTime: 5 * 60_000,
      retry: (failureCount, error) => {
        if (error instanceof Error && "status" in error && error.status === 401) return false;
        return failureCount < 1;
      },
      refetchOnWindowFocus: false,
      refetchOnReconnect: true,
    },
  },
});

let pruneScheduled = false;

function pruneQueryCache() {
  const queries = queryClient.getQueryCache().getAll();
  const removable = queries
    .filter((query) => query.getObserversCount() === 0)
    .sort((left, right) => left.state.dataUpdatedAt - right.state.dataUpdatedAt);
  const excess = removable.slice(0, Math.max(0, queries.length - MAX_CACHED_QUERIES));
  for (const query of excess) {
    queryClient.removeQueries({ queryKey: query.queryKey, exact: true });
  }
  pruneScheduled = false;
}

queryClient.getQueryCache().subscribe((event) => {
  if (event.type !== "added" || pruneScheduled) return;
  if (queryClient.getQueryCache().getAll().length <= MAX_CACHED_QUERIES) return;
  pruneScheduled = true;
  if ("requestIdleCallback" in window) {
    window.requestIdleCallback(pruneQueryCache, { timeout: 2_000 });
  } else {
    globalThis.setTimeout(pruneQueryCache, 500);
  }
});

export function AppProviders({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>;
}
