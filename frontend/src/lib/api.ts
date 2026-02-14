const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

class ApiClient {
  private token: string | null = null;

  setToken(token: string) {
    this.token = token;
    if (typeof window !== 'undefined') {
      localStorage.setItem('token', token);
    }
  }

  getToken(): string | null {
    if (!this.token && typeof window !== 'undefined') {
      this.token = localStorage.getItem('token');
    }
    return this.token;
  }

  clearToken() {
    this.token = null;
    if (typeof window !== 'undefined') {
      localStorage.removeItem('token');
      localStorage.removeItem('student_id');
    }
  }

  private async request<T>(path: string, options: RequestInit = {}): Promise<T> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      ...((options.headers as Record<string, string>) || {}),
    };

    const token = this.getToken();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    const res = await fetch(`${API_BASE}${path}`, {
      ...options,
      headers,
    });

    if (!res.ok) {
      const error = await res.json().catch(() => ({ detail: 'Unknown error' }));
      throw new Error(error.detail || `API Error: ${res.status}`);
    }

    return res.json();
  }

  // Auth
  async register(username: string, email: string, password: string, fullName?: string) {
    const data = await this.request<{ access_token: string; student_id: string }>('/api/auth/register', {
      method: 'POST',
      body: JSON.stringify({ username, email, password, full_name: fullName }),
    });
    this.setToken(data.access_token);
    if (typeof window !== 'undefined') localStorage.setItem('student_id', data.student_id);
    return data;
  }

  async login(username: string, password: string) {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);

    const res = await fetch(`${API_BASE}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: formData,
    });

    if (!res.ok) throw new Error('Invalid credentials');

    const data = await res.json();
    this.setToken(data.access_token);
    if (typeof window !== 'undefined') localStorage.setItem('student_id', data.student_id);
    return data;
  }

  async getProfile() {
    return this.request<any>('/api/auth/me');
  }

  // Diagnostic
  async getDiagnosticQuestions() {
    return this.request<{ questions: any[] }>('/api/diagnostic/questions');
  }

  async submitDiagnostic(answers: any[], totalTime: number) {
    return this.request<any>('/api/diagnostic/submit', {
      method: 'POST',
      body: JSON.stringify({ answers, total_time_seconds: totalTime }),
    });
  }

  // Tasks
  async generateTask(domain?: string, difficulty?: number, focusSkills?: string[]) {
    return this.request<any>('/api/tasks/generate', {
      method: 'POST',
      body: JSON.stringify({
        domain: domain || null,
        difficulty_override: difficulty || null,
        focus_skills: focusSkills || null,
      }),
    });
  }

  async submitTask(taskId: string, answer: string, reasoningSteps: any[], timeSpent: number) {
    return this.request<any>('/api/tasks/submit', {
      method: 'POST',
      body: JSON.stringify({
        task_id: taskId,
        student_answer: answer,
        reasoning_steps: reasoningSteps,
        time_spent_seconds: timeSpent,
      }),
    });
  }

  async getTaskHistory(limit = 20) {
    return this.request<{ history: any[] }>(`/api/tasks/history?limit=${limit}`);
  }

  // Analytics
  async getProgress(days = 30) {
    return this.request<any>(`/api/analytics/progress?days=${days}`);
  }

  async getMetrics() {
    return this.request<any>('/api/analytics/metrics');
  }

  async getRetention() {
    return this.request<any>('/api/analytics/retention');
  }

  async getSystemStatus() {
    return this.request<any>('/api/analytics/system-status');
  }
}

export const api = new ApiClient();
