<script setup>
const messagesListRef = ref(null)

const { messages, isLoading, hasMessages, sendMessage, sendVoiceMessage } = useChatMessages()
const { isDemo, isExpired, isBlocked } = useDemoAccess()

// Чат заблокирован при истёкшем или заблокированном demo-доступе
const isDemoBlocked = computed(() => isDemo.value && (isExpired.value || isBlocked.value))
const isChatDisabled = computed(() => isLoading.value || isDemoBlocked.value)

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

    <ChatInput 
      :disabled="isChatDisabled" 
      @send-message="handleSendMessage"
      @send-voice="handleSendVoice" />
  </div>
</template>
