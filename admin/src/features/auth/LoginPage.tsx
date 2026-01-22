import { useState } from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useLogin } from './api/useAuth';
import { cn } from '@/lib/utils';
import { GradientBackground } from '@/components/layout/GradientBackground';
import { ParticlesCanvas } from '@/components/layout/ParticlesCanvas';
import { Checkbox } from '@/components/ui/checkbox';

export function LoginPage() {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [showPassword, setShowPassword] = useState(false);
    const [rememberMe, setRememberMe] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const navigate = useNavigate();
    const location = useLocation();
    const login = useLogin();

    const from = (location.state as { from?: { pathname: string } })?.from?.pathname || '/';

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError(null);

        if (!email || !password) {
            setError('Заполните все поля');
            return;
        }

        try {
            await login.mutateAsync({ email, password });
            navigate(from, { replace: true });
        } catch (err: unknown) {
            const error = err as { response?: { data?: { success?: boolean; message?: string } } };
            setError(error.response?.data?.message || 'Ошибка авторизации');
        }
    };

    return (
        <div className="min-h-screen flex items-center justify-center p-6 bg-dark-900">
            {/* Gradient Background - z-0 */}
            <GradientBackground />

            {/* Particles Canvas - z-1 */}
            <ParticlesCanvas />

            {/* Login Card - z-10 */}
            <div className="relative z-10 w-full max-w-4xl">
                <div className="glass-panel rounded-3xl overflow-hidden flex flex-col md:flex-row shadow-2xl">

                    {/* Left Side - Video with Logo */}
                    <div className="relative w-full md:w-1/2 min-h-[240px] md:min-h-[480px] overflow-hidden">
                        {/* Video Background */}
                        <video
                            autoPlay
                            muted
                            loop
                            playsInline
                            className="absolute inset-0 w-full h-full object-cover"
                        >
                            <source src={`${import.meta.env.BASE_URL}/videos/intro.mp4`} type="video/mp4" />
                        </video>

                        {/* Dark overlay for better logo visibility */}
                        <div className="absolute inset-0 bg-dark-900/30" />

                        {/* Logo Overlay */}
                        <div className="absolute inset-0 flex items-center justify-center z-10">
                            <div className="w-24 h-24 rounded-full glass-panel flex items-center justify-center">
                                <img
                                    src={`${import.meta.env.BASE_URL}/logo-small.png`}
                                    alt="Docwise"
                                    className="w-12 h-12 object-contain"
                                />
                            </div>
                        </div>
                    </div>
                    {/* Right Side - Form (Dark Glass Style) */}
                    <div className="flex-1 p-8 md:p-10">
                        {/* Title */}
                        <div className="mb-8">
                            <h1 className="text-2xl font-bold text-white">Авторизация</h1>
                        </div>

                        {/* Error Alert */}
                        {error && (
                            <div className="mb-6 p-4 rounded-2xl bg-red-500/10 border border-red-500/20 text-red-400 text-sm">
                                {error}
                            </div>
                        )}

                        {/* Form */}
                        <form onSubmit={handleSubmit} className="space-y-5">
                            {/* Email */}
                            <div>
                                <label htmlFor="email" className="block text-sm font-medium text-slate-300 mb-2">
                                    Логин
                                </label>
                                <input
                                    id="email"
                                    type="email"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    placeholder="Введите логин"
                                    className="glass-input w-full px-4 py-3 rounded-2xl text-sm"
                                    autoComplete="email"
                                />
                            </div>

                            {/* Password */}
                            <div>
                                <label htmlFor="password" className="block text-sm font-medium text-slate-300 mb-2">
                                    Пароль
                                </label>
                                <div className="relative">
                                    <input
                                        id="password"
                                        type={showPassword ? 'text' : 'password'}
                                        value={password}
                                        onChange={(e) => setPassword(e.target.value)}
                                        placeholder="Введите пароль"
                                        className="glass-input w-full px-4 py-3 pr-12 rounded-2xl text-sm"
                                        autoComplete="current-password"
                                    />
                                    <button
                                        type="button"
                                        onClick={() => setShowPassword(!showPassword)}
                                        className="absolute right-4 top-1/2 -translate-y-1/2 text-slate-400 hover:text-white transition"
                                    >
                                        {showPassword ? (
                                            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
                                                <path strokeLinecap="round" strokeLinejoin="round" d="M3.98 8.223A10.477 10.477 0 001.934 12C3.226 16.338 7.244 19.5 12 19.5c.993 0 1.953-.138 2.863-.395M6.228 6.228A10.45 10.45 0 0112 4.5c4.756 0 8.773 3.162 10.065 7.498a10.523 10.523 0 01-4.293 5.774M6.228 6.228L3 3m3.228 3.228l3.65 3.65m7.894 7.894L21 21m-3.228-3.228l-3.65-3.65m0 0a3 3 0 10-4.243-4.243m4.242 4.242L9.88 9.88" />
                                            </svg>
                                        ) : (
                                            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" strokeWidth={1.5} stroke="currentColor">
                                                <path strokeLinecap="round" strokeLinejoin="round" d="M2.036 12.322a1.012 1.012 0 010-.639C3.423 7.51 7.36 4.5 12 4.5c4.638 0 8.573 3.007 9.963 7.178.07.207.07.431 0 .639C20.577 16.49 16.64 19.5 12 19.5c-4.638 0-8.573-3.007-9.963-7.178z" />
                                                <path strokeLinecap="round" strokeLinejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                                            </svg>
                                        )}
                                    </button>
                                </div>
                            </div>

                            {/* Remember Me */}
                            <div className="flex items-center gap-2">
                                <Checkbox
                                    id="remember"
                                    checked={rememberMe}
                                    onCheckedChange={(checked) => setRememberMe(checked as boolean)}
                                />
                                <label
                                    htmlFor="remember"
                                    className="text-sm text-slate-400 cursor-pointer select-none"
                                >
                                    Запомнить для этого устройства
                                </label>
                            </div>

                            {/* Submit Button */}
                            <button
                                type="submit"
                                disabled={login.isPending}
                                className={cn(
                                    'btn-primary w-full py-3.5 rounded-2xl font-semibold text-sm',
                                    login.isPending && 'opacity-70 cursor-not-allowed'
                                )}
                            >
                                {login.isPending ? (
                                    <span className="flex items-center justify-center gap-2">
                                        <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                                        </svg>
                                        Вход...
                                    </span>
                                ) : (
                                    'Войти в систему'
                                )}
                            </button>

                            {/* Forgot Password */}
                            <div className="text-center">
                                <button type="button" className="text-sm text-primary-400 hover:text-primary-300 hover:underline transition">
                                    Забыли пароль?
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            </div>
        </div>
    );
}
