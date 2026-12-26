import { useQueryClient } from "@tanstack/react-query";
import { createContext, use, useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import { authApi } from "@/services/api";
import { mayHaveSession, refreshSession, setAccessToken, setSessionLostHandler } from "@/services/http";
import type { Session, User } from "@/types/api";

interface AuthValue {
  user: User | null;
  /** True while an earlier session is being restored after a page load. */
  isRestoring: boolean;
  startSession: (session: Session) => void;
  setUser: (user: User) => void;
  signOut: () => Promise<void>;
  /** Forget the session locally, for example after the account was deleted. */
  clearSession: () => void;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [user, setUser] = useState<User | null>(null);
  const [isRestoring, setRestoring] = useState(mayHaveSession);

  const clearSession = useCallback(() => {
    setAccessToken(null);
    setUser(null);
    queryClient.clear(); // nothing personal may survive into the next session
  }, [queryClient]);

  const startSession = useCallback(
    (session: Session) => {
      setAccessToken(session.access_token);
      setUser(session.user);
      void queryClient.invalidateQueries();
    },
    [queryClient],
  );

  useEffect(() => {
    setSessionLostHandler(clearSession);
    if (!mayHaveSession()) return;
    let active = true;
    void refreshSession().then((session) => {
      if (!active) return;
      setUser(session?.user ?? null);
      setRestoring(false);
    });
    return () => {
      active = false;
    };
  }, [clearSession]);

  const signOut = useCallback(async () => {
    await authApi.logout().catch(() => undefined);
    clearSession();
  }, [clearSession]);

  const value = useMemo(
    () => ({ user, isRestoring, startSession, setUser, signOut, clearSession }),
    [user, isRestoring, startSession, signOut, clearSession],
  );
  return <AuthContext value={value}>{children}</AuthContext>;
}

export function useAuth(): AuthValue {
  const value = use(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
