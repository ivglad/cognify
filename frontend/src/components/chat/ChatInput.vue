<script setup>
import { AnimatePresence } from 'motion-v'
import VoiceWave from './VoiceWave.vue'

const emit = defineEmits(['send-message', 'send-voice'])

const props = defineProps({
  disabled: {
    type: Boolean,
    default: false,
  },
})

const textareaRef = ref(null)
const inputContainer = ref(null)

const messageText = ref('')
const selectedDocuments = ref([])
const showDocumentsMenu = ref(false)

// Voice recording
const {
  isRecording,
  error: voiceError,
  audioBlob,
  formattedDuration,
  analyser,
  waveformData,
  startRecording,
  stopRecording,
  cancelRecording,
} = useVoiceRecorder()

const { data: documentsData } = useDocuments({
  per_page: 100,
})



const documents = computed(() => {
  return (
    documentsData.value?.map((doc) => ({
      id: doc.id,
      title: doc.name,
      label: doc.name,
    })) || []
  )
})

const canSend = computed(() => {
  // Можно отправить если есть текст
  return messageText.value.trim().length > 0 && !props.disabled
})

// Обработать отправку сообщения
const handleSendMessage = () => {
  if (!canSend.value) return

  const messageData = {
    message: messageText.value.trim(),
  }

  // Добавляем документы если выбраны
  if (selectedDocuments.value.length > 0) {
    messageData.document_ids = selectedDocuments.value.map((doc) => doc.id)
    messageData.documents = selectedDocuments.value
  }

  // Отправляем сообщение
  emit('send-message', messageData)

  // Очищаем поле ввода
  messageText.value = ''

  // Фокусируемся обратно на поле ввода
  nextTick(() => {
    textareaRef.value?.$el?.focus()
  })
}

// Обработать начало голосовой записи
const handleStartVoice = () => {
  if (props.disabled) return
  startRecording()
}

// Обработать отправку голосового сообщения
const handleSendVoice = async () => {
  // Сохраняем данные до остановки
  const savedDuration = formattedDuration.value
  const savedWaveform = [...waveformData.value]
  
  // Ждем пока audioBlob будет готов
  await stopRecording()
  
  if (audioBlob.value) {
    emit('send-voice', {
      audio: audioBlob.value,
      duration: savedDuration,
      waveform: savedWaveform,
    })
  }
}

// Обработать отмену голосовой записи
const handleCancelVoice = () => {
  cancelRecording()
}

/**
 * Обработать нажатие клавиш
 * @param {KeyboardEvent} event - событие клавиатуры
 */
const handleKeydown = (event) => {
  // Enter без Shift - отправить сообщение
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault()
    handleSendMessage()
  }

  // Escape - закрыть меню документов
  if (event.key === 'Escape' && showDocumentsMenu.value) {
    closeDocumentsMenu()
  }
}

// Переключить меню документов
const toggleDocumentsMenu = () => {
  showDocumentsMenu.value = !showDocumentsMenu.value
}

//  Закрыть меню документов
const closeDocumentsMenu = () => {
  showDocumentsMenu.value = false
}

/**
 * Удалить документ из выбранных
 * @param {number} documentId - ID документа
 */
const removeDocument = (documentId) => {
  selectedDocuments.value = selectedDocuments.value.filter(
    (doc) => doc.id !== documentId,
  )
}

onClickOutside(inputContainer, () => {
  if (showDocumentsMenu.value) {
    closeDocumentsMenu()
  }
})

// Автоматически закрываем меню при выборе документов
watch(
  selectedDocuments,
  (newDocs, oldDocs) => {
    if (newDocs.length > (oldDocs?.length || 0)) {
      closeDocumentsMenu()
    }
  },
  { deep: true },
)
</script>

<template>
  <div ref="inputContainer" class="w-full px-6 pb-4 rounded-t-2xl">
    <AnimatedContainer
    preset="layoutShift"
    container-class="relative w-full max-w-[70rem] justify-self-center bg-white rounded-2xl p-2">
      <AnimatePresence>
        <AnimatedContainer
          v-if="showDocumentsMenu"
          preset="slideUp"
          container-class="absolute left-0 bottom-full w-fit mb-4">
          <Listbox
            v-model="selectedDocuments"
            :options="documents"
            multiple
            optionLabel="label"
            listStyle="max-height:200px"
            class="w-[250px] max-w-[250px] border-none shadow-none rounded-2xl"
            :pt="{
              root: 'bg-white rounded-2xl shadow-lg',
              list: `${
                documents.length > 4 ? 'p-2 pr-0' : 'p-2'
              } overflow-hidden`,
              option:
                'block rounded-xl text-nowrap text-ellipsis p-3 hover:bg-[#EDEFF6]',
              optionLabel: 'truncate',
            }"
            @change="closeDocumentsMenu">
            <template #empty>
              <div
                class="flex flex-col items-center justify-center py-8">
                <i-custom-doc class="text-2xl text-color-muted" />
                <span class="mt-2 text-sm">Нет доступных документов</span>
              </div>
            </template>
          </Listbox>
        </AnimatedContainer>
      </AnimatePresence>
      <AnimatePresence>
        <AnimatedList
          v-if="selectedDocuments.length > 0"
          :items="selectedDocuments"
          item-preset="documentSlide"
          :stagger-delay="0.05"
          container-class="flex flex-col gap-2 mb-2.5"
          item-class="w-full">
          <template #item="{ item: document }">
            <div
              class="flex w-full items-center gap-2.5 bg-[#EDEFF6] p-3 rounded-xl">
              <i-custom-doc class="text-primary-500" />
              <span>{{ document.title }}</span>
              <button
                class="ml-auto cursor-pointer"
                @click="removeDocument(document.id)">
                <i-custom-cross class="text-primary-500" />
              </button>
            </div>
          </template>
        </AnimatedList>
      </AnimatePresence>

      <!-- Ошибка записи голоса -->
      <div
        v-if="voiceError"
        class="mb-2 px-3 py-2 bg-red-50 text-red-600 text-sm rounded-xl">
        {{ voiceError }}
      </div>

      <!-- Режим записи голоса -->
      <div v-if="isRecording" class="flex items-center gap-2">
        <Button
          class="w-[38px] min-w-[38px] h-[38px] min-h-[38px] rounded-xl"
          aria-label="cancel"
          outlined
          severity="secondary"
          @click="handleCancelVoice">
          <template #icon>
            <i-custom-cross />
          </template>
        </Button>

        <div class="flex-1 h-[38px] relative overflow-hidden rounded-xl bg-gradient-to-r from-purple-50 to-blue-50">
          <VoiceWave :analyser="analyser" :is-listening="isRecording" />
          <div class="absolute inset-0 flex items-center justify-center pointer-events-none">
            <span class="text-sm font-medium text-slate-600 bg-white/70 px-2 py-0.5 rounded">
              {{ formattedDuration }}
            </span>
          </div>
        </div>

        <Button
          class="w-[38px] min-w-[38px] h-[38px] min-h-[38px]  transition-all"
          aria-label="send voice"
          @click="handleSendVoice">
          <template #icon>
            <i-custom-send />
          </template>
        </Button>
      </div>

      <!-- Обычный режим ввода -->
      <div v-else class="flex items-center">
        <Button
          :disabled="disabled"
          class="w-[38px] min-w-[38px] h-[38px] min-h-[38px] rounded-xl"
          aria-label="plus"
          outlined
          severity="secondary"
          aria-haspopup="true"
          aria-controls="documents-menu"
          @click="toggleDocumentsMenu">
          <template #icon>
            <i-custom-plus />
          </template>
        </Button>

        <Textarea
          v-model="messageText"
          ref="textareaRef"
          class="h-full px-2 py-2 border-none shadow-none transition-all text-color"
          placeholder="Задайте вопрос..."
          rows="1"
          :disabled="disabled"
          :maxlength="5000"
          @keydown="handleKeydown" />

        <!-- Кнопка голосовой записи -->
        <Button
          :disabled="disabled"
          class="w-[38px] min-w-[38px] h-[38px] min-h-[38px]  mr-1"
          aria-label="voice"
          outlined
          severity="secondary"
          @click="handleStartVoice">
          <template #icon>
            <i-custom-voice />
          </template>
        </Button>

        <Button
          :disabled="!canSend"
          :loading="disabled"
          class="w-[38px] min-w-[38px] h-[38px] min-h-[38px] rounded-xl transition-all"
          aria-label="send"
          @click="handleSendMessage">
          <template #icon>
            <div
              v-if="disabled"
              class="animate-spin rounded-full h-4 w-4 border-b-2 border-white"></div>
            <i-custom-send v-else />
          </template>
        </Button>
      </div>
    </AnimatedContainer>
  </div>
</template>
