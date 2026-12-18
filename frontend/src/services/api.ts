import axios from "axios";
import type {
  AnalyticsOverview,
  ChatMessageItem,
  ChatResponse,
  ChatSession,
  Department,
  Employee,
  EmployeeCreateInput,
  HRPolicy,
  LeaveBalance,
  LeaveRequest,
  OnboardingTask,
  PolicySearchResult,
  TokenResponse,
  User,
} from "../types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("hr_access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("hr_access_token");
      localStorage.removeItem("hr_refresh_token");
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  login: async (email: string, password: string): Promise<TokenResponse> => {
    const { data } = await apiClient.post<TokenResponse>("/auth/login", { email, password });
    return data;
  },
  register: async (email: string, password: string, full_name: string): Promise<TokenResponse> => {
    const { data } = await apiClient.post<TokenResponse>("/auth/register", {
      email,
      password,
      full_name,
    });
    return data;
  },
  me: async (): Promise<User> => {
    const { data } = await apiClient.get<User>("/auth/me");
    return data;
  },
  listUsers: async (): Promise<User[]> => {
    const { data } = await apiClient.get<User[]>("/auth/users");
    return data;
  },
};

export const employeesApi = {
  list: async (params?: { q?: string; department_id?: number; status?: string }) => {
    const { data } = await apiClient.get<{ items: Employee[]; total: number }>("/employees", {
      params,
    });
    return data;
  },
  create: async (payload: EmployeeCreateInput): Promise<Employee> => {
    const { data } = await apiClient.post<Employee>("/employees", payload);
    return data;
  },
  update: async (id: number, payload: Partial<EmployeeCreateInput>): Promise<Employee> => {
    const { data } = await apiClient.patch<Employee>(`/employees/${id}`, payload);
    return data;
  },
  remove: async (id: number): Promise<void> => {
    await apiClient.delete(`/employees/${id}`);
  },
  listDepartments: async (): Promise<Department[]> => {
    const { data } = await apiClient.get<Department[]>("/employees/departments");
    return data;
  },
};

export const leavesApi = {
  balances: async (employeeId?: number): Promise<LeaveBalance[]> => {
    const { data } = await apiClient.get<LeaveBalance[]>("/leaves/balances", {
      params: employeeId ? { employee_id: employeeId } : undefined,
    });
    return data;
  },
  list: async (status?: string): Promise<LeaveRequest[]> => {
    const { data } = await apiClient.get<LeaveRequest[]>("/leaves", {
      params: status ? { status } : undefined,
    });
    return data;
  },
  apply: async (payload: {
    leave_type: string;
    start_date: string;
    end_date: string;
    reason?: string;
  }): Promise<LeaveRequest> => {
    const { data } = await apiClient.post<LeaveRequest>("/leaves", payload);
    return data;
  },
  review: async (
    requestId: number,
    status: "approved" | "rejected" | "cancelled",
    comment?: string
  ): Promise<LeaveRequest> => {
    const { data } = await apiClient.patch<LeaveRequest>(`/leaves/${requestId}/review`, {
      status,
      comment,
    });
    return data;
  },
};

export const analyticsApi = {
  overview: async (refresh = false): Promise<AnalyticsOverview> => {
    const { data } = await apiClient.get<AnalyticsOverview>("/analytics/overview", {
      params: { refresh },
    });
    return data;
  },
};

export const policiesApi = {
  list: async (category?: string): Promise<HRPolicy[]> => {
    const { data } = await apiClient.get<HRPolicy[]>("/policies", {
      params: category ? { category } : undefined,
    });
    return data;
  },
  search: async (q: string): Promise<PolicySearchResult[]> => {
    const { data } = await apiClient.get<PolicySearchResult[]>("/policies/search", {
      params: { q },
    });
    return data;
  },
  create: async (payload: {
    title: string;
    category: string;
    summary: string;
    content: string;
    version?: string;
  }): Promise<HRPolicy> => {
    const { data } = await apiClient.post<HRPolicy>("/policies", payload);
    return data;
  },
};

export const onboardingApi = {
  list: async (employeeId?: number): Promise<OnboardingTask[]> => {
    const { data } = await apiClient.get<OnboardingTask[]>("/onboarding/tasks", {
      params: employeeId ? { employee_id: employeeId } : undefined,
    });
    return data;
  },
  updateStatus: async (
    taskId: number,
    status: "pending" | "in_progress" | "completed"
  ): Promise<OnboardingTask> => {
    const { data } = await apiClient.patch<OnboardingTask>(`/onboarding/tasks/${taskId}`, {
      status,
    });
    return data;
  },
};

export const aiApi = {
  chat: async (message: string, sessionId?: number): Promise<ChatResponse> => {
    const { data } = await apiClient.post<ChatResponse>("/ai/chat", {
      message,
      session_id: sessionId,
    });
    return data;
  },
  sessions: async (): Promise<ChatSession[]> => {
    const { data } = await apiClient.get<ChatSession[]>("/ai/sessions");
    return data;
  },
  messages: async (sessionId: number): Promise<ChatMessageItem[]> => {
    const { data } = await apiClient.get<ChatMessageItem[]>(
      `/ai/sessions/${sessionId}/messages`
    );
    return data;
  },
};
