import { marked } from 'marked'
import hljs from 'highlight.js/lib/common'
import 'highlight.js/styles/github.css'

const renderer = {
  link({ href, title, tokens }) {
    const text = this.parser.parseInline(tokens)
    const titleAttr = title ? ` title="${title}"` : ''
    return `<a href="${href}"${titleAttr} target="_blank" rel="noopener noreferrer">${text}</a>`
  },
  code({ text, lang }) {
    const validLanguage = hljs.getLanguage(lang) ? lang : 'plaintext'
    const highlightedCode = hljs.highlight(text, { language: validLanguage }).value

    return `
      <div class="code-block-container" data-lang="${validLanguage}">
        <div class="code-block-header">
          <span class="code-block-lang">${validLanguage}</span>
          <button class="copy-code-btn" type="button">
            <span class="copy-icon"></span>
            Copy
          </button>
        </div>
        <pre><code class="hljs language-${validLanguage}">${highlightedCode}</code></pre>
      </div>
    `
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
