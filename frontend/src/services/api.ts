import axios, { AxiosError, InternalAxiosRequestConfig } from "axios";
import type {
  AnalyticsOverview,
  ChatResponse,
  ChatSessionItem,
  Department,
  DepartmentStats,
  Employee,
  EmployeeCreateInput,
  HRPolicy,
  JoiningTrendPoint,
  LeaveBalance,
  LeaveRequest,
  LeaveUtilisation,
  OnboardingChecklist,
  OnboardingTask,
  PolicyAnswer,
  Role,
  TokenPair,
  User,
} from "../types";

interface RetryableConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

export const apiClient = axios.create({
  baseURL: "/api",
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

let refreshPromise: Promise<string | null> | null = null;

async function performTokenRefresh(): Promise<string | null> {
  const refreshToken = localStorage.getItem("hr_refresh_token");
  if (!refreshToken) return null;
  try {
    const { data } = await axios.post<TokenPair>(
      `/api/auth/refresh?refresh_token=${encodeURIComponent(refreshToken)}`
    );
    localStorage.setItem("hr_access_token", data.access_token);
    localStorage.setItem("hr_refresh_token", data.refresh_token);
    return data.access_token;
  } catch {
    localStorage.removeItem("hr_access_token");
    localStorage.removeItem("hr_refresh_token");
    return null;
  }
}

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as RetryableConfig | undefined;
    if (error.response?.status === 401 && original && !original._retry) {
      original._retry = true;
      if (!refreshPromise) {
        refreshPromise = performTokenRefresh().finally(() => {
          refreshPromise = null;
        });
      }
      const newAccess = await refreshPromise;
      if (newAccess) {
        original.headers.Authorization = `Bearer ${newAccess}`;
        return apiClient(original);
      }
      if (window.location.pathname !== "/login") {
        window.location.assign("/login");
      }
    }
    return Promise.reject(error);
  }
);

export const authApi = {
  login: async (email: string, password: string): Promise<TokenPair> => {
    const { data } = await apiClient.post<TokenPair>("/auth/login", { email, password });
    return data;
  },
  register: async (email: string, password: string, role: Role = "EMPLOYEE"): Promise<TokenPair> => {
    const { data } = await apiClient.post<TokenPair>("/auth/register", { email, password, role });
    return data;
  },
  logout: async (): Promise<void> => {
    const rt = localStorage.getItem("hr_refresh_token");
    if (rt) {
      await apiClient.post(`/auth/logout?refresh_token=${encodeURIComponent(rt)}`);
    }
  },
  me: async (): Promise<User> => {
    const { data } = await apiClient.get<User>("/auth/me");
    return data;
  },
  listUsers: async (): Promise<User[]> => {
    const { data } = await apiClient.get<User[]>("/auth/users");
    return data;
  },
  updateUserRole: async (userId: string, role: Role, is_active?: boolean): Promise<User> => {
    const { data } = await apiClient.patch<User>(`/auth/users/${userId}/role`, {
      role,
      is_active,
    });
    return data;
  },
};

export const employeesApi = {
  list: async (params?: {
    department?: string;
    designation?: string;
    status?: string;
    q?: string;
    limit?: number;
  }) => {
    const { data } = await apiClient.get<{ items: Employee[]; total: number }>("/employees", {
      params,
    });
    return data;
  },
  get: async (empId: string): Promise<Employee> => {
    const { data } = await apiClient.get<Employee>(`/employees/${empId}`);
    return data;
  },
  create: async (payload: EmployeeCreateInput): Promise<Employee> => {
    const { data } = await apiClient.post<Employee>("/employees", payload);
    return data;
  },
  update: async (empId: string, payload: Partial<EmployeeCreateInput> & { status?: string }): Promise<Employee> => {
    const { data } = await apiClient.put<Employee>(`/employees/${empId}`, payload);
    return data;
  },
  remove: async (empId: string): Promise<Employee> => {
    const { data } = await apiClient.delete<Employee>(`/employees/${empId}`);
    return data;
  },
  listDepartments: async (): Promise<Department[]> => {
    const { data } = await apiClient.get<Department[]>("/employees/departments");
    return data;
  },
};

export const leavesApi = {
  balance: async (empId: string): Promise<LeaveBalance> => {
    const { data } = await apiClient.get<LeaveBalance>(`/leaves/balance/${empId}`);
    return data;
  },
  list: async (params?: { status?: string; employee_id?: string }): Promise<LeaveRequest[]> => {
    const { data } = await apiClient.get<LeaveRequest[]>("/leaves", { params });
    return data;
  },
  apply: async (payload: {
    employee_id: string;
    leave_type: "CASUAL" | "SICK" | "EARNED";
    start_date: string;
    end_date: string;
    reason?: string;
  }): Promise<LeaveRequest> => {
    const { data } = await apiClient.post<LeaveRequest>("/leaves", payload);
    return data;
  },
  approve: async (leaveId: string, note?: string): Promise<LeaveRequest> => {
    const { data } = await apiClient.post<LeaveRequest>(`/leaves/${leaveId}/approve`, { note });
    return data;
  },
  reject: async (leaveId: string, note?: string): Promise<LeaveRequest> => {
    const { data } = await apiClient.post<LeaveRequest>(`/leaves/${leaveId}/reject`, { note });
    return data;
  },
  cancel: async (leaveId: string, note?: string): Promise<LeaveRequest> => {
    const { data } = await apiClient.post<LeaveRequest>(`/leaves/${leaveId}/cancel`, { note });
    return data;
  },
};

export const analyticsApi = {
  overview: async (): Promise<AnalyticsOverview> => {
    const { data } = await apiClient.get<AnalyticsOverview>("/analytics/overview");
    return data;
  },
  departments: async (): Promise<DepartmentStats[]> => {
    const { data } = await apiClient.get<DepartmentStats[]>("/analytics/departments");
    return data;
  },
  leaveUtilisation: async (period?: string): Promise<LeaveUtilisation> => {
    const { data } = await apiClient.get<LeaveUtilisation>("/analytics/leaves", {
      params: period ? { period } : undefined,
    });
    return data;
  },
  joiningTrends: async (): Promise<JoiningTrendPoint[]> => {
    const { data } = await apiClient.get<JoiningTrendPoint[]>("/analytics/joining-trends");
    return data;
  },
};

export const onboardingApi = {
  getChecklist: async (empId: string): Promise<OnboardingChecklist> => {
    const { data } = await apiClient.get<OnboardingChecklist>(`/onboarding/${empId}`);
    return data;
  },
  addTask: async (
    empId: string,
    payload: {
      task_name: string;
      category: "DOCUMENTS" | "EQUIPMENT" | "TRAINING" | "ACCESS";
      due_date?: string;
    }
  ): Promise<OnboardingTask[]> => {
    const { data } = await apiClient.post<OnboardingTask[]>(`/onboarding/${empId}/tasks`, payload);
    return data;
  },
  completeTask: async (taskId: string): Promise<OnboardingTask> => {
    const { data } = await apiClient.post<OnboardingTask>(`/onboarding/tasks/${taskId}/complete`);
    return data;
  },
};

export const policiesApi = {
  list: async (): Promise<HRPolicy[]> => {
    const { data } = await apiClient.get<HRPolicy[]>("/policies");
    return data;
  },
  upload: async (title: string, category: string, file: File): Promise<HRPolicy> => {
    const formData = new FormData();
    formData.append("title", title);
    formData.append("category", category);
    formData.append("file", file);
    const { data } = await apiClient.post<HRPolicy>("/policies/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },
  ask: async (question: string, topK = 3): Promise<PolicyAnswer> => {
    const { data } = await apiClient.post<PolicyAnswer>("/ai/ask-policy", {
      question,
      top_k: topK,
    });
    return data;
  },
};

export const aiApi = {
  chat: async (payload: {
    message: string;
    history?: Record<string, unknown>[];
    session_id?: string;
    confirmed?: boolean;
  }): Promise<ChatResponse> => {
    const { data } = await apiClient.post<ChatResponse>("/ai/chat", payload);
    return data;
  },
  sessions: async (): Promise<ChatSessionItem[]> => {
    const { data } = await apiClient.get<ChatSessionItem[]>("/ai/sessions");
    return data;
  },
};
