import type { DashboardStats, ChartData } from '../types';

// Генерация дат для последних N дней
function generateDateLabels(days: number): string[] {
  const labels: string[] = [];
  const today = new Date();
  
  for (let i = days - 1; i >= 0; i--) {
    const date = new Date(today);
    date.setDate(date.getDate() - i);
    labels.push(date.toLocaleDateString('ru-RU', { day: '2-digit', month: '2-digit' }));
  }
  
  return labels;
}

// Генерация случайных данных
function generateRandomData(length: number, min: number, max: number): number[] {
  return Array.from({ length }, () => Math.floor(Math.random() * (max - min + 1)) + min);
}

export const mockDashboardStats: DashboardStats = {
  today_messages: 156,
  total_messages: 12847,
  documents_count: 89,
  users_count: 34,
};

export function getMockMessagesChart(period: string): ChartData {
  const days = parseInt(period) || 7;
  const labels = generateDateLabels(days);
  
  return {
    labels,
    datasets: [
      {
        label: 'Текст',
        data: generateRandomData(days, 20, 80),
        color: 'success',
      },
      {
        label: 'Голос',
        data: generateRandomData(days, 5, 25),
        color: 'info',
      },
      {
        label: 'RAG',
        data: generateRandomData(days, 10, 50),
        color: 'warning',
      },
    ],
  };
}

export function getMockResourcesChart(period: string): ChartData {
  const days = parseInt(period) || 7;
  const labels = generateDateLabels(days);
  
  return {
    labels,
    datasets: [
      {
        label: 'Токены',
        data: generateRandomData(days, 5000, 25000),
        color: 'primary',
      },
    ],
  };
}
