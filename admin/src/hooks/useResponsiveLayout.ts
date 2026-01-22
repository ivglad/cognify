import { useState, useEffect, useRef } from 'react';
import { useAppSelector } from '@/app/store';
import { selectAIChatOpen } from '@/features/ai-chat';

/**
 * Hook для определения доступной ширины контента с учетом открытого AI чата
 * Возвращает актуальную ширину main контейнера
 */
export function useResponsiveLayout() {
  const isChatOpen = useAppSelector(selectAIChatOpen);
  const [contentWidth, setContentWidth] = useState(0);
  const mainRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    // Находим main элемент
    const mainElement = document.querySelector('main');
    mainRef.current = mainElement;

    const updateWidth = () => {
      if (mainRef.current) {
        setContentWidth(mainRef.current.offsetWidth);
      }
    };

    // Обновляем при монтировании
    updateWidth();

    // Слушаем resize окна
    window.addEventListener('resize', updateWidth);

    // Используем ResizeObserver для отслеживания изменений размера main
    const resizeObserver = new ResizeObserver(updateWidth);
    if (mainRef.current) {
      resizeObserver.observe(mainRef.current);
    }

    return () => {
      window.removeEventListener('resize', updateWidth);
      resizeObserver.disconnect();
    };
  }, []);

  // Обновляем ширину при изменении состояния чата
  useEffect(() => {
    // Небольшая задержка для завершения анимации
    const timer = setTimeout(() => {
      if (mainRef.current) {
        setContentWidth(mainRef.current.offsetWidth);
      }
    }, 350); // 300ms анимация + 50ms буфер

    return () => clearTimeout(timer);
  }, [isChatOpen]);

  // Определяем breakpoints на основе доступной ширины
  const isMobile = contentWidth < 768;
  const isTablet = contentWidth < 1280;
  const isDesktop = contentWidth >= 1280;

  return {
    contentWidth,
    isMobile,
    isTablet,
    isDesktop,
    isChatOpen,
  };
}
