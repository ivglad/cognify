import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Loader2, Eye, EyeOff, ChevronLeft, ChevronRight, Plus, X, Pencil, ShieldAlert, SlidersHorizontal, AlertCircle } from 'lucide-react';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '@/components/ui/tooltip';
import { DataTable, type Column } from '@/components/shared';
import { useDemoSettings, useUpdateDemoSettings, useDemoRequests, useCreateDemoRequest, useUpdateDemoLimits, useUpdateDemoRequest, useDeleteDemoRequest, useUnblockDemoRequest, useForceDeleteDemoRequest } from './api';
import { CreateDemoRequestSheet, EditDemoLimitsSheet, EditDemoRequestSheet, DeleteDemoRequestDialog } from './components';
import type { UpdateDemoSettingsDto, UpdateDemoRequestDto, DemoRequestItem } from './types';

const buildDemoRequestColumns = (
  onEdit: (row: DemoRequestItem) => void,
  onDelete: (row: DemoRequestItem) => void,
  onEditLimits: (row: DemoRequestItem) => void,
): Column<DemoRequestItem>[] => [
  {
    key: 'email_normalized',
    header: 'Email',
    mobileTitle: true,
    render: (row) => <span className="font-mono text-xs text-slate-200">{row.email_normalized}</span>,
  },
  {
    key: 'name',
    header: 'Имя / Компания',
    mobileSubtitle: true,
    render: (row) => (
      <div>
        <p className="text-slate-200">{row.name}</p>
        {row.company && <p className="text-xs text-slate-500">{row.company}</p>}
      </div>
    ),
  },
  {
    key: 'status',
    header: 'Статус',
    render: (row) => (
      <div>
        <DemoStatusBadge status={row.status} emailError={row.email_error} />
        {row.reason && <p className="mt-0.5 text-xs text-slate-500">{row.reason}</p>}
      </div>
    ),
  },
  {
    key: 'temp_password',
    header: 'Пароль',
    hideOnMobile: true,
    render: (row) => <PasswordCell password={row.temp_password} />,
  },
  {
    key: 'source',
    header: 'Источник',
    hideOnMobile: true,
    render: (row) => <span className="text-xs text-slate-400">{row.source ?? '—'}</span>,
  },
  {
    key: 'tenant',
    header: 'Организация',
    hideOnMobile: true,
    render: (row) => <span className="text-xs text-slate-400">{row.tenant?.name ?? '—'}</span>,
  },
  {
    key: 'created_at',
    header: 'Дата',
    hideOnMobile: true,
    render: (row) => (
      <span className="whitespace-nowrap text-xs text-slate-400">
        {new Date(row.created_at).toLocaleString('ru-RU', {
          day: '2-digit', month: '2-digit', year: '2-digit',
          hour: '2-digit', minute: '2-digit',
        })}
      </span>
    ),
  },
  {
    key: 'actions',
    header: '',
    className: 'w-28',
    hideOnMobile: true,
    render: (row) => (
      <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
        <button
          type="button"
          onClick={(e) => { e.stopPropagation(); onEdit(row); }}
          className="p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-white transition-colors"
          title="Редактировать"
        >
          <Pencil className="w-4 h-4" />
        </button>
        {row.tenant && (
          <button
            type="button"
            onClick={(e) => { e.stopPropagation(); onEditLimits(row); }}
            className="p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-primary-400 transition-colors"
            title="Лимиты"
          >
            <SlidersHorizontal className="w-4 h-4" />
          </button>
        )}
        <button
          type="button"
          onClick={(e) => { e.stopPropagation(); onDelete(row); }}
          className="p-2 rounded-lg hover:bg-white/10 text-slate-400 hover:text-amber-400 transition-colors"
          title="Управление доступом"
        >
          <ShieldAlert className="w-4 h-4" />
        </button>
      </div>
    ),
  },
];

export function DemoSettingsPage() {
  const { data: settings, isLoading } = useDemoSettings();
  const updateMutation = useUpdateDemoSettings();

  const [isEnabled, setIsEnabled] = useState(true);
  const [apiKey, setApiKey] = useState('');
  const [showApiKey, setShowApiKey] = useState(false);
  const [days, setDays] = useState('3');
  const [cooldownHours, setCooldownHours] = useState('72');
  const [throttlePerHour, setThrottlePerHour] = useState('10');
  const [throttlePerDay, setThrottlePerDay] = useState('30');
  const [managerEmails, setManagerEmails] = useState<string[]>([]);
  const [newManagerEmail, setNewManagerEmail] = useState('');
  const [requestsPage, setRequestsPage] = useState(1);
  const [createSheetOpen, setCreateSheetOpen] = useState(false);
  const [editRequest, setEditRequest] = useState<DemoRequestItem | null>(null);
  const [deleteRequest, setDeleteRequest] = useState<DemoRequestItem | null>(null);
  const [editLimitsRequest, setEditLimitsRequest] = useState<DemoRequestItem | null>(null);
  const { data: requestsData, isLoading: requestsLoading } = useDemoRequests(requestsPage);
  const createMutation = useCreateDemoRequest();
  const updateRequestMutation = useUpdateDemoRequest();
  const deleteRequestMutation = useDeleteDemoRequest();
  const unblockMutation = useUnblockDemoRequest();
  const forceDeleteMutation = useForceDeleteDemoRequest();
  const updateLimitsMutation = useUpdateDemoLimits();

  const [limits, setLimits] = useState({
    max_users: '1',
    max_documents: '3',
    max_storage_mb: '100',
    max_document_size_mb: '30',
    max_requests_per_day: '20',
    max_tokens_per_day: '250000',
    max_stt_seconds_per_day: '1800',
  });

  useEffect(() => {
    if (!settings) return;
    setIsEnabled(settings.is_enabled);
    setApiKey('');
    setDays(settings.days.toString());
    setCooldownHours(settings.cooldown_hours.toString());
    setThrottlePerHour(settings.throttle_per_hour.toString());
    setThrottlePerDay(settings.throttle_per_day.toString());
    setLimits({
      max_users: settings.limits.max_users.toString(),
      max_documents: settings.limits.max_documents.toString(),
      max_storage_mb: settings.limits.max_storage_mb.toString(),
      max_document_size_mb: settings.limits.max_document_size_mb.toString(),
      max_requests_per_day: settings.limits.max_requests_per_day.toString(),
      max_tokens_per_day: settings.limits.max_tokens_per_day.toString(),
      max_stt_seconds_per_day: settings.limits.max_stt_seconds_per_day.toString(),
    });
    setManagerEmails(settings.manager_emails ?? []);
  }, [settings]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    const dto: UpdateDemoSettingsDto = {
      is_enabled: isEnabled,
      days: parseInt(days) || 3,
      cooldown_hours: parseInt(cooldownHours) || 72,
      throttle_per_hour: parseInt(throttlePerHour) || 10,
      throttle_per_day: parseInt(throttlePerDay) || 30,
      limits: {
        max_users: parseInt(limits.max_users) || 0,
        max_documents: parseInt(limits.max_documents) || 0,
        max_storage_mb: parseInt(limits.max_storage_mb) || 0,
        max_document_size_mb: parseInt(limits.max_document_size_mb) || 0,
        max_requests_per_day: parseInt(limits.max_requests_per_day) || 0,
        max_tokens_per_day: parseInt(limits.max_tokens_per_day) || 0,
        max_stt_seconds_per_day: parseInt(limits.max_stt_seconds_per_day) || 0,
      },
    };

    if (apiKey !== '') {
      dto.api_key = apiKey;
    }

    dto.manager_emails = managerEmails;

    await updateMutation.mutateAsync(dto);
    setApiKey('');
  };

  if (isLoading) {
    return (
      <div className="flex flex-1 items-center justify-center p-8">
        <Loader2 className="h-8 w-8 animate-spin text-primary-500" />
      </div>
    );
  }

  return (
    <div className="space-y-4 p-4 lg:space-y-6 lg:p-8">
      {/* Заголовок */}
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center lg:gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white lg:text-4xl">
            Demo-доступ
          </h1>
          <p className="mt-1 text-sm text-slate-400 lg:text-base">
            Настройки пробного доступа для новых клиентов
          </p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4 lg:space-y-6">
        {/* Общее */}
        <Card className="glass-input border-white/10">
          <CardHeader>
            <CardTitle className="text-xl text-white">Общее</CardTitle>
            <p className="mt-1 text-sm text-slate-400">
              Основные параметры выдачи demo-доступа
            </p>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Включить/выключить */}
            <div className="flex items-center justify-between rounded-lg border border-white/5 bg-white/[0.02] px-4 py-3">
              <div>
                <p className="text-sm font-medium text-slate-200">
                  Разрешить создание demo-доступов
                </p>
                <p className="mt-0.5 text-xs text-slate-500">
                  Если выключено — публичная форма возвращает ошибку 503
                </p>
              </div>
              <Switch checked={isEnabled} onCheckedChange={setIsEnabled} />
            </div>

            {/* API ключ */}
            <div className="space-y-2">
              <Label className="text-slate-300">API-ключ формы (X-API-Key)</Label>
              {settings?.api_key_set && (
                <p className="text-xs text-slate-400">
                  Установлен:{' '}
                  <span className="font-mono text-emerald-400">{settings.api_key_hint}</span>
                  {' '}— оставьте поле пустым, чтобы не менять
                </p>
              )}
              <div className="relative">
                <Input
                  type={showApiKey ? 'text' : 'password'}
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                  placeholder={settings?.api_key_set ? '••••••••••••' : 'Введите ключ'}
                  className="glass-input border-white/10 text-white pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowApiKey((v) => !v)}
                  className="absolute inset-y-0 right-3 flex items-center text-slate-500 hover:text-slate-300 transition-colors"
                >
                  {showApiKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
              <p className="text-xs text-slate-500">
                Оставьте пустым, чтобы ключ не требовался
              </p>
            </div>

            {/* Срок и cooldown */}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label className="text-slate-300">Срок demo (дней)</Label>
                <Input
                  type="number"
                  min={1}
                  max={365}
                  value={days}
                  onChange={(e) => setDays(e.target.value)}
                  className="glass-input border-white/10 text-white"
                />
              </div>
              <div className="space-y-2">
                <Label className="text-slate-300">Cooldown повторной заявки (часов)</Label>
                <Input
                  type="number"
                  min={0}
                  max={8760}
                  value={cooldownHours}
                  onChange={(e) => setCooldownHours(e.target.value)}
                  className="glass-input border-white/10 text-white"
                />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Throttle */}
        <Card className="glass-input border-white/10">
          <CardHeader>
            <CardTitle className="text-xl text-white">Ограничения запросов формы</CardTitle>
            <p className="mt-1 text-sm text-slate-400">
              Максимальное число заявок с одного fingerprint (IP + UA + email)
            </p>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="space-y-2">
                <Label className="text-slate-300">Лимит в час</Label>
                <Input
                  type="number"
                  min={0}
                  max={1000}
                  value={throttlePerHour}
                  onChange={(e) => setThrottlePerHour(e.target.value)}
                  className="glass-input border-white/10 text-white"
                />
              </div>
              <div className="space-y-2">
                <Label className="text-slate-300">Лимит в сутки</Label>
                <Input
                  type="number"
                  min={0}
                  max={10000}
                  value={throttlePerDay}
                  onChange={(e) => setThrottlePerDay(e.target.value)}
                  className="glass-input border-white/10 text-white"
                />
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Лимиты demo-аккаунта */}
        <Card className="glass-input border-white/10">
          <CardHeader>
            <CardTitle className="text-xl text-white">Лимиты demo-аккаунта</CardTitle>
            <p className="mt-1 text-sm text-slate-400">
              Применяются при создании новой demo-организации. Существующие тенанты сохраняют свои лимиты.
            </p>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {(
                [
                  { key: 'max_users', label: 'Пользователей' },
                  { key: 'max_documents', label: 'Документов' },
                  { key: 'max_storage_mb', label: 'Хранилище (МБ)' },
                  { key: 'max_document_size_mb', label: 'Размер файла (МБ)' },
                  { key: 'max_requests_per_day', label: 'Запросов / день' },
                  { key: 'max_tokens_per_day', label: 'Токенов / день' },
                  { key: 'max_stt_seconds_per_day', label: 'Голосовых сек. / день' },
                ] as { key: keyof typeof limits; label: string }[]
              ).map(({ key, label }) => (
                <div key={key} className="space-y-2">
                  <Label className="text-sm text-slate-300">{label}</Label>
                  <Input
                    type="number"
                    min={0}
                    value={limits[key]}
                    onChange={(e) => setLimits((prev) => ({ ...prev, [key]: e.target.value }))}
                    className="glass-input border-white/10 text-white"
                  />
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Уведомления менеджеров */}
        <Card className="glass-input border-white/10">
          <CardHeader>
            <CardTitle className="text-xl text-white">Уведомления менеджеров</CardTitle>
            <p className="mt-1 text-sm text-slate-400">
              При каждой выдаче demo-доступа на эти адреса придёт письмо с данными клиента
            </p>
          </CardHeader>
          <CardContent className="space-y-3">
            {managerEmails.map((email, idx) => (
              <div key={idx} className="flex items-center gap-2">
                <Input
                  type="email"
                  value={email}
                  onChange={(e) =>
                    setManagerEmails((prev) =>
                      prev.map((v, i) => (i === idx ? e.target.value : v))
                    )
                  }
                  className="glass-input border-white/10 text-white"
                  placeholder="manager@company.ru"
                />
                <button
                  type="button"
                  onClick={() =>
                    setManagerEmails((prev) => prev.filter((_, i) => i !== idx))
                  }
                  className="shrink-0 text-slate-500 hover:text-red-400 transition-colors"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            ))}
            <div className="flex items-center gap-2">
              <Input
                type="email"
                value={newManagerEmail}
                onChange={(e) => setNewManagerEmail(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    const trimmed = newManagerEmail.trim();
                    if (trimmed && !managerEmails.includes(trimmed)) {
                      setManagerEmails((prev) => [...prev, trimmed]);
                      setNewManagerEmail('');
                    }
                  }
                }}
                className="glass-input border-white/10 text-white"
                placeholder="Email для информирования (Enter для добавления)"
              />
              <Button
                type="button"
                variant="outline"
                size="icon"
                className="shrink-0 border-white/10 text-slate-300 hover:bg-white/10"
                onClick={() => {
                  const trimmed = newManagerEmail.trim();
                  if (trimmed && !managerEmails.includes(trimmed)) {
                    setManagerEmails((prev) => [...prev, trimmed]);
                    setNewManagerEmail('');
                  }
                }}
              >
                <Plus className="h-4 w-4" />
              </Button>
            </div>
            {managerEmails.length === 0 && (
              <p className="text-xs text-slate-500">Нет добавленных адресов — уведомления не отправляются</p>
            )}
          </CardContent>
        </Card>

        {/* Сохранение */}
        <div className="flex justify-end">
          <Button
            type="submit"
            disabled={updateMutation.isPending}
            className="bg-primary-500 hover:bg-primary-600 text-white"
          >
            {updateMutation.isPending && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            Сохранить
          </Button>
        </div>
      </form>

      {/* Таблица demo-заявок */}
      <div className="space-y-4">
        <div className="flex items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-semibold text-white">Выданные demo-доступы</h2>
            <p className="mt-1 text-sm text-slate-400">
              Все заявки на demo-доступ ({requestsData?.meta.total ?? 0} всего)
            </p>
          </div>
          <Button
            type="button"
            onClick={() => setCreateSheetOpen(true)}
            className="bg-primary-500 hover:bg-primary-600 text-white shrink-0"
          >
            <Plus className="mr-2 h-4 w-4" />
            Выдать доступ
          </Button>
        </div>
        <DataTable
          data={requestsData?.data ?? []}
          columns={buildDemoRequestColumns(setEditRequest, setDeleteRequest, setEditLimitsRequest)}
          isLoading={requestsLoading}
          emptyMessage="Заявок на demo-доступ пока нет"
          onRowClick={(row) => setEditRequest(row)}
        />
        {requestsData?.meta && requestsData.meta.last_page > 1 && (
          <div className="flex items-center justify-between px-2">
            <p className="text-xs text-slate-500">
              Страница {requestsData.meta.current_page} из {requestsData.meta.last_page}
            </p>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={requestsPage <= 1}
                onClick={() => setRequestsPage((p) => p - 1)}
              >
                <ChevronLeft className="h-4 w-4" />
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={requestsPage >= requestsData.meta.last_page}
                onClick={() => setRequestsPage((p) => p + 1)}
              >
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        )}
      </div>
      <CreateDemoRequestSheet
        open={createSheetOpen}
        onOpenChange={setCreateSheetOpen}
        isSubmitting={createMutation.isPending}
        defaultLimits={settings?.limits}
        onSubmit={async (dto) => {
          await createMutation.mutateAsync(dto);
        }}
      />
      <EditDemoLimitsSheet
        open={editLimitsRequest !== null}
        onOpenChange={(open) => { if (!open) setEditLimitsRequest(null); }}
        request={editLimitsRequest}
        isSubmitting={updateLimitsMutation.isPending}
        onSubmit={async (id, limits) => {
          await updateLimitsMutation.mutateAsync({ id, limits });
        }}
      />
      <EditDemoRequestSheet
        open={editRequest !== null}
        onOpenChange={(open) => { if (!open) setEditRequest(null); }}
        request={editRequest}
        isSubmitting={updateRequestMutation.isPending}
        onSubmit={async (id, dto: UpdateDemoRequestDto) => {
          await updateRequestMutation.mutateAsync({ id, ...dto });
        }}
      />
      <DeleteDemoRequestDialog
        open={deleteRequest !== null}
        onOpenChange={(open) => { if (!open) setDeleteRequest(null); }}
        request={deleteRequest}
        isBlocking={deleteRequestMutation.isPending || unblockMutation.isPending}
        isDeleting={forceDeleteMutation.isPending}
        onBlock={async () => {
          if (deleteRequest) {
            await deleteRequestMutation.mutateAsync(deleteRequest.id);
            setDeleteRequest(null);
          }
        }}
        onUnblock={async () => {
          if (deleteRequest) {
            await unblockMutation.mutateAsync(deleteRequest.id);
            setDeleteRequest(null);
          }
        }}
        onForceDelete={async () => {
          if (deleteRequest) {
            await forceDeleteMutation.mutateAsync(deleteRequest.id);
            setDeleteRequest(null);
          }
        }}
      />
    </div>
  );
}

function PasswordCell({ password }: { password: string | null }) {
  const [visible, setVisible] = useState(false);

  if (!password) return <span className="text-slate-600 text-xs">—</span>;

  return (
    <div className="flex items-center gap-1.5">
      <span className="font-mono text-xs text-slate-300">
        {visible ? password : '••••••••••••••'}
      </span>
      <button
        type="button"
        onClick={(e) => { e.stopPropagation(); setVisible((v) => !v); }}
        className="p-0.5 text-slate-500 hover:text-slate-200 transition-colors"
        title={visible ? 'Скрыть пароль' : 'Показать пароль'}
      >
        {visible ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
      </button>
    </div>
  );
}

function DemoStatusBadge({ status, emailError }: { status: DemoRequestItem['status']; emailError?: string | null }) {
  const map: Record<DemoRequestItem['status'], { label: string; className: string }> = {
    sent: { label: 'Выдан', className: 'bg-emerald-500/20 text-emerald-400' },
    pending: { label: 'Ожидает', className: 'bg-amber-500/20 text-amber-400' },
    rejected: { label: 'Отклонён', className: 'bg-slate-500/20 text-slate-400' },
    failed: { label: 'Ошибка', className: 'bg-red-500/20 text-red-400' },
  };

  const hasEmailError = status === 'sent' && !!emailError;
  const { label, className } = hasEmailError
    ? { label: 'Выдан', className: 'bg-amber-500/20 text-amber-400' }
    : map[status];

  const badge = (
    <span className={`inline-flex items-center gap-1 rounded-lg px-2 py-0.5 text-xs font-medium ${className}`}>
      {hasEmailError && <AlertCircle className="w-3 h-3" />}
      {label}
    </span>
  );

  if (!hasEmailError) return badge;

  return (
    <TooltipProvider delayDuration={200}>
      <Tooltip>
        <TooltipTrigger asChild>{badge}</TooltipTrigger>
        <TooltipContent
          side="top"
          className="max-w-xs break-words bg-slate-800 border-amber-500/30 text-amber-300 text-xs"
        >
          <p className="font-semibold mb-1">Ошибка отправки письма</p>
          <p className="text-slate-300">{emailError}</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  );
}
