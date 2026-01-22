import { useState, useEffect, useCallback } from 'react';
import { useMediaQuery } from './useMediaQuery';

export type ViewMode = 'table' | 'grid';

const STORAGE_KEY = 'admin-view-mode';
const DEFAULT_VIEW_MODE: ViewMode = 'table';

/**
 * Хук для управления режимом отображения данных (таблица/сетка).
 * - Сохраняет выбор в localStorage
 * - На мобильных устройствах всегда возвращает 'grid'
 */
export function useViewMode() {
  const isMobile = useMediaQuery('(max-width: 768px)');

  const [viewMode, setViewModeState] = useState<ViewMode>(() => {
    if (typeof window === 'undefined') return DEFAULT_VIEW_MODE;
    const stored = localStorage.getItem(STORAGE_KEY);
    return (stored as ViewMode) || DEFAULT_VIEW_MODE;
  });

  // Синхронизация с localStorage
  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, viewMode);
  }, [viewMode]);

  const setViewMode = useCallback((mode: ViewMode) => {
    setViewModeState(mode);
  }, []);

  const toggleViewMode = useCallback(() => {
    setViewModeState((prev) => (prev === 'table' ? 'grid' : 'table'));
  }, []);

  // На мобильных всегда grid
  const effectiveViewMode: ViewMode = isMobile ? 'grid' : viewMode;

  return {
    viewMode: effectiveViewMode,
    setViewMode,
    toggleViewMode,
    isMobile,
  };
}
