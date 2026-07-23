"use client";

import { useQuery } from "@tanstack/react-query";

import { getAdminHealth } from "@/services/admin-health-service";

export function useAdminHealth() {
  return useQuery({
    queryKey: ["admin-health"],
    queryFn: getAdminHealth,
    retry: false,
    refetchInterval: 30_000,
  });
}
