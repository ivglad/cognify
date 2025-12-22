<script setup>
const messagesListRef = ref(null)

const { messages, isLoading, hasMessages, sendMessage, sendVoiceMessage } = useChatMessages()

// Отправка сообщения
const handleSendMessage = async (messageData) => {
  try {
    await sendMessage(messageData)
  } catch (error) {
    console.error('Failed to send message:', error)
  }
}

// Отправка голосового сообщения
const handleSendVoice = async (voiceData) => {
  try {
    console.log('Voice data received:', voiceData)
    await sendVoiceMessage(voiceData)
  } catch (error) {
    console.error('Failed to send voice message:', error)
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
      :disabled="isLoading" 
      @send-message="handleSendMessage"
      @send-voice="handleSendVoice" />
  </div>
</template>
