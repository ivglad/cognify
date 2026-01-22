import { useState, useCallback } from 'react';

export interface TableState<TFilters = Record<string, unknown>> {
  page: number;
  perPage: number;
  sort: string;
  search: string;
  filters: TFilters;
}

export interface TableStateActions<TFilters = Record<string, unknown>> {
  setPage: (page: number) => void;
  setPerPage: (perPage: number) => void;
  setSort: (sort: string) => void;
  setSearch: (search: string) => void;
  setFilters: (filters: TFilters) => void;
  updateFilter: <K extends keyof TFilters>(key: K, value: TFilters[K]) => void;
  resetFilters: () => void;
  reset: () => void;
}

export interface UseTableStateReturn<TFilters = Record<string, unknown>>
  extends TableState<TFilters>,
    TableStateActions<TFilters> {
  // Параметры для API запроса
  queryParams: Record<string, unknown>;
}

interface UseTableStateOptions<TFilters> {
  defaultFilters?: TFilters;
  defaultSort?: string;
  defaultPerPage?: number;
}

export function useTableState<TFilters = Record<string, unknown>>(
  options: UseTableStateOptions<TFilters> = {}
): UseTableStateReturn<TFilters> {
  const {
    defaultFilters = {} as TFilters,
    defaultSort = '-created_at',
    defaultPerPage = 15,
  } = options;

  const [page, setPage] = useState(1);
  const [perPage, setPerPage] = useState(defaultPerPage);
  const [sort, setSort] = useState(defaultSort);
  const [search, setSearch] = useState('');
  const [filters, setFilters] = useState<TFilters>(defaultFilters);

  const handleSetSearch = useCallback((value: string) => {
    setSearch(value);
    setPage(1); // Сброс на первую страницу при поиске
  }, []);

  const handleSetFilters = useCallback((value: TFilters) => {
    setFilters(value);
    setPage(1);
  }, []);

  const updateFilter = useCallback(<K extends keyof TFilters>(key: K, value: TFilters[K]) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
    setPage(1);
  }, []);

  const resetFilters = useCallback(() => {
    setFilters(defaultFilters);
    setPage(1);
  }, [defaultFilters]);

  const reset = useCallback(() => {
    setPage(1);
    setPerPage(defaultPerPage);
    setSort(defaultSort);
    setSearch('');
    setFilters(defaultFilters);
  }, [defaultFilters, defaultPerPage, defaultSort]);

  // Формирование параметров для API
  const queryParams: Record<string, unknown> = {
    page,
    per_page: perPage,
    sort,
    ...(search && { search }),
    ...filters,
  };

  return {
    page,
    perPage,
    sort,
    search,
    filters,
    setPage,
    setPerPage,
    setSort,
    setSearch: handleSetSearch,
    setFilters: handleSetFilters,
    updateFilter,
    resetFilters,
    reset,
    queryParams,
  };
}
