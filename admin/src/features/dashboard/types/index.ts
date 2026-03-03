export interface DemoAccessState {
  access_type: 'demo';
  access_status: 'active' | 'expired' | 'blocked';
  is_demo: true;
  is_expired: boolean;
  expires_at: string | null;
  remaining_seconds: number | null;
  limits: Record<string, number>;
  usage: Record<string, number>;
  remaining: Record<string, number>;
  low_limits: string[];
}

export interface DashboardStats {
  today_messages: number;
  total_messages: number;
  documents_count: number;
  users_count: number;
  demo_access: DemoAccessState | null;
}

export interface ChartDataset {
  label: string;
  data: number[];
  color: string;
}

export interface ChartData {
  labels: string[];
  datasets: ChartDataset[];
}

export type ChartPeriod = '7' | '14' | '30';
