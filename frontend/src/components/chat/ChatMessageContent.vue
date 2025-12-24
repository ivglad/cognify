<script setup>
import { parseMarkdown } from '@/utils/marked'
import { ref, computed, watch, nextTick } from 'vue'
import { useChatStore } from '@/stores/chat/useChatStore'

const props = defineProps({
  content: {
    type: String,
    required: true,
  },
  type: {
    type: String,
    required: true,
    validator: (value) => ['user', 'bot'].includes(value),
  },
  isLocal: {
    type: Boolean,
    default: false,
  },
  isNew: {
    type: Boolean,
    default: false,
  },
  messageId: {
    type: [String, Number],
    required: false,
  },
  enableAnimation: {
    type: Boolean,
    default: true,
  },
})

// Импортируем store для сброса флага isNew
const { markMessageAsAnimated } = useChatStore()

const containerRef = ref(null)
const processedContent = ref('')
const isAnimating = ref(false)

const shouldAnimate = computed(() => {
  return (
    props.type === 'bot' &&
    props.enableAnimation &&
    !props.isLocal &&
    props.isNew &&
    props.content.length > 0
  )
})

/**
 * Подготовка HTML к анимации:
 * Оборачивает слова в span для анимации
 */
const prepareHtmlForAnimation = (html) => {
  const parser = new DOMParser()
  const doc = parser.parseFromString(html, 'text/html')

  const processNode = (node) => {
    // Пропускаем код, таблицы и медиа для пословной анимации
    if (['PRE', 'CODE', 'IMG', 'TABLE'].includes(node.nodeName)) {
      if (node.nodeType === Node.ELEMENT_NODE) {
        node.classList.add('anim-word')
        node.style.opacity = '0'
        node.style.transition = 'opacity 0.2s ease-out'
      }
      return
    }

    if (node.nodeType === Node.TEXT_NODE) {
      const text = node.textContent
      // Если текст пустой или только пробелы, оставляем как есть,
      // но если это важные пробелы внутри контента, они сохранятся.
      if (!text) return

      // Разбиваем на слова, сохраняя пробелы через capture group
      const words = text.split(/(\s+)/)

      const fragment = document.createDocumentFragment()
      words.forEach((word) => {
        if (!word) return

        // Если это просто пробелы - оставляем текстовым узлом
        if (/^\s+$/.test(word)) {
          fragment.appendChild(document.createTextNode(word))
        } else {
          // Если слово - оборачиваем
          const span = document.createElement('span')
          span.textContent = word
          span.className = 'anim-word'
          span.style.opacity = '0'
          span.style.transition = 'opacity 0.2s ease-out'
          span.style.display = 'inline'

          fragment.appendChild(span)
        }
      })

      node.parentNode.replaceChild(fragment, node)
      return
    }

    // Рекурсивно обрабатываем дочерние элементы
    if (node.childNodes && node.childNodes.length > 0) {
      const children = Array.from(node.childNodes)
      children.forEach(processNode)
    }
  }

  // Обрабатываем все узлы body
  Array.from(doc.body.childNodes).forEach(processNode)

  return doc.body.innerHTML
}

const runAnimation = () => {
  if (!containerRef.value) return

  // Находим все скрытые элементы
  const elements = containerRef.value.querySelectorAll('.anim-word')
  if (elements.length === 0) {
    finishAnimation()
    return
  }

  isAnimating.value = true
  let index = 0

  // Скорость анимации
  const delay = 15
  const batchSize = 1

  const animateNext = () => {
    // Если компонент размонтирован или анимация остановлена
    if (!isAnimating.value) return

    if (index >= elements.length) {
      finishAnimation()
      return
    }

    for (let i = 0; i < batchSize && index < elements.length; i++) {
      const el = elements[index++]
      el.style.opacity = '1'
    }

    setTimeout(() => {
      requestAnimationFrame(animateNext)
    }, delay)
  }

  requestAnimationFrame(animateNext)
}

const finishAnimation = () => {
  isAnimating.value = false
  if (props.messageId) {
    markMessageAsAnimated(props.messageId)
  }
}

const handleContentClick = async (event) => {
  const copyBtn = event.target.closest('.copy-code-btn')
  if (!copyBtn) return

  const container = copyBtn.closest('.code-block-container')
  const codeElement = container?.querySelector('code')
  
  if (codeElement) {
    const textToCopy = codeElement.innerText
    
    try {
      // Пытаемся использовать современный API
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(textToCopy)
      } else {
        // Fallback для небезопасных соединений (HTTP)
        const textArea = document.createElement('textarea')
        textArea.value = textToCopy
        textArea.style.position = 'fixed'
        textArea.style.left = '-9999px'
        textArea.style.top = '0'
        document.body.appendChild(textArea)
        textArea.focus()
        textArea.select()
        document.execCommand('copy')
        textArea.remove()
      }
      
      // Визуальный фидбек
      const originalText = copyBtn.innerHTML
      copyBtn.innerHTML = 'Copied!'
      copyBtn.classList.add('copied')
      
      setTimeout(() => {
        copyBtn.innerHTML = originalText
        copyBtn.classList.remove('copied')
      }, 2000)
    } catch (err) {
      console.error('Failed to copy: ', err)
    }
  }
}

const resetAnimation = () => {
  isAnimating.value = false
}

const updateContent = () => {
  const html = parseMarkdown(props.content)

  if (shouldAnimate.value) {
    // Если анимация уже идет, сбрасываем?
    // Обычно контент приходит целиком сразу (согласно анализу), так что это ок.
    processedContent.value = prepareHtmlForAnimation(html)
    resetAnimation()
    nextTick(() => {
      runAnimation()
    })
  } else {
    processedContent.value = html
    resetAnimation()
  }
}

watch(() => [props.content, shouldAnimate.value], updateContent, {
  immediate: true,
})
</script>

<template>
  <div class="leading-relaxed">
    <div
      v-if="type === 'user'"
      class="whitespace-pre-wrap break-words"
      v-text="content" />

    <!-- 
      Контейнер для HTML. 
      markdown-content класс стилизует заголовки, списки и т.д.
    -->
    <div
      v-else
      ref="containerRef"
      class="markdown-content"
      v-html="processedContent"
      @click="handleContentClick" />

    <Divider
      v-if="content && type !== 'user'"
      class="assistant-divider-end bg-surface-400" />
  </div>
</template>

<style scoped>
/* Стили для markdown контента */
.markdown-content,
.markdown-content * {
  user-select: text;
}
.markdown-content :deep(p) {
  margin-bottom: 1em;
}
.markdown-content :deep(p:last-child) {
  margin-bottom: 0;
}
.markdown-content :deep(strong) {
  font-weight: 600;
}
.markdown-content :deep(em) {
  font-style: italic;
}
.markdown-content :deep(a) {
  color: var(--primary-color, #3b82f6);
  text-decoration: underline;
}
.markdown-content :deep(code) {
  background-color: var(--surface-100, #f3f4f6);
  padding: 0.125rem 0.25rem;
  border-radius: 0.25rem;
  font-family: monospace;
  font-size: 0.875em;
}
.markdown-content :deep(pre code) {
  background-color: transparent;
  padding: 0;
  color: inherit;
  font-size: 0.875em;
}

/* Стили для контейнера кода с заголовком */
.markdown-content :deep(.code-block-container) {
  background-color: var(--surface-50, #f9fafb);
  border-radius: 0.5rem;
  margin-bottom: 1rem;
  overflow: hidden;
  border: 1px solid var(--surface-200, #e5e7eb);
}

.markdown-content :deep(.code-block-header) {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.5rem 1rem;
  background-color: var(--surface-100, #f3f4f6);
  border-bottom: 1px solid var(--surface-200, #e5e7eb);
  font-family: sans-serif;
  font-size: 0.75rem;
  color: var(--surface-500, #6b7280);
  text-transform: lowercase;
}

.markdown-content :deep(.code-block-lang) {
  font-weight: 600;
}

.markdown-content :deep(.copy-code-btn) {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  cursor: pointer;
  background: transparent;
  border: none;
  color: inherit;
  font-size: 0.75rem;
  padding: 0.25rem 0.5rem;
  border-radius: 0.25rem;
  transition: all 0.2s;
}

.markdown-content :deep(.copy-code-btn:hover) {
  background-color: var(--surface-200, #e5e7eb);
  color: var(--surface-900, #111827);
}

.markdown-content :deep(.copy-code-btn.copied) {
  color: #059669; /* Emerald-600 */
}

.markdown-content :deep(pre) {
  margin: 0;
  padding: 1rem;
  background-color: transparent;
  border-radius: 0;
  overflow-x: auto;
}

.markdown-content :deep(.hljs) {
  background: transparent;
  color: #24292e; /* Цвет текста для github light */
}
.markdown-content :deep(ul),
.markdown-content :deep(ol) {
  padding-left: 1.5rem;
  margin-bottom: 1em;
}
.markdown-content :deep(ul) {
  list-style-type: disc;
}
.markdown-content :deep(ol) {
  list-style-type: decimal;
}
.markdown-content :deep(blockquote) {
  border-left: 4px solid var(--surface-300, #d1d5db);
  padding-left: 1rem;
  margin-left: 0;
  margin-right: 0;
  font-style: italic;
  color: var(--surface-600, #4b5563);
}

/* Стили для анимируемых элементов */
:deep(.anim-word) {
  will-change: opacity;
}
</style>
