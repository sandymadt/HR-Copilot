export type Role = "ADMIN" | "HR_MANAGER" | "HR_EXECUTIVE" | "EMPLOYEE";

export const ROLE_RANK: Record<Role, number> = {
  EMPLOYEE: 1,
  HR_EXECUTIVE: 2,
  HR_MANAGER: 3,
  ADMIN: 4,
};

export interface User {
  id: string;
  email: string;
  role: Role;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
  user: User;
}

export interface Department {
  id: string;
  name: string;
  description?: string | null;
  created_at: string;
}

export interface Employee {
  id: string;
  emp_id: string;
  user_id?: string | null;
  full_name: string;
  email: string;
  department_id: string;
  department_name?: string | null;
  designation: string;
  joining_date: string;
  manager_id?: string | null;
  status: "ACTIVE" | "ON_LEAVE" | "TERMINATED";
  created_at: string;
  updated_at: string;
}

export interface EmployeeCreateInput {
  emp_id: string;
  full_name: string;
  email: string;
  department_id: string;
  designation: string;
  joining_date: string;
}

export interface LeaveBalance {
  employee_id: string;
  emp_id: string;
  year: number;
  casual_total: number;
  casual_used: number;
  casual_remaining: number;
  sick_total: number;
  sick_used: number;
  sick_remaining: number;
  earned_total: number;
  earned_used: number;
  earned_remaining: number;
}

export interface LeaveRequest {
  id: string;
  employee_id: string;
  emp_id?: string | null;
  employee_name?: string | null;
  leave_type: "CASUAL" | "SICK" | "EARNED";
  start_date: string;
  end_date: string;
  days: number;
  status: "PENDING" | "APPROVED" | "REJECTED" | "CANCELLED";
  reason?: string | null;
  approved_by?: string | null;
  created_at: string;
  updated_at: string;
}

export interface AnalyticsOverview {
  total_employees: number;
  active_employees: number;
  on_leave_employees: number;
  terminated_employees: number;
  pending_leave_approvals: number;
  department_count: number;
}

export interface DepartmentStats {
  department_id: string;
  department_name: string;
  headcount: number;
  active_count: number;
  on_leave_count: number;
}

export interface LeaveUtilisation {
  period: string;
  total_requests: number;
  approved_requests: number;
  approved_days: number;
  pending_requests: number;
  rejected_requests: number;
}

export interface JoiningTrendPoint {
  month: string;
  hires: number;
}

export interface HRPolicy {
  id: string;
  title: string;
  category: string;
  content: string;
  file_path?: string | null;
  created_at: string;
}

export interface PolicyResult {
  policy_id: string;
  title: string;
  category: string;
  snippet: string;
  score: number;
}

export interface PolicyAnswer {
  answer: string;
  in_knowledge_base: boolean;
  sources: PolicyResult[];
}

export interface OnboardingTask {
  id: string;
  employee_id: string;
  task_name: string;
  category: "DOCUMENTS" | "EQUIPMENT" | "TRAINING" | "ACCESS";
  due_date?: string | null;
  completed: boolean;
  completed_at?: string | null;
  notes?: string | null;
  created_at: string;
}

export interface OnboardingChecklist {
  employee_id: string;
  emp_id: string;
  employee_name: string;
  total: number;
  completed: number;
  completion_pct: number;
  tasks: OnboardingTask[];
}

export interface ToolResult {
  tool_name: string;
  arguments: Record<string, unknown>;
  success: boolean;
  result: unknown;
}

export interface PendingAction {
  id: string;
  name: string;
  arguments: Record<string, unknown>;
}

export interface ChatResponse {
  response: string;
  tool_results: ToolResult[];
  needs_confirmation: boolean;
  pending_actions: PendingAction[];
  session_id: string;
  suggested_questions: string[];
}

export interface ChatMessageItem {
  role: "user" | "assistant";
  content: string;
  tool_calls?: PendingAction[];
  tool_results?: ToolResult[];
  pending_confirmation?: boolean;
}

export interface ChatSessionItem {
  id: string;
  title: string;
  messages: ChatMessageItem[];
  created_at: string;
  updated_at: string;
}
