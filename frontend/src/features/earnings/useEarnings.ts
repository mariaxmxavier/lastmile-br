"use client";

import { useCallback, useEffect, useState } from "react";
import { api } from "../../api/client";
import { forPeriod, type EarningsResponse, type Period } from "./model";

interface EarningsState {
  data: EarningsResponse | null;
  loading: boolean;
  failed: boolean;
}

/** Loads earnings for a period and reloads whenever the period changes. */
export function useEarnings(period: Period) {
  const [state, setState] = useState<EarningsState>({ data: null, loading: true, failed: false });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setState((previous) => ({ ...previous, loading: true, failed: false }));
    api
      .getEarnings({ period })
      .then((response) => {
        if (!cancelled) setState({ data: forPeriod(response, period), loading: false, failed: false });
      })
      .catch(() => {
        if (!cancelled) setState({ data: null, loading: false, failed: true });
      });
    return () => {
      cancelled = true;
    };
  }, [period, attempt]);

  const retry = useCallback(() => setAttempt((n) => n + 1), []);
  return { ...state, retry };
}
