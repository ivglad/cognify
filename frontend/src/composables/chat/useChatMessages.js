/**
 * Композабл для управления сообщениями чата
 * Инкапсулирует логику работы с API и состоянием
 * Следует принципам DRY и Single Responsibility
 */
export function useChatMessages() {
  // ============================================================================
  // Dependencies
  // ============================================================================

  const chatStore = useChatStore()
  const { showError } = useChatErrorHandler()

  const mapHistoryRecordsToStoreMessages = (records) => {
    return records.map((record) => {
      const message = {
        id: record.id,
        message: record.user_message,
        type: 'user',
        created_at: record.created_at,
        replies: [],
      }

      if (record.bot_response) {
        message.replies = [
          {
            id: `bot_${record.id}`,
            message: record.bot_response,
            type: 'bot',
            parentId: record.id,
            created_at: record.created_at,
          },
        ]
      }

      return message
    })
  }

  // ============================================================================
  // API Queries
  // ============================================================================

  const {
    data: historyData,
    isLoading: isLoadingHistory,
    error: historyError,
    refetch: refetchHistory,
  } = useChatHistory({ limit: 50 })

  const {
    mutate: sendMessageMutation,
    isPending: isSendingMessage,
    error: sendError,
  } = useSendChatMessage()

  const {
    mutate: clearHistoryMutation,
    isPending: isClearingHistory,
    error: clearError,
  } = useClearChatHistory()

  // ============================================================================
  // Computed Properties
  // ============================================================================

  const messages = computed(() => chatStore.sortedMessages)
  const isLoading = computed(
    () => isLoadingHistory.value || chatStore.isLoading,
  )
  const hasMessages = computed(() => chatStore.hasMessages)
  const lastMessage = computed(() => chatStore.lastMessage)

  // ============================================================================
  // Watchers
  // ============================================================================

  // Синхронизируем данные из API с store
  watch(
    historyData,
    (newData) => {
      if (Array.isArray(newData)) {
        const historyMessages = mapHistoryRecordsToStoreMessages(newData)

        // НЕ заменяем все сообщения, если есть локальные сообщения
        const currentMessages = chatStore.messages
        const hasLocalMessages = currentMessages.some(
          (msg) =>
            msg.isLocal ||
            msg.status === 'local' ||
            msg.status === 'sending' ||
            msg.status === 'loading' ||
            msg.status === 'error',
        )

        // Если есть локальные сообщения, не перезаписываем историю
        if (!hasLocalMessages) {
          chatStore.setMessages(historyMessages)
        }
      }
    },
    { immediate: true },
  )

  // Обрабатываем ошибки API
  watch([historyError, sendError, clearError], ([hError, sError, cError]) => {
    const error = hError || sError || cError
    if (error) {
      if (hError) {
        showError(error, 'Ошибка загрузки \nистории')
      } else if (sError) {
        showError(error, 'Ошибка отправки \nсообщения')
      } else if (cError) {
        showError(error, 'Ошибка очистки \nистории')
      }
      chatStore.setError(error)
    }
  })

  // ============================================================================
  // New Message Management with States
  // ============================================================================

  // ============================================================================
  // Message Actions
  // ============================================================================

  /**
   * Отправить сообщение с новой логикой состояний
   * @param {Object} messageData - данные сообщения
   * @returns {Promise}
   */
  const sendMessage = async (messageData) => {
    // 1. Создаем локальное сообщение пользователя (мгновенно отображается)
    const userMessage = chatStore.createLocalUserMessage(messageData)

    // 2. Создаем загрузочное сообщение бота
    const loadingMessage = chatStore.createLoadingBotMessage(userMessage.id)

    // 3. Обновляем статус пользовательского сообщения на "отправляется"
    chatStore.updateMessageStatus(userMessage.id, 'sending')
    chatStore.clearError()

    try {
      const response = await new Promise((resolve, reject) => {
        sendMessageMutation(messageData, {
          onSuccess: resolve,
          onError: reject,
        })
      })

      const record = response?.data?.data

      if (record?.id && record.user_message && record.bot_response) {
        // 4. Обновляем статус пользовательского сообщения на "отправлено"
        chatStore.updateMessageStatus(userMessage.id, 'sent')

        // 5. Заменяем загрузочное сообщение на реальный ответ бота
        chatStore.replaceLoadingMessage(
          loadingMessage.id,
          {
            id: `bot_${record.id}`,
            message: record.bot_response,
            context_documents: record.metadata.contexts,
          },
        )

        // 6. Обновляем статус пользовательского сообщения на "получен ответ"
        chatStore.updateMessageStatus(userMessage.id, 'replied')
      }

      return response
    } catch (error) {
      // При ошибке НЕ удаляем локальное сообщение пользователя!
      // Заменяем загрузочное сообщение на сообщение об ошибке
      chatStore.replaceLoadingMessageWithError(loadingMessage.id)
      chatStore.updateMessageStatus(userMessage.id, 'replied')
      throw error
    }
  }

  /**
   * Очистить историю чата
   * @returns {Promise}
   */
  const clearHistory = async () => {
    chatStore.setLoading(true)
    chatStore.clearError()

    try {
      await new Promise((resolve, reject) => {
        clearHistoryMutation(undefined, {
          onSuccess: resolve,
          onError: reject,
        })
      })

      chatStore.clearMessages()
    } catch (error) {
      throw error
    } finally {
      chatStore.setLoading(false)
    }
  }

  /**
   * Обновить историю сообщений
   */
  const refreshMessages = () => {
    refetchHistory()
  }

  // ============================================================================
  // Return
  // ============================================================================

  return {
    // State
    messages,
    isLoading,
    hasMessages,
    lastMessage,
    isSendingMessage,
    isClearingHistory,

    // Actions
    sendMessage,
    clearHistory,
    refreshMessages,

    // Store actions (для прямого доступа если нужно)
    addMessage: chatStore.addMessage,
    addReply: chatStore.addReply,
    setLoading: chatStore.setLoading,
    setError: chatStore.setError,
    clearError: chatStore.clearError,
    updateMessageDocuments: chatStore.updateMessageDocuments,
  }
}
