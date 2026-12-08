import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import { api } from "../api/client";
import type { MeResponse } from "../api/types";

export function useMe() {
  return useQuery<MeResponse>({
    queryKey: ["me"],
    queryFn: api.me,
    retry: false,
  });
}

export function ProtectedRoute({
  children,
}: {
  children: ReactNode;
}) {
  const location = useLocation();
  const me = useMe();

  if (me.isLoading) {
    return (
      <div className="boot-screen" role="status">
        <div className="boot-screen__mark">问</div>
        <p>正在打开经问…</p>
      </div>
    );
  }

  if (me.isError) {
    return <Navigate replace to={`/login?returnTo=${encodeURIComponent(location.pathname)}`} />;
  }

  return children;
}

export function safeReturnTo(value: string | null): string {
  if (!value || !value.startsWith("/app/") || value.startsWith("//")) return "/app";
  return value;
}
