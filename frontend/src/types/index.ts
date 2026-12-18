export type Role = "admin" | "hr_manager" | "manager" | "employee";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface Department {
  id: number;
  name: string;
  code: string;
  description?: string | null;
  budget: number;
  created_at: string;
}

export interface Employee {
  id: number;
  user_id?: number | null;
  employee_code: string;
  first_name: string;
  last_name: string;
  email: string;
  phone?: string | null;
  title: string;
  department_id?: number | null;
  manager_id?: number | null;
  employment_type: "full_time" | "part_time" | "contractor" | "intern";
  status: "active" | "on_leave" | "terminated";
  hire_date: string;
  salary: number;
  location: string;
  department?: Department | null;
  created_at: string;
  updated_at: string;
}

export interface EmployeeCreateInput {
  employee_code: string;
  first_name: string;
  last_name: string;
  email: string;
  phone?: string;
  title: string;
  department_id?: number | null;
  employment_type: "full_time" | "part_time" | "contractor" | "intern";
  status: "active" | "on_leave" | "terminated";
  hire_date: string;
  salary: number;
  location: string;
}

export interface LeaveBalance {
  id: number;
  employee_id: number;
  leave_type: string;
  year: number;
  total_days: number;
  used_days: number;
  remaining_days: number;
}

export interface LeaveRequest {
  id: number;
  employee_id: number;
  leave_type: "annual" | "sick" | "parental" | "unpaid";
  start_date: string;
  end_date: string;
  days_count: number;
  reason?: string | null;
  status: "pending" | "approved" | "rejected" | "cancelled";
  reviewed_by?: number | null;
  reviewer_comment?: string | null;
  reviewed_at?: string | null;
  created_at: string;
  employee_name?: string | null;
}

export interface AnalyticsOverview {
  metrics: {
    total_employees: number;
    active_employees: number;
    on_leave_employees: number;
    pending_leave_requests: number;
    new_hires_last_30_days: number;
    average_tenure_months: number;
    onboarding_completion_rate: number;
  };
  departments: {
    department_id: number;
    department_name: string;
    department_code: string;
    headcount: number;
    avg_salary: number;
    budget: number;
  }[];
  leave_trends: {
    month: string;
    approved_days: number;
    pending_requests: number;
    rejected_requests: number;
  }[];
}

export interface HRPolicy {
  id: number;
  title: string;
  slug: string;
  category: string;
  summary: string;
  content: string;
  version: string;
  is_active: boolean;
  updated_by?: string | null;
  created_at: string;
  updated_at: string;
}

export interface PolicySearchResult {
  policy: HRPolicy;
  score: number;
  snippet: string;
}

export interface OnboardingTask {
  id: number;
  employee_id: number;
  title: string;
  description?: string | null;
  category: string;
  status: "pending" | "in_progress" | "completed";
  assigned_to?: string | null;
  due_date?: string | null;
  completed_at?: string | null;
  created_at: string;
}

export interface ToolExecutionResult {
  tool_name: string;
  arguments: Record<string, unknown>;
  result: unknown;
  success: boolean;
}

export interface ChatMessageItem {
  id?: number;
  role: "user" | "assistant";
  content: string;
  tool_calls?: ToolExecutionResult[];
  citations?: string[];
  created_at?: string;
}

export interface ChatSession {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface ChatResponse {
  session_id: number;
  session_title: string;
  reply: string;
  intent: string;
  tool_results: ToolExecutionResult[];
  citations: string[];
}
