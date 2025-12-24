<script setup>
const props = defineProps({
  message: {
    type: Object,
    required: true,
  },
  index: {
    type: Number,
    default: 0,
  },
})

const emit = defineEmits(['transcribe'])

const chatStore = useChatStore()
const { refreshMessages } = useChatMessages()

const handleTranscribe = () => {
  emit('transcribe', props.message.id)
}

const handleTranscriptionUpdated = (transcription) => {
  chatStore.updateMessageTranscription(props.message.id, transcription)
}

const handleBotResponseUpdated = async (data) => {
  // Создаем/обновляем ответ бота в store
  chatStore.createOrUpdateBotResponseForVoiceMessage(
    props.message.id,
    data.botResponse,
    data.contextDocuments || []
  )
  
  // Обновляем историю сообщений из API, чтобы получить актуальные данные
  // Используем небольшой таймаут, чтобы дать серверу время обновить данные
  setTimeout(() => {
    refreshMessages()
  }, 500)
}
</script>

<template>
  <div class="w-full">
    <!-- Сообщение пользователя (текст) -->
    <div
      v-if="message.type === 'user'"
      class="flex flex-col self-end space-y-2.5 max-w-[300px] p-4 bg-white rounded-2xl ml-auto">
      <ChatMessageDocuments
        v-if="message.context_documents?.length"
        :documents="message.context_documents" />
      <div>
        <ChatMessageContent
          :content="message.message"
          :type="message.type"
          :is-local="message.isLocal"
          :is-new="message.isNew"
          :message-id="message.id" />
      </div>
    </div>
    
    <!-- Голосовое сообщение -->
    <div
      v-else-if="message.type === 'voice'"
      class="flex flex-col self-end max-w-[300px] p-3 bg-white rounded-2xl ml-auto">
      <VoiceMessage
        :audio-url="message.audioUrl"
        :duration="message.duration"
        :file-size="message.fileSize"
        :waveform="message.waveform"
        :transcription="message.transcription"
        :message-id="message.id"
        @transcribe="handleTranscribe"
        @transcription-updated="handleTranscriptionUpdated"
        @bot-response-updated="handleBotResponseUpdated" />
    </div>
    
    <!-- Ответ бота -->
    <div v-else-if="message.type === 'bot' && message.status !== 'error'">
      <ChatMessageContent
        :content="message.message"
        :type="message.type"
        :is-local="message.isLocal"
        :is-new="message.isNew"
        :message-id="message.id" />
    </div>
  </div>
</template>
