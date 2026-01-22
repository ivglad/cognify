import { useLocation, useOutlet } from 'react-router-dom';
import { useRef, useEffect, useState } from 'react';

export function AnimatedOutlet() {
  const location = useLocation();
  const outlet = useOutlet();
  const [displayedOutlet, setDisplayedOutlet] = useState(outlet);
  const [isAnimating, setIsAnimating] = useState(false);
  const prevPathRef = useRef(location.pathname);

  useEffect(() => {
    // Если путь изменился — запускаем анимацию
    if (prevPathRef.current !== location.pathname) {
      setIsAnimating(true);
      
      // Через 150ms (fade-out) меняем контент и запускаем fade-in
      const timeout = setTimeout(() => {
        setDisplayedOutlet(outlet);
        setIsAnimating(false);
      }, 150);

      prevPathRef.current = location.pathname;
      return () => clearTimeout(timeout);
    }
  }, [location.pathname, outlet]);

  return (
    <div
      className={`transition-all duration-150 ease-out ${
        isAnimating 
          ? 'opacity-0 translate-y-2' 
          : 'opacity-100 translate-y-0'
      }`}
    >
      {displayedOutlet}
    </div>
  );
}
