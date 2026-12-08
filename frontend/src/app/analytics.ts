type EventValue = string | number | boolean | null;

type QueuedEvent = {
  name: string;
  properties: Record<string, EventValue>;
  occurred_at: string;
};

const MAX_BATCH = 20;
const queue: QueuedEvent[] = [];
let flushTimer: number | null = null;

function scheduleFlush() {
  if (flushTimer !== null) return;
  flushTimer = window.setTimeout(() => {
    flushTimer = null;
    void flushEvents();
  }, 500);
}

export function trackEvent(
  name: string,
  properties: Record<string, EventValue> = {},
) {
  if (typeof window === "undefined" || import.meta.env.MODE === "test") return;
  queue.push({
    name,
    properties,
    occurred_at: new Date().toISOString(),
  });
  scheduleFlush();
}

export async function flushEvents() {
  if (typeof window === "undefined" || queue.length === 0) return;
  const events = queue.splice(0, MAX_BATCH);
  try {
    await fetch("/api/v1/events/batch", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ events }),
      keepalive: true,
    });
  } catch {
    // Analytics must never block or interrupt the product workflow.
  } finally {
    if (queue.length > 0) scheduleFlush();
  }
}

if (typeof window !== "undefined") {
  window.addEventListener("pagehide", () => {
    void flushEvents();
  });
}
