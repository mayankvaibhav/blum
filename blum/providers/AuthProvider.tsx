"use client";

import { useCallback, useEffect } from "react";
import { Provider } from "react-redux";
import { subscribeAuthInvalidated } from "@/lib/api";
import { appStore, useAppDispatch, useAppSelector } from "@/store";
import {
  bootstrapAuthThunk,
  fetchBrokerAccountsThunk,
  invalidateAuth,
  loginWithCredentialsThunk,
  logoutThunk,
  refreshAuthThunk,
} from "@/store/authSlice";

function AuthBootstrap({ children }: { children: React.ReactNode }) {
  const dispatch = useAppDispatch();

  useEffect(() => {
    const unsubscribe = subscribeAuthInvalidated(() => {
      dispatch(invalidateAuth());
    });
    void dispatch(bootstrapAuthThunk());
    return unsubscribe;
  }, [dispatch]);

  return <>{children}</>;
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  return (
    <Provider store={appStore}>
      <AuthBootstrap>{children}</AuthBootstrap>
    </Provider>
  );
}

export function useAuth() {
  const dispatch = useAppDispatch();
  const { user, brokers, brokerError, loading } = useAppSelector(
    (state) => state.auth
  );

  const refreshAuth = useCallback(async () => {
    await dispatch(refreshAuthThunk());
  }, [dispatch]);

  const refreshBrokers = useCallback(async () => {
    await dispatch(fetchBrokerAccountsThunk());
  }, [dispatch]);

  const loginWithCredentials = useCallback(
    async (email: string, password: string) => {
      await dispatch(loginWithCredentialsThunk({ email, password })).unwrap();
    },
    [dispatch]
  );

  const logout = useCallback(async () => {
    await dispatch(logoutThunk());
  }, [dispatch]);

  return {
    user,
    brokers,
    brokerError,
    loading,
    isAuthenticated: Boolean(user),
    refreshAuth,
    refreshBrokers,
    loginWithCredentials,
    logout,
  };
}
