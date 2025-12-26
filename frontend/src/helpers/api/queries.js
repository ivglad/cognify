import { useMutation, useQuery, useQueryClient } from '@tanstack/vue-query'
import { computed } from 'vue'
import { useUserStore } from '@/stores/user/userStore'
import {
  apiLoginUser,
  apiLogoutUser,
  apiGetChatHistory,
  apiSendChatMessage,
  apiClearChatHistory,
  apiGetDocuments,
  apiUploadAudio,
} from './api'

const getChatIdentityPayload = (user) => {
  if (!user) return null

  if (user.telegram_id) {
    return { telegram_id: user.telegram_id }
  }

  // user_id is determined by token on backend
  return {user_id: user.id}
}

/**
 * Mutation hook for logging in a user.
 *
 * @example
 * const { mutate: loginUserMutation } = useLoginUser()
 * loginUserMutation({ email: 'user@example.com', password: 'password' })
 *
 * @param {Object} data - Login data.
 * @param {string} data.email - User email.
 * @param {string} data.password - User password.
 * @returns {Promise} Promise of the mutation result.
 */
export const useLoginUser = () => {
  return useMutation({
    mutationFn: (data) => {
      return apiLoginUser(data)
    },
  })
}

/**
 * Mutation hook for logging out a user.
 *
 * @example
 * const { mutate: logoutUserMutation } = useLogoutUser()
 * logoutUserMutation()
 *
 * @returns {Promise} Promise of the mutation result.
 */
export const useLogoutUser = () => {
  return useMutation({
    mutationFn: () => {
      return apiLogoutUser()
    },
  })
}

/**
 * Query hook for getting chat history.
 *
 * @example
 * const { data: chatHistory, isLoading } = useChatHistory({ offset: 0, limit: 10 })
 *
 * @param {Object} params - Query parameters.
 * @param {number} params.offset - Offset for pagination (default: 0).
 * @param {number} params.limit - Limit for pagination (default: 10).
 * @returns {Object} Query result with chat history.
 */
export const useChatHistory = (params = {}) => {
  const userStore = useUserStore()

  const identityPayload = computed(() => getChatIdentityPayload(userStore.user))
  const queryParams = computed(() => ({
    ...params,
    ...(identityPayload.value || {}),
  }))

  return useQuery({
    queryKey: computed(() => ['chatHistory', queryParams.value]),
    enabled: computed(() => Boolean(identityPayload.value)),
    queryFn: () => apiGetChatHistory(queryParams.value),
    select: (response) => response.data?.data,
    refetchOnWindowFocus: true,
  })
}

/**
 * Mutation hook for sending a chat message.
 *
 * @example
 * const { mutate: sendMessage } = useSendChatMessage()
 * sendMessage({ message: 'Привет!', document_ids: [1, 2] })
 *
 * @param {Object} data - Message data.
 * @param {string} data.message - Message text.
 * @param {number[]} data.document_ids - Optional array of document IDs.
 * @returns {Promise} Promise of the mutation result.
 */
export const useSendChatMessage = () => {
  const userStore = useUserStore()
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (data) => {
      const identityPayload = getChatIdentityPayload(userStore.user)
      if (!identityPayload) {
        return Promise.reject(
          new Error(
            'Не удалось определить пользователя для отправки сообщения',
          ),
        )
      }

      return apiSendChatMessage({ ...data, ...identityPayload })
    },
    onSuccess: () => {
      // Обновляем историю чата после отправки сообщения
      queryClient.invalidateQueries({ queryKey: ['chatHistory'] })
    },
  })
}

/**
 * Mutation hook for clearing chat history.
 *
 * @example
 * const { mutate: clearHistory } = useClearChatHistory()
 * clearHistory()
 *
 * @returns {Promise} Promise of the mutation result.
 */
export const useClearChatHistory = () => {
  const userStore = useUserStore()
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: () => {
      const identityPayload = getChatIdentityPayload(userStore.user)
      if (!identityPayload) {
        return Promise.reject(
          new Error('Не удалось определить пользователя для очистки истории'),
        )
      }

      return apiClearChatHistory(identityPayload)
    },
    onSuccess: () => {
      // Обновляем историю чата после очистки
      queryClient.invalidateQueries({ queryKey: ['chatHistory'] })
    },
  })
}

/**
 * Query hook for getting user documents.
 *
 * @example
 * const { data: documents, isLoading } = useDocuments({ per_page: 50 })
 *
 * @param {Object} params - Query parameters.
 * @param {number} params.per_page - Number of documents per page (default: 15).
 * @param {number} params.page - Page number (default: 1).
 * @returns {Object} Query result with documents.
 */
export const useDocuments = (params = {}) => {
  return useQuery({
    queryKey: ['documents', params],
    queryFn: () => apiGetDocuments(params),
    select: (response) => response.data?.data,
  })
}

/**
 * Mutation hook for uploading audio message.
 *
 * @example
 * const { mutate: uploadAudio } = useUploadAudio()
 * uploadAudio(formData)
 *
 * @param {FormData} formData - Form data with audio file and metadata.
 * @returns {Promise} Promise of the mutation result.
 */
export const useUploadAudio = () => {
  const userStore = useUserStore()
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (formData) => {
      const identityPayload = getChatIdentityPayload(userStore.user)
      if (!identityPayload) {
        return Promise.reject(new Error('Не удалось определить пользователя для загрузки аудио'))
      }

      // Добавляем identity в FormData
      if (identityPayload.telegram_id) {
        formData.append('telegram_id', identityPayload.telegram_id)
      } else if (identityPayload.user_id) {
        formData.append('user_id', identityPayload.user_id)
      }

      return apiUploadAudio(formData)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['chatHistory'] })
    },
  })
}
