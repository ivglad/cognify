<script setup>
const messagesListRef = ref(null)

const { messages, isLoading, hasMessages, sendMessage, sendVoiceMessage } = useChatMessages()
const { isDemo, isExpired, isBlocked } = useDemoAccess()

// Чат заблокирован при истёкшем или заблокированном demo-доступе
const isDemoBlocked = computed(() => isDemo.value && (isExpired.value || isBlocked.value))
const isChatDisabled = computed(() => isLoading.value || isDemoBlocked.value)

const demoBlockMessage = computed(() => {
  if (!isDemoBlocked.value) return null
  return isExpired.value
    ? 'Demo-доступ истёк. Отправка сообщений недоступна.'
    : 'Demo-доступ заблокирован.'
})

// Отправка сообщения
const handleSendMessage = async (messageData) => {
  try {
    await sendMessage(messageData)
  } catch (error) {
  }
}

// Отправка голосового сообщения
const handleSendVoice = async (voiceData) => {
  try {
    await sendVoiceMessage(voiceData)
  } catch (error) {
  }
}
</script>

<template>
  <div class="flex flex-col items-center relative w-full h-full bg-[#EDEFF6] overflow-hidden">
    <ChatHeader />

    <ChatMessagesList
      ref="messagesListRef"
      :messages="messages"
      :is-loading="isLoading"
      :has-messages="hasMessages" />

    <!-- Баннер блокировки demo -->
    <div
      v-if="isDemoBlocked"
      class="w-full px-6 pb-2">
      <div class="max-w-[70rem] mx-auto bg-red-50 border border-red-200 rounded-xl px-4 py-2.5 text-sm text-red-700 text-center">
        {{ demoBlockMessage }}
      </div>
    </div>

    <ChatInput 
      :disabled="isChatDisabled" 
      @send-message="handleSendMessage"
      @send-voice="handleSendVoice" />
  </div>
</template>
