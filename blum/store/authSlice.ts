import { createAsyncThunk, createSlice } from "@reduxjs/toolkit";
import {
  api,
  ApiError,
  BrokerAccount,
  clearStoredTokens,
  getStoredTokens,
  setStoredTokens,
  UserMe,
} from "@/lib/api";

export interface AuthState {
  user: UserMe | null;
  brokers: BrokerAccount[];
  brokerError: string | null;
  loading: boolean;
}

const initialState: AuthState = {
  user: null,
  brokers: [],
  brokerError: null,
  loading: true,
};

export const fetchBrokerAccountsThunk = createAsyncThunk<
  BrokerAccount[],
  void,
  { rejectValue: string }
>("auth/fetchBrokers", async (_, { rejectWithValue }) => {
  try {
    return await api.listBrokerAccounts();
  } catch (err) {
    return rejectWithValue(
      err instanceof ApiError
        ? err.message
        : "Unable to load broker connection status"
    );
  }
});

export const bootstrapAuthThunk = createAsyncThunk<
  UserMe | null,
  void,
  { rejectValue: { invalidSession: boolean } }
>("auth/bootstrap", async (_, { dispatch, rejectWithValue }) => {
  const { accessToken } = getStoredTokens();
  if (!accessToken) {
    return null;
  }

  try {
    const me = await api.getMe();
    await dispatch(fetchBrokerAccountsThunk());
    return me;
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      clearStoredTokens();
      return rejectWithValue({ invalidSession: true });
    }
    return rejectWithValue({ invalidSession: false });
  }
});

export const refreshAuthThunk = createAsyncThunk<
  UserMe | null,
  void,
  { rejectValue: { invalidSession: boolean } }
>("auth/refresh", async (_, { dispatch, rejectWithValue }) => {
  const { accessToken } = getStoredTokens();
  if (!accessToken) {
    return null;
  }

  try {
    const me = await api.getMe();
    await dispatch(fetchBrokerAccountsThunk());
    return me;
  } catch (err) {
    if (err instanceof ApiError && err.status === 401) {
      clearStoredTokens();
      return rejectWithValue({ invalidSession: true });
    }
    return rejectWithValue({ invalidSession: false });
  }
});

export const loginWithCredentialsThunk = createAsyncThunk<
  void,
  { email: string; password: string }
>("auth/login", async ({ email, password }, { dispatch }) => {
  const tokens = await api.login({ email, password });
  setStoredTokens(tokens.access_token, tokens.refresh_token);
  await dispatch(refreshAuthThunk()).unwrap();
});

export const logoutThunk = createAsyncThunk("auth/logout", async () => {
  await api.logout();
});

const authSlice = createSlice({
  name: "auth",
  initialState,
  reducers: {
    invalidateAuth(state) {
      state.user = null;
      state.brokers = [];
      state.brokerError = null;
      state.loading = false;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(bootstrapAuthThunk.fulfilled, (state, action) => {
        state.user = action.payload;
        if (!action.payload) {
          state.brokers = [];
          state.brokerError = null;
        }
        state.loading = false;
      })
      .addCase(bootstrapAuthThunk.rejected, (state, action) => {
        if (action.payload?.invalidSession) {
          state.user = null;
          state.brokers = [];
          state.brokerError = null;
        }
        state.loading = false;
      })
      .addCase(refreshAuthThunk.fulfilled, (state, action) => {
        state.user = action.payload;
        if (!action.payload) {
          state.brokers = [];
          state.brokerError = null;
        }
        state.loading = false;
      })
      .addCase(refreshAuthThunk.rejected, (state, action) => {
        if (action.payload?.invalidSession) {
          state.user = null;
          state.brokers = [];
          state.brokerError = null;
        }
        state.loading = false;
      })
      .addCase(fetchBrokerAccountsThunk.fulfilled, (state, action) => {
        state.brokers = action.payload;
        state.brokerError = null;
      })
      .addCase(fetchBrokerAccountsThunk.rejected, (state, action) => {
        state.brokerError =
          action.payload ?? "Unable to load broker connection status";
      })
      .addCase(logoutThunk.fulfilled, (state) => {
        state.user = null;
        state.brokers = [];
        state.brokerError = null;
        state.loading = false;
      })
      .addCase(logoutThunk.rejected, (state) => {
        state.user = null;
        state.brokers = [];
        state.brokerError = null;
        state.loading = false;
      });
  },
});

export const { invalidateAuth } = authSlice.actions;
export default authSlice.reducer;
