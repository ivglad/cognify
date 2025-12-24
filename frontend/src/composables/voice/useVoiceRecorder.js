/**
 * Composable для записи голоса с визуализацией
 */
export const useVoiceRecorder = () => {
  const isRecording = ref(false)
  const isPaused = ref(false)
  const error = ref(null)
  const audioBlob = ref(null)
  const audioUrl = ref(null)
  const duration = ref(0)

  // Web Audio API refs
  const analyser = ref(null)
  const audioContext = ref(null)
  const mediaStream = ref(null)
  const mediaRecorder = ref(null)
  const audioChunks = ref([])
  
  // Данные визуализации для сохранения
  const waveformData = ref([])

  // Timer for duration
  let durationInterval = null
  let startTime = null
  let waveformInterval = null
  
  // Promise resolver для ожидания готовности blob
  let stopResolve = null

  /**
   * Инициализирует аудио-контекст и анализатор
   */
  const initAudioContext = async (stream) => {
    audioContext.value = new (window.AudioContext || window.webkitAudioContext)()
    analyser.value = audioContext.value.createAnalyser()
    
    // Настройки анализатора для плавной визуализации
    analyser.value.fftSize = 256
    analyser.value.smoothingTimeConstant = 0.8

    const source = audioContext.value.createMediaStreamSource(stream)
    source.connect(analyser.value)
  }

  /**
   * Начинает запись
   */
  const startRecording = async () => {
    try {
      error.value = null
      audioChunks.value = []
      audioBlob.value = null
      audioUrl.value = null
      duration.value = 0

      // Проверяем доступность API
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        // Проверяем, не HTTP ли это
        if (window.location.protocol === 'http:' && window.location.hostname !== 'localhost') {
          error.value = 'Запись голоса доступна только по HTTPS'
        } else {
          error.value = 'Ваш браузер не поддерживает запись аудио'
        }
        return
      }

      // Запрашиваем доступ к микрофону
      mediaStream.value = await navigator.mediaDevices.getUserMedia({ 
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        } 
      })

      // Инициализируем аудио-контекст для визуализации
      await initAudioContext(mediaStream.value)

      // Создаем MediaRecorder
      const mimeType = getSupportedMimeType()
      mediaRecorder.value = new MediaRecorder(mediaStream.value, {
        mimeType,
      })

      mediaRecorder.value.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunks.value.push(event.data)
        }
      }

      mediaRecorder.value.onstop = () => {
        // mimeType сохранен в замыкании, так как mediaRecorder может быть уже null
        audioBlob.value = new Blob(audioChunks.value, { type: mimeType })
        audioUrl.value = URL.createObjectURL(audioBlob.value)
        // Очищаем ресурсы после формирования blob
        cleanup()
        // Резолвим Promise если есть
        if (stopResolve) {
          stopResolve()
          stopResolve = null
        }
      }

      // Начинаем запись
      mediaRecorder.value.start(100) // Собираем данные каждые 100ms
      isRecording.value = true
      isPaused.value = false
      waveformData.value = []

      // Запускаем таймер
      startTime = Date.now()
      durationInterval = setInterval(() => {
        if (!isPaused.value) {
          duration.value = Math.floor((Date.now() - startTime) / 1000)
        }
      }, 100)
      
      // Собираем данные для визуализации волн
      waveformInterval = setInterval(() => {
        if (analyser.value && isRecording.value) {
          const bufferLength = analyser.value.frequencyBinCount
          const dataArray = new Uint8Array(bufferLength)
          analyser.value.getByteFrequencyData(dataArray)
          
          // Берем среднее значение для одного столбика
          let sum = 0
          const range = Math.floor(bufferLength * 0.5)
          for (let i = 0; i < range; i++) {
            sum += dataArray[i]
          }
          const average = sum / range
          const normalized = Math.min(1, average / 128)
          
          waveformData.value.push(normalized)
          
          // Ограничиваем количество точек
          if (waveformData.value.length > 50) {
            waveformData.value.shift()
          }
        }
      }, 100)

    } catch (err) {
      console.error('Failed to start recording:', err)
      
      if (err.name === 'NotAllowedError') {
        error.value = 'Доступ к микрофону запрещен'
      } else if (err.name === 'NotFoundError') {
        error.value = 'Микрофон не найден'
      } else {
        error.value = 'Ошибка записи: ' + err.message
      }
      
      cleanup()
    }
  }

  /**
   * Останавливает запись и возвращает Promise
   * @returns {Promise} - резолвится когда blob готов
   */
  const stopRecording = () => {
    return new Promise((resolve) => {
      if (mediaRecorder.value && isRecording.value) {
        stopResolve = resolve
        mediaRecorder.value.stop()
        isRecording.value = false
        isPaused.value = false
        
        clearInterval(durationInterval)
        clearInterval(waveformInterval)
        // cleanup вызывается в onstop после формирования blob
      } else {
        resolve()
      }
    })
  }

  /**
   * Приостанавливает запись
   */
  const pauseRecording = () => {
    if (mediaRecorder.value && isRecording.value && !isPaused.value) {
      mediaRecorder.value.pause()
      isPaused.value = true
    }
  }

  /**
   * Возобновляет запись
   */
  const resumeRecording = () => {
    if (mediaRecorder.value && isRecording.value && isPaused.value) {
      mediaRecorder.value.resume()
      isPaused.value = false
    }
  }

  /**
   * Отменяет запись без сохранения
   */
  const cancelRecording = () => {
    if (mediaRecorder.value && isRecording.value) {
      mediaRecorder.value.stop()
      audioChunks.value = []
      audioBlob.value = null
      audioUrl.value = null
    }
    
    isRecording.value = false
    isPaused.value = false
    duration.value = 0
    waveformData.value = []
    
    clearInterval(durationInterval)
    clearInterval(waveformInterval)
    cleanup()
  }

  /**
   * Очищает ресурсы
   */
  const cleanup = () => {
    // Останавливаем все треки медиа-потока
    if (mediaStream.value) {
      mediaStream.value.getTracks().forEach(track => track.stop())
      mediaStream.value = null
    }

    // Закрываем аудио-контекст
    if (audioContext.value && audioContext.value.state !== 'closed') {
      audioContext.value.close()
      audioContext.value = null
    }

    analyser.value = null
    mediaRecorder.value = null
  }

  /**
   * Возвращает поддерживаемый MIME-тип для записи
   * Приоритет: OGG (для совместимости с Yandex SpeechKit), затем WebM
   */
  const getSupportedMimeType = () => {
    const types = [
      'audio/ogg;codecs=opus',  // Приоритет OGG для Yandex SpeechKit
      'audio/ogg',
      'audio/webm;codecs=opus',
      'audio/webm',
      'audio/mp4',
    ]
    
    for (const type of types) {
      if (MediaRecorder.isTypeSupported(type)) {
        return type
      }
    }
    
    // Fallback на OGG вместо WebM
    return 'audio/ogg'
  }

  /**
   * Форматирует длительность в mm:ss
   */
  const formattedDuration = computed(() => {
    const mins = Math.floor(duration.value / 60)
    const secs = duration.value % 60
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`
  })

  // Cleanup при размонтировании
  onUnmounted(() => {
    cancelRecording()
  })

  return {
    // State
    isRecording,
    isPaused,
    error,
    audioBlob,
    audioUrl,
    duration,
    formattedDuration,
    analyser,
    waveformData,
    
    // Methods
    startRecording,
    stopRecording,
    pauseRecording,
    resumeRecording,
    cancelRecording,
  }
}

