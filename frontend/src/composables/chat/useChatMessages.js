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
      // Если это голосовое сообщение, обрабатываем его отдельно
      if (record.message_type === 'voice') {
        const metadata = record.metadata || {}
        const audioPath = metadata.audio_path
        const audioUrl = audioPath ? `/api/audio/${audioPath}` : null
        
        // Форматируем длительность из секунд в MM:SS
        const formatDuration = (seconds) => {
          if (!seconds) return '00:00'
          const mins = Math.floor(seconds / 60)
          const secs = Math.floor(seconds % 60)
          return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
        }
        
        // Форматируем размер файла
        const formatFileSize = (bytes) => {
          if (!bytes) return ''
          return (bytes / 1024).toFixed(1) + ' KB'
        }
        
        const message = {
          id: record.id,
          message: record.user_message,
          type: 'voice',
          created_at: record.created_at,
          audioUrl,
          duration: formatDuration(metadata.duration),
          fileSize: formatFileSize(metadata.file_size),
          waveform: metadata.waveform || [],
          transcription: record.user_message || metadata.transcription || null,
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
              status: 'replied',
              isLoading: false,
              loadingText: 'Вот что я нашёл по этому вопросу', // Важно для ChatMessageSeparator
              context_documents: record.metadata?.contexts || [],
            },
          ]
        }

        return message
      }
      
      // Обычное текстовое сообщение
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

  const {
    mutate: uploadAudioMutation,
    isPending: isUploadingAudio,
    error: uploadError,
  } = useUploadAudio()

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
  watch([historyError, sendError, clearError, uploadError], ([hError, sError, cError, uError]) => {
    const error = hError || sError || cError || uError
    if (error) {
      if (hError) {
        showError(error, 'Ошибка загрузки \nистории')
      } else if (sError) {
        showError(error, 'Ошибка отправки \nсообщения')
      } else if (cError) {
        showError(error, 'Ошибка очистки \nистории')
      } else if (uError) {
        showError(error, 'Ошибка загрузки \nаудио')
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

  /**
   * Отправить голосовое сообщение
   * @param {Object} voiceData - данные голосового сообщения
   * @param {Blob} voiceData.audio - аудио blob
   * @param {string} voiceData.duration - длительность в формате MM:SS
   * @param {Array} voiceData.waveform - данные волн
   * @returns {Promise}
   */
  const sendVoiceMessage = async (voiceData) => {
    // Создаем локальное сообщение для мгновенного отображения
    const audioUrl = URL.createObjectURL(voiceData.audio)
    const fileSize = (voiceData.audio.size / 1024).toFixed(1) + ' KB'
    
    const localId = `voice_${Date.now()}`
    const voiceMessage = {
      id: localId,
      type: 'voice',
      audioUrl,
      audioBlob: voiceData.audio,
      duration: voiceData.duration,
      fileSize,
      waveform: voiceData.waveform || [],
      isLocal: true,
      isNew: true,
      status: 'sending',
      created_at: new Date().toISOString(),
    }
    
    chatStore.addMessage(voiceMessage)
    chatStore.clearError()

    try {
      // Подготавливаем FormData для загрузки
      const formData = new FormData()
      // Определяем расширение файла по MIME-типу
      const mimeType = voiceData.audio.type || 'audio/ogg'
      const extension = mimeType.includes('ogg') ? 'ogg' : (mimeType.includes('webm') ? 'webm' : 'ogg')
      formData.append('audio', voiceData.audio, `voice.${extension}`)
      
      // Конвертируем duration из MM:SS в секунды
      const durationParts = voiceData.duration.split(':')
      const durationSeconds = parseInt(durationParts[0]) * 60 + parseInt(durationParts[1])
      formData.append('duration', durationSeconds)
      
      if (voiceData.waveform && voiceData.waveform.length > 0) {
        formData.append('waveform', JSON.stringify(voiceData.waveform))
      }

      const response = await new Promise((resolve, reject) => {
        uploadAudioMutation(formData, {
          onSuccess: resolve,
          onError: reject,
        })
      })

      // Обрабатываем ответ от сервера
      // Структура: response.data.data или response.data (в зависимости от того, как обернут ответ)
      const record = response?.data?.data || response?.data

      if (!record?.id) {
        console.error('No record ID in response:', response)
        throw new Error('Не удалось получить ID сообщения с сервера')
      }

      console.log('Server response record:', record)
      
      // Получаем путь к аудио из metadata
      const audioPath = record.metadata?.audio_path
      if (!audioPath) {
        console.error('No audio_path in metadata:', record.metadata)
        throw new Error('Путь к аудио файлу не найден в ответе сервера')
      }
      
      // Формируем URL для воспроизведения
      const serverAudioUrl = `/api/audio/${audioPath}`
      console.log('Server audio URL:', serverAudioUrl)
      
      // Форматируем длительность из секунд в MM:SS
      const formatDuration = (seconds) => {
        if (!seconds) return '00:00'
        const mins = Math.floor(seconds / 60)
        const secs = Math.floor(seconds % 60)
        return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
      }
      
      // Форматируем размер файла
      const formatFileSize = (bytes) => {
        if (!bytes) return ''
        return (bytes / 1024).toFixed(1) + ' KB'
      }
      
      // Создаем серверное сообщение с правильными данными
      const serverMessage = {
        id: record.id,
        type: 'voice',
        audioUrl: serverAudioUrl,
        duration: formatDuration(record.metadata?.duration),
        fileSize: formatFileSize(record.metadata?.file_size),
        waveform: record.metadata?.waveform || voiceData.waveform || [],
        transcription: record.user_message || record.metadata?.transcription || null,
        isLocal: false,
        status: 'sent',
        created_at: record.created_at,
      }
      
      console.log('Updating message with server data:', serverMessage)
      
      // Сначала удаляем локальное сообщение
      chatStore.removeMessage(localId)
      
      // Затем добавляем серверное сообщение
      chatStore.addMessage(serverMessage)
      
      // Освобождаем URL локального blob
      URL.revokeObjectURL(audioUrl)

      // Автоматически транскрибируем голосовое сообщение после загрузки
      // Это делается асинхронно, чтобы не блокировать UI
      setTimeout(async () => {
        let loadingMessage = null
        try {
          // Создаем загрузочное сообщение бота для индикации процесса
          loadingMessage = chatStore.createLoadingBotMessage(record.id)
          
          const { apiTranscribeMessage } = await import('@/helpers/api/api')
          const transcribeResponse = await apiTranscribeMessage(record.id)
          
          console.log('Auto-transcription response:', transcribeResponse)
          
          // Обрабатываем структуру ответа: response.data.data или response.data
          const transcribeRecord = transcribeResponse?.data?.data || transcribeResponse?.data
          
          // Обновляем транскрипцию в сообщении
          const transcriptionText = 
            transcribeRecord?.user_message || 
            transcribeRecord?.metadata?.transcription || 
            ''
          
          if (transcriptionText && transcriptionText.trim()) {
            chatStore.updateMessageTranscription(record.id, transcriptionText)
          }
          
          // Обновляем ответ бота, если он есть
          const botResponse = transcribeRecord?.bot_response || ''
          if (botResponse && botResponse.trim()) {
            // Заменяем загрузочное сообщение на реальный ответ бота
            chatStore.replaceLoadingMessage(
              loadingMessage.id,
              {
                id: `bot_${record.id}`,
                message: botResponse,
                context_documents: transcribeRecord?.metadata?.contexts || [],
              }
            )
          } else {
            // Если ответа нет, удаляем загрузочное сообщение
            if (loadingMessage) {
              chatStore.removeMessage(loadingMessage.id)
            }
          }
          
          // Обновляем историю сообщений для получения актуальных данных
          setTimeout(() => {
            refetchHistory()
          }, 300)
        } catch (error) {
          console.error('Auto-transcription error:', error)
          // Удаляем загрузочное сообщение при ошибке
          if (loadingMessage) {
            chatStore.removeMessage(loadingMessage.id)
          }
          // Не показываем ошибку пользователю, так как он может транскрибировать вручную
        }
      }, 1000) // Небольшая задержка, чтобы дать серверу время обработать файл

      return response
    } catch (error) {
      // При ошибке обновляем статус локального сообщения
      chatStore.updateMessageStatus(localId, 'error')
      throw error
    }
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
    isUploadingAudio,

    // Actions
    sendMessage,
    sendVoiceMessage,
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
