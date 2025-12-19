import { marked } from 'marked'

const renderer = {
  link({ href, title, tokens }) {
    const text = this.parser.parseInline(tokens)
    const titleAttr = title ? ` title="${title}"` : ''
    return `<a href="${href}"${titleAttr} target="_blank" rel="noopener noreferrer">${text}</a>`
  },
}

// Настройка marked
marked.use({
  gfm: true, // GitHub Flavored Markdown
  breaks: true, // Перенос строк при Enter
  renderer,
})

/**
 * Парсит markdown текст в HTML
 * @param {string} text - Исходный текст
 * @returns {string} HTML строка
 */
export const parseMarkdown = (text) => {
  if (!text) return ''
  // marked.parse может возвращать Promise, если используются асинхронные расширения,
  // но в базовой конфигурации это синхронная операция.
  // На всякий случай обрабатываем как синхронную, так как basic setup.
  const result = marked.parse(text)
  return result
}
