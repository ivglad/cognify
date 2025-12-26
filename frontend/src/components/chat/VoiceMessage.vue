<script setup>
import transIcon from '@/assets/svg/icons/trans.png'
import transActiveIcon from '@/assets/svg/icons/trans_active.png'

const props = defineProps({
  audioUrl: {
    type: String,
    required: true,
  },
  audioBlob: {
    type: Blob,
    default: null,
  },
  duration: {
    type: String,
    default: '00:00',
  },
  fileSize: {
    type: String,
    default: '',
  },
  waveform: {
    type: Array,
    default: () => [],
  },
  transcription: {
    type: String,
    default: null,
  },
  messageId: {
    type: [Number, String],
    default: null,
  },
})

const emit = defineEmits(['transcribe', 'transcription-updated', 'bot-response-updated'])

const localTranscription = ref(props.transcription)

const audioRef = ref(null)
const audioSrcSet = ref(false) // Флаг, указывающий что src уже был установлен
const currentBlobUrl = ref(null) // Храним blob URL для последующей очистки

// Вычисляем путь к иконке транскрибации в зависимости от состояния
const transcribeIconSrc = computed(() => {
  if (showTranscription.value) {
    return transActiveIcon
  }
  return transIcon
})
const isPlaying = ref(false)
const currentTime = ref(0)
const audioDuration = ref(0)
const showTranscription = ref(false)
const isTranscribing = ref(false)

// Нормализуем waveform для отображения (минимум 30 столбиков)
const normalizedWaveform = computed(() => {
  const data = props.waveform.length > 0 ? props.waveform : Array(30).fill(0.1)
  
  // Если данных мало, интерполируем
  if (data.length < 30) {
    const result = []
    const step = data.length / 30
    for (let i = 0; i < 30; i++) {
      const idx = Math.floor(i * step)
      result.push(data[idx] || 0.1)
    }
    return result
  }
  
  // Если данных много, сэмплируем
  if (data.length > 50) {
    const result = []
    const step = data.length / 50
    for (let i = 0; i < 50; i++) {
      const idx = Math.floor(i * step)
      result.push(data[idx] || 0.1)
    }
    return result
  }
  
  return data
})

// Прогресс воспроизведения (0-1)
const progress = computed(() => {
  if (audioDuration.value === 0) return 0
  return currentTime.value / audioDuration.value
})

// Вычисление цвета для столбика на основе позиции
const getBarColor = (index, total, currentProgress) => {
  // position от 0 до 1, где 0 = начало, 1 = конец
  const position = index / total
  
  // Если столбик должен быть закрашен (прогресс прошел эту позицию)
  if (currentProgress > 0 && position < currentProgress) {
    return 'linear-gradient(180deg, rgba(135, 105, 169, 1) 0%, rgba(12, 140, 233, 1) 100%)'
  }
  
  // Для непроигранных - просто светло-серый
  return '#e5e7eb'
}

// Computed для стилей столбиков (реактивно обновляется при изменении progress)
const barStyles = computed(() => {
  return normalizedWaveform.value.map((value, index) => ({
    height: `${Math.max(15, value * 100)}%`,
    background: getBarColor(index, normalizedWaveform.value.length, progress.value),
  }))
})

// Информация о времени и размере
const timeInfo = computed(() => {
  const time = props.duration || '00:00'
  return props.fileSize ? `${time}, ${props.fileSize}` : time
})

// Функция для получения источника аудио
const getAudioSrc = () => {
  if (props.audioBlob) {
    // Создаем blob URL только если его еще нет
    if (!currentBlobUrl.value) {
      currentBlobUrl.value = URL.createObjectURL(props.audioBlob)
    }
    return currentBlobUrl.value
  }
  return props.audioUrl || null
}

// Воспроизведение/пауза
const togglePlay = () => {
  if (!audioRef.value) return
  
  // Устанавливаем src только при первой попытке воспроизведения
  if (!audioSrcSet.value) {
    const src = getAudioSrc()
    if (src) {
      audioRef.value.src = src
      audioSrcSet.value = true
    }
  }
  
  if (isPlaying.value) {
    audioRef.value.pause()
  } else {
    audioRef.value.play().catch((err) => {
      console.debug('Audio play error:', err)
    })
  }
}

// Обработчики событий аудио
const handlePlay = () => {
  isPlaying.value = true
}

const handlePause = () => {
  isPlaying.value = false
}

const handleEnded = () => {
  isPlaying.value = false
  currentTime.value = 0
}

const handleTimeUpdate = () => {
  if (audioRef.value) {
    currentTime.value = audioRef.value.currentTime
  }
}

// Парсим duration из пропса "00:11" -> секунды
const parseDurationFromProps = () => {
  if (!props.duration) return 0
  const parts = props.duration.split(':')
  if (parts.length === 2) {
    return parseInt(parts[0]) * 60 + parseInt(parts[1])
  }
  return 0
}

const handleLoadedMetadata = () => {
  if (audioRef.value && audioRef.value.duration && !isNaN(audioRef.value.duration) && isFinite(audioRef.value.duration)) {
    audioDuration.value = audioRef.value.duration
  } else {
    // Fallback: используем duration из пропса
    const parsedDuration = parseDurationFromProps()
    if (parsedDuration > 0) {
      audioDuration.value = parsedDuration
    }
  }
}

// Обработчик ошибок загрузки аудио - тихо игнорируем ошибки 404
const handleAudioError = (event) => {
  event.preventDefault()
  event.stopPropagation()
  // Останавливаем попытки загрузки
  if (audioRef.value) {
    audioRef.value.src = ''
  }
}

// Перемотка по клику на волны
const handleWaveformClick = (event) => {
  if (!audioRef.value) return
  
  // Если duration ещё не загружен, пробуем получить
  if (audioDuration.value === 0 || !isFinite(audioDuration.value)) {
    // Пробуем из audio element
    if (audioRef.value.duration && isFinite(audioRef.value.duration)) {
      audioDuration.value = audioRef.value.duration
    } else {
      // Fallback из пропса
      audioDuration.value = parseDurationFromProps()
    }
  }
  
  if (audioDuration.value === 0) return
  
  const rect = event.currentTarget.getBoundingClientRect()
  const clickX = event.clientX - rect.left
  const percentage = Math.max(0, Math.min(1, clickX / rect.width))
  
  audioRef.value.currentTime = percentage * audioDuration.value
  currentTime.value = audioRef.value.currentTime
}

// Пробуем загрузить duration при монтировании
onMounted(() => {
  nextTick(() => {
    if (audioRef.value && audioRef.value.duration && isFinite(audioRef.value.duration)) {
      audioDuration.value = audioRef.value.duration
    } else {
      // Fallback из пропса
      const parsedDuration = parseDurationFromProps()
      if (parsedDuration > 0) {
        audioDuration.value = parsedDuration
      }
    }
  })
})

// Следим за изменением источника аудио и сбрасываем флаг
watch(() => [props.audioUrl, props.audioBlob], () => {
  audioSrcSet.value = false
  // Освобождаем предыдущий blob URL
  if (currentBlobUrl.value) {
    URL.revokeObjectURL(currentBlobUrl.value)
    currentBlobUrl.value = null
  }
  // Сбрасываем src если он был установлен
  if (audioRef.value) {
    audioRef.value.src = ''
  }
})

// Очистка при размонтировании
onUnmounted(() => {
  // Освобождаем blob URL если был создан
  if (currentBlobUrl.value) {
    URL.revokeObjectURL(currentBlobUrl.value)
    currentBlobUrl.value = null
  }
})

// Проверяем, можно ли транскрибировать (сообщение должно быть сохранено на сервере)
const canTranscribe = computed(() => {
  // Если есть числовой messageId (не локальный) - можно транскрибировать
  if (props.messageId && typeof props.messageId === 'number') {
    return true
  }
  // Если ID строковой и начинается с 'voice_' - это локальное сообщение, еще не сохранено
  if (typeof props.messageId === 'string' && props.messageId.startsWith('voice_')) {
    return false
  }
  return !!props.messageId
})

// Транскрибация
const handleTranscribe = async () => {
  // Если транскрипция уже есть - просто показываем/скрываем
  if (localTranscription.value) {
    showTranscription.value = !showTranscription.value
    return
  }
  
  // Проверяем, можно ли транскрибировать
  if (!canTranscribe.value) {
    return
  }
  
  isTranscribing.value = true
  emit('transcribe')
  
  try {
    const { apiTranscribeMessage } = await import('@/helpers/api/api')
    const response = await apiTranscribeMessage(props.messageId)
    
    
    // Обрабатываем структуру ответа: response.data.data или response.data
    const record = response?.data?.data || response?.data
    
    
    // Пытаемся получить транскрипцию из разных мест
    const transcriptionText = 
      record?.user_message || 
      record?.metadata?.transcription || 
      ''
    
    
    // Получаем ответ бота из ответа сервера
    const botResponse = record?.bot_response || ''
    
    if (transcriptionText && transcriptionText.trim()) {
      localTranscription.value = transcriptionText
      showTranscription.value = true
      emit('transcription-updated', transcriptionText)
      
      // Если есть ответ бота, отправляем событие для обновления
      if (botResponse && botResponse.trim()) {
        emit('bot-response-updated', {
          messageId: props.messageId,
          botResponse: botResponse,
          contextDocuments: record?.metadata?.contexts || [],
        })
      }
    } else {
      // Проверяем, была ли ошибка транскрибации
      const transcriptionError = record?.metadata?.transcription_error
      const transcriptionSuccess = record?.metadata?.transcription_success
      
      if (transcriptionError) {
        localTranscription.value = 'Ошибка распознавания речи'
        showTranscription.value = true
      } else if (transcriptionSuccess === false) {
        localTranscription.value = 'Не удалось выполнить транскрибацию'
        showTranscription.value = true
      } else {
        // Транскрипция пустая или отсутствует (например, пользователь промолчал)
        localTranscription.value = 'Не распознано'
        showTranscription.value = true
      }
    }
  } catch (error) {
    localTranscription.value = 'Ошибка при транскрибации'
    showTranscription.value = true
  } finally {
    isTranscribing.value = false
  }
}

// Следим за появлением транскрипции из пропсов
// Сохраняем транскрипцию, но не показываем автоматически - только по нажатию кнопки
watch(() => props.transcription, (newVal) => {
  if (newVal && newVal.trim()) {
    localTranscription.value = newVal
    isTranscribing.value = false
    // Не показываем автоматически - пользователь сам решит, когда показать
  } else if (newVal === '') {
    // Если транскрипция пустая, сохраняем "Не распознано", но не показываем
    localTranscription.value = 'Не распознано'
    isTranscribing.value = false
    // Не показываем автоматически
  }
}, { immediate: true })
</script>

<template>
  <div class="voice-message">
    <!-- Скрытый аудио элемент -->
    <!-- src не устанавливается заранее, чтобы избежать запросов к несуществующим файлам -->
    <audio
      ref="audioRef"
      preload="none"
      @play="handlePlay"
      @pause="handlePause"
      @ended="handleEnded"
      @timeupdate="handleTimeUpdate"
      @loadedmetadata="handleLoadedMetadata"
      @durationchange="handleLoadedMetadata"
      @error="handleAudioError" />
    
    <!-- Плеер -->
    <div class="voice-player">
      <!-- Кнопка воспроизведения -->
      <button
        class="play-button"
        @click="togglePlay">
        <i-custom-play v-if="!isPlaying" class="play-icon" />
        <i-custom-pause v-else class="pause-icon" />
      </button>
      
      <!-- Волны и информация -->
      <div class="player-content">
        <!-- Визуализация волн -->
        <div 
          class="waveform"
          @click="handleWaveformClick">
          <div
            v-for="(style, index) in barStyles"
            :key="index"
            class="wave-bar"
            :style="style" />
        </div>
        
        <!-- Время и размер -->
        <div class="time-info">
          {{ timeInfo }}
        </div>
      </div>
      
      <!-- Кнопка транскрибации -->
      <button 
        class="transcribe-button" 
        @click="handleTranscribe"
        :disabled="isTranscribing || !canTranscribe"
        :title="!canTranscribe ? 'Дождитесь загрузки сообщения' : (showTranscription ? 'Скрыть транскрипцию' : 'Показать транскрипцию')">
        <img 
          v-if="!isTranscribing"
          :src="transcribeIconSrc" 
          alt="Transcribe" 
          class="transcribe-icon"
          :class="{ 'opacity-40': !canTranscribe }" />
        <div v-else class="transcribe-loading">
          <svg class="animate-spin" width="16" height="16" viewBox="0 0 24 24" fill="none">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
          </svg>
        </div>
      </button>
    </div>
    
    <!-- Транскрипция -->
    <div v-if="showTranscription && localTranscription" class="transcription" :class="{ 'transcription-empty': localTranscription === 'Не распознано' || localTranscription === 'Ошибка распознавания речи' || localTranscription === 'Не удалось выполнить транскрибацию' || localTranscription === 'Ошибка при транскрибации' }">
      {{ localTranscription }}
    </div>
  </div>
</template>

<style scoped>
.voice-message {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  width: 100%;
}

.voice-player {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
}

.play-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: #8769A9;
  color: white;
  border: none;
  cursor: pointer;
  transition: all 0.2s;
  flex-shrink: 0;
}

.play-button :deep(svg) {
  width: 12px;
  height: 12px;
}

.play-button .play-icon {
  margin-left: 2px;
  width: 16px;
  height: 16px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.play-button .pause-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
}

.player-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  min-width: 0;
}

.waveform {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 2px;
  height: 32px;
  cursor: pointer;
  padding: 4px 0;
}

.wave-bar {
  flex: 1;
  max-width: 4px;
  min-width: 2px;
  border-radius: 2px;
  transition: background 0.15s, height 0.1s;
  position: relative;
  pointer-events: none; /* Пропускаем клик на родительский waveform */
}

.time-info {
  font-size: 0.75rem;
  color: #64748b;
  font-variant-numeric: tabular-nums;
}

.transcribe-button {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  background: transparent;
  border: none;
  cursor: pointer;
  padding: 0;
  flex-shrink: 0;
}

.transcribe-icon {
  width: 21px;
  height: 21px;
  object-fit: contain;
}



.transcribe-loading {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 21px;
  height: 21px;
  color: #8769A9;
}

.transcription {
  padding: 0;
  background: transparent;
  border: none;
  font-family: 'Inter', sans-serif;
  font-weight: 400;
  font-size: 14px;
  color: rgba(45, 46, 47, 1);
  line-height: 1.5;
}

.transcription-empty {
  color: rgba(45, 46, 47, 1);
}
</style>
