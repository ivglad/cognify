import { useEffect, useRef } from 'react';

interface Particle {
    x: number;
    y: number;
    vx: number;
    vy: number;
    size: number;
    baseAlpha: number;
    alpha: number;
}

export function ParticlesCanvas() {
    const canvasRef = useRef<HTMLCanvasElement>(null);

    useEffect(() => {
        const canvas = canvasRef.current;
        if (!canvas) return;

        const ctx = canvas.getContext('2d', { alpha: true });
        if (!ctx) return;

        let width = 0;
        let height = 0;
        let particles: Particle[] = [];
        let animationId: number;

        // Optimization: Reduce particle count
        // Mobile (< 768px): 40 particles
        // Desktop: 80 particles
        const getParticleCount = () => window.innerWidth < 768 ? 40 : 80;

        function resize() {
            width = canvas!.width = window.innerWidth;
            height = canvas!.height = window.innerHeight;
            // Re-create particles on resize to adjust density
            createParticles();
        }

        function createParticles() {
            particles = [];
            const count = getParticleCount();

            for (let i = 0; i < count; i++) {
                particles.push({
                    x: Math.random() * width,
                    y: Math.random() * height,
                    vx: (Math.random() - 0.5) * 0.3, // Slower movement
                    vy: (Math.random() - 0.5) * 0.3,
                    size: Math.random() * 2 + 0.5,
                    baseAlpha: Math.random() * 0.5 + 0.2,
                    alpha: 0,
                });
            }
        }

        function animate() {
            ctx!.clearRect(0, 0, width, height);

            // Time-based factor for smooth flickering
            const time = Date.now() * 0.002;

            particles.forEach((p, i) => {
                // Update position
                p.x += p.vx;
                p.y += p.vy;

                // Wrap around
                if (p.x < 0) p.x = width;
                if (p.x > width) p.x = 0;
                if (p.y < 0) p.y = height;
                if (p.y > height) p.y = 0;

                // Flickering alpha
                p.alpha = p.baseAlpha + Math.sin(time + p.x) * 0.15;

                // Draw particle
                // Optimization: Removed shadowBlur (expensive)
                // Optimization: Batch rendering could go here but low count makes individual arc acceptable
                ctx!.beginPath();
                ctx!.arc(p.x, p.y, p.size, 0, Math.PI * 2);
                ctx!.fillStyle = `rgba(34, 158, 217, ${p.alpha})`; // primary-500
                ctx!.fill();

                // Draw connections
                // Optimization: Squared distance check to avoid Math.sqrt
                // MAX_DIST = 100, so MAX_DIST_SQ = 10000
                for (let j = i + 1; j < particles.length; j++) {
                    const p2 = particles[j];
                    const dx = p.x - p2.x;
                    const dy = p.y - p2.y;
                    const distSq = dx * dx + dy * dy;

                    if (distSq < 10000) {
                        ctx!.beginPath();
                        ctx!.moveTo(p.x, p.y);
                        ctx!.lineTo(p2.x, p2.y);
                        // Approximate alpha based on squared distance for speed
                        // 1 - (distSq / 10000)
                        const opacity = 0.15 * (1 - distSq / 10000);
                        ctx!.strokeStyle = `rgba(34, 158, 217, ${opacity})`;
                        ctx!.lineWidth = 0.5;
                        ctx!.stroke();
                    }
                }
            });

            animationId = requestAnimationFrame(animate);
        }

        resize();
        animate();

        // Throttle resize
        let resizeTimeout: ReturnType<typeof setTimeout>;
        const handleResize = () => {
            clearTimeout(resizeTimeout);
            resizeTimeout = setTimeout(resize, 200);
        };

        window.addEventListener('resize', handleResize);

        return () => {
            window.removeEventListener('resize', handleResize);
            cancelAnimationFrame(animationId);
        };
    }, []);

    return (
        <canvas
            ref={canvasRef}
            id="particles-canvas"
            className="absolute inset-0 w-full h-full z-[1] opacity-60 pointer-events-none"
        />
    );
}
