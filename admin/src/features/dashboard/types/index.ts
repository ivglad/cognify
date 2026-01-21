export interface DashboardStats {
  today_messages: number;
  total_messages: number;
  documents_count: number;
  users_count: number;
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
