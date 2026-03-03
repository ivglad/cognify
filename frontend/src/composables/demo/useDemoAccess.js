/**
 * Composable для получения состояния demo-доступа текущего тенанта.
 * Используется для показа уведомлений и блокировки UI.
 */
export function useDemoAccess() {
  const userStore = useUserStore()

  const isAuthorized = computed(() => Boolean(userStore.user?.accessToken))

  const { data: accessStateData, isLoading } = useQuery({
    queryKey: ['accessState'],
    queryFn: async () => {
      const response = await apiGetAccessState()
      return response.data?.data ?? null
    },
    enabled: isAuthorized,
    // Обновляем каждые 5 минут
    refetchInterval: 5 * 60 * 1000,
    staleTime: 2 * 60 * 1000,
    retry: false,
  })

  const isDemo = computed(() => accessStateData.value?.is_demo === true)
  const isExpired = computed(() => accessStateData.value?.is_expired === true)
  const isBlocked = computed(() => accessStateData.value?.access_status === 'blocked')
  const isActive = computed(() => !isExpired.value && !isBlocked.value)

  const remainingSeconds = computed(() => accessStateData.value?.remaining_seconds ?? null)

  return {
    isLoading,
    accessState: accessStateData,
    isDemo,
    isExpired,
    isBlocked,
    isActive,
    remainingSeconds,
  }
}
