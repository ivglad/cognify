const LIMIT_LABELS = {
  max_users: 'пользователей',
  max_documents: 'документов',
  max_storage_mb: 'МБ хранилища',
  max_requests_per_day: 'запросов в день',
  max_tokens_per_day: 'токенов в день',
  max_stt_seconds_per_day: 'секунд голоса в день',
}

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

  const expiresAt = computed(() => {
    const raw = accessStateData.value?.expires_at
    if (!raw) return null
    return new Date(raw)
  })

  const remainingSeconds = computed(() => accessStateData.value?.remaining_seconds ?? null)

  const lowLimits = computed(() => accessStateData.value?.low_limits ?? [])

  /**
   * Человекочитаемое описание низкого лимита
   * @param {string} limitKey
   */
  const getLimitLabel = (limitKey) => LIMIT_LABELS[limitKey] ?? limitKey

  /**
   * Форматированное время истечения демо
   */
  const formattedExpiry = computed(() => {
    if (!expiresAt.value) return null
    return expiresAt.value.toLocaleString('ru-RU', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  })

  /**
   * Количество оставшихся часов до истечения демо
   */
  const remainingHours = computed(() => {
    const secs = remainingSeconds.value
    if (secs === null || secs <= 0) return 0
    return Math.floor(secs / 3600)
  })

  return {
    isLoading,
    accessState: accessStateData,
    isDemo,
    isExpired,
    isBlocked,
    isActive,
    expiresAt,
    remainingSeconds,
    remainingHours,
    formattedExpiry,
    lowLimits,
    getLimitLabel,
  }
}
