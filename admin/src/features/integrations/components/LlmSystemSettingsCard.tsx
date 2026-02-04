import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Loader2 } from 'lucide-react';
import { useLlmSystemSettings, useUpdateLlmSystemSettings } from '../api';

export function LlmSystemSettingsCard() {
  const { data: settings, isLoading } = useLlmSystemSettings();
  const updateMutation = useUpdateLlmSystemSettings();

  const [contextLimit, setContextLimit] = useState<string>('');
  const [historyLimit, setHistoryLimit] = useState<string>('');

  // Инициализация формы при загрузке данных
  useEffect(() => {
    if (settings) {
      setContextLimit(settings.context_token_limit.toString());
      setHistoryLimit(settings.history_token_limit.toString());
    }
  }, [settings]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    // Валидация
    const context = parseInt(contextLimit);
    const history = parseInt(historyLimit);

    if (isNaN(context) || isNaN(history)) return;

    await updateMutation.mutateAsync({
      context_token_limit: context,
      history_token_limit: history,
    });
  };

  const isDirty =
    settings &&
    (settings.context_token_limit.toString() !== contextLimit ||
      settings.history_token_limit.toString() !== historyLimit);

  if (isLoading) {
    return (
      <Card className="glass-panel bg-dark-900/50 mb-6 border-white/10">
        <CardContent className="flex justify-center p-6">
          <Loader2 className="text-primary-500 h-6 w-6 animate-spin" />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="glass-panel bg-dark-900/50 mb-6 border-white/10">
      <CardHeader>
        <CardTitle className="text-xl text-white">Общие настройки LLM</CardTitle>
        <p className="mt-1 text-sm text-slate-400">
          Управление глобальными лимитами токенов для всех моделей
        </p>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="flex flex-col gap-6 md:flex-row md:items-start">
          <div className="w-full flex-1 space-y-2">
            <Label htmlFor="context_limit" className="text-slate-300">
              Лимит токенов контекста
            </Label>
            <div className="relative">
              <Input
                id="context_limit"
                type="number"
                min={256}
                max={65536}
                value={contextLimit}
                onChange={(e) => setContextLimit(e.target.value)}
                className="glass-input border-white/10 text-white"
                placeholder="8192"
              />
            </div>
            <p className="text-xs text-slate-500">
              Максимум токенов которые попадают в контекст LLM
            </p>
          </div>

          <div className="w-full flex-1 space-y-2">
            <Label htmlFor="history_limit" className="text-slate-300">
              Лимит токенов истории
            </Label>
            <div className="relative">
              <Input
                id="history_limit"
                type="number"
                min={0}
                max={65536}
                value={historyLimit}
                onChange={(e) => setHistoryLimit(e.target.value)}
                className="glass-input border-white/10 text-white"
                placeholder="4096"
              />
            </div>
            <p className="text-xs text-slate-500">Максимум токенов истории чата которые попадают в контекст LLM</p>
          </div>

          <div className="w-full space-y-2 md:w-auto">
            <Label className="invisible block">Действие</Label>
            <Button
              type="submit"
              disabled={!isDirty || updateMutation.isPending}
              className="bg-primary-500 hover:bg-primary-600 w-full text-white md:w-auto"
            >
              {updateMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
              Сохранить
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}
