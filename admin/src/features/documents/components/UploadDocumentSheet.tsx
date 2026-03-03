import { useState, useRef, useEffect } from 'react';
import { Upload, X, FileText } from 'lucide-react';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { cn } from '@/lib/utils';
import { RolesSelect } from '@/features/users/components/RolesSelect';
import type { UploadDocumentsBatchDto, Role } from '../types';

// Тип организации
interface Organization {
  id: number;
  name: string;
}

interface UploadDocumentSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSubmit: (data: UploadDocumentsBatchDto) => Promise<void>;
  isSubmitting?: boolean;
  roles?: Role[];
  organizations?: Organization[];
  isSuperAdmin?: boolean;
  userTenantId?: number | null;
}

// Поддерживаемые форматы
const ACCEPTED_FORMATS = '.pdf,.docx,.pptx,.xlsx,.html,.md,.csv,.png,.jpeg,.jpg,.tiff,.bmp,.webp,.vtt,.xml';
const MAX_FILE_SIZE = 30 * 1024 * 1024; // 30 МБ
const MAX_FILES_COUNT = 50;
const ADMIN_ROLE_NAMES = ['админ', 'admin', 'администратор', 'administrator'];

function findDefaultAdminRoleId(roles: Role[]): number | null {
  const adminRole = roles.find((role) => ADMIN_ROLE_NAMES.includes(role.name.trim().toLowerCase()));
  return adminRole ? adminRole.id : null;
}

export function UploadDocumentSheet({
  open,
  onOpenChange,
  onSubmit,
  isSubmitting = false,
  roles = [],
  organizations = [],
  isSuperAdmin = false,
  userTenantId,
}: UploadDocumentSheetProps) {
  const getDefaultTenantId = () => (!isSuperAdmin && userTenantId ? userTenantId.toString() : '');
  const getDefaultRoleIds = () => {
    const adminRoleId = findDefaultAdminRoleId(roles);
    return adminRoleId !== null ? [adminRoleId] : [];
  };

  const [files, setFiles] = useState<File[]>([]);
  // Для не-супер-админа подставляем организацию автоматически
  const [tenantId, setTenantId] = useState<string>(getDefaultTenantId);
  const [selectedRoles, setSelectedRoles] = useState<number[]>(getDefaultRoleIds);
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Синхронизация tenantId при открытии формы/обновлении пользователя
  useEffect(() => {
    if (!open) {
      return;
    }

    if (!isSuperAdmin) {
      setTenantId(getDefaultTenantId());
    }

    setSelectedRoles((prev) => (prev.length > 0 ? prev : getDefaultRoleIds()));
  }, [open, isSuperAdmin, userTenantId, roles]);

  const resetForm = () => {
    setFiles([]);
    setTenantId(getDefaultTenantId());
    setSelectedRoles(getDefaultRoleIds());
    setError(null);
  };

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  };

  const validateFile = (file: File): string | null => {
    if (file.size > MAX_FILE_SIZE) {
      return 'Файл слишком большой. Максимальный размер: 30 МБ';
    }
    return null;
  };

  const handleFiles = (incomingFiles: File[]) => {
    if (incomingFiles.length === 0) {
      return;
    }

    const next = [...files];
    const existingKeys = new Set(next.map((item) => `${item.name}:${item.size}`));

    for (const incomingFile of incomingFiles) {
      const validationError = validateFile(incomingFile);
      if (validationError) {
        setError(`${incomingFile.name}: ${validationError}`);
        return;
      }

      const key = `${incomingFile.name}:${incomingFile.size}`;
      if (!existingKeys.has(key)) {
        next.push(incomingFile);
        existingKeys.add(key);
      }
    }

    if (next.length > MAX_FILES_COUNT) {
      setError(`Можно загрузить не более ${MAX_FILES_COUNT} файлов за раз`);
      return;
    }

    setFiles(next);
    setError(null);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files) {
      handleFiles(Array.from(e.dataTransfer.files));
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files) {
      handleFiles(Array.from(e.target.files));
      e.target.value = '';
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (files.length === 0) return;

    await onSubmit({
      files,
      tenant_id: tenantId ? parseInt(tenantId, 10) : undefined,
      roles: selectedRoles.length > 0 ? selectedRoles : undefined,
    });

    resetForm();
  };

  const handleClose = () => {
    resetForm();
    onOpenChange(false);
  };

  return (
    <Sheet open={open} onOpenChange={handleClose}>
      <SheetContent className="glass-panel border-white/10 bg-dark-900/95 backdrop-blur-xl w-full sm:max-w-lg [&>button]:hidden">
        <SheetHeader>
          <div className="flex items-start justify-between gap-4">
            <SheetTitle className="text-white text-xl">Загрузить документ</SheetTitle>
            <Button
              variant="ghost"
              size="icon"
              onClick={handleClose}
              className="text-slate-400 hover:text-white hover:bg-white/10 flex-shrink-0"
            >
              <X className="w-5 h-5" />
            </Button>
          </div>
        </SheetHeader>

        <form onSubmit={handleSubmit} className="mt-6 space-y-6">
          {/* Зона загрузки */}
          <div
            className={cn(
              'relative border-2 border-dashed rounded-xl p-8 text-center transition-colors cursor-pointer',
              dragActive
                ? 'border-primary-500 bg-primary-500/10'
                : 'border-white/20 hover:border-white/40',
              files.length > 0 && 'border-green-500/50 bg-green-500/10'
            )}
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
            onClick={() => inputRef.current?.click()}
          >
            <input
              ref={inputRef}
              type="file"
              multiple
              accept={ACCEPTED_FORMATS}
              onChange={handleFileChange}
              className="hidden"
            />

            {files.length > 0 ? (
              <div className="flex flex-col items-center gap-3">
                <div className="w-12 h-12 rounded-lg bg-green-500/20 flex items-center justify-center">
                  <FileText className="w-6 h-6 text-green-400" />
                </div>
                <div>
                  <p className="text-white font-medium">Выбрано файлов: {files.length}</p>
                  <p className="text-slate-400 text-sm">Нажмите на блок, чтобы добавить ещё</p>
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={(e) => {
                    e.stopPropagation();
                    setFiles([]);
                  }}
                  className="text-red-400 hover:text-red-300"
                >
                  <X className="w-4 h-4 mr-1" />
                  Очистить
                </Button>
              </div>
            ) : (
              <div className="flex flex-col items-center gap-3">
                <div className="w-12 h-12 rounded-lg bg-white/10 flex items-center justify-center">
                  <Upload className="w-6 h-6 text-slate-400" />
                </div>
                <div>
                  <p className="text-white font-medium">
                    Перетащите файлы или нажмите для выбора
                  </p>
                  <p className="text-slate-400 text-sm mt-1">
                    PDF, DOCX, PPTX, XLSX, HTML, MD и другие. До 50 файлов, по 30 МБ каждый
                  </p>
                </div>
              </div>
            )}
          </div>

          {files.length > 0 && (
            <div className="space-y-2 max-h-40 overflow-y-auto pr-1">
              {files.map((selectedFile) => (
                <div key={`${selectedFile.name}-${selectedFile.size}`} className="flex items-center justify-between rounded-lg bg-white/5 px-3 py-2">
                  <div className="min-w-0">
                    <p className="text-sm text-white truncate">{selectedFile.name}</p>
                    <p className="text-xs text-slate-400">{(selectedFile.size / 1024 / 1024).toFixed(2)} МБ</p>
                  </div>
                </div>
              ))}
            </div>
          )}

          {error && (
            <p className="text-red-400 text-sm">{error}</p>
          )}

          {/* Организация */}
          {organizations.length > 0 && (
            <div className="space-y-2">
              <Label className="text-slate-300">Организация</Label>
              <Select value={tenantId} onValueChange={setTenantId} disabled={!isSuperAdmin}>
                <SelectTrigger className={cn('glass-input border-white/10 text-white', !isSuperAdmin && 'opacity-60 cursor-not-allowed')}>
                  <SelectValue placeholder="Выберите организацию" />
                </SelectTrigger>
                <SelectContent className="glass-panel border-white/10 bg-dark-800">
                  {organizations.map((org) => (
                    <SelectItem key={org.id} value={org.id.toString()} className="text-white hover:bg-white/10">
                      {org.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <p className="text-slate-500 text-xs">
                {isSuperAdmin
                  ? 'К какой организации привязать документ'
                  : 'Документ будет привязан к вашей организации'}
              </p>
            </div>
          )}

          {/* Роли доступа */}
          <div className="space-y-2">
            <Label className="text-slate-300">Роли</Label>
            <RolesSelect
              roles={roles}
              selectedIds={selectedRoles}
              onChange={setSelectedRoles}
              placeholder="Выберите роли..."
              showTenant={isSuperAdmin}
            />
          </div>

          {/* Кнопки */}
          <div className="flex gap-3 pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={handleClose}
              className="flex-1 border-white/10 text-slate-300 hover:bg-white/10"
            >
              Отмена
            </Button>
            <Button
              type="submit"
              disabled={files.length === 0 || isSubmitting}
              className="flex-1 bg-primary-500 hover:bg-primary-600 text-white"
            >
              {isSubmitting ? 'Загрузка...' : 'Загрузить'}
            </Button>
          </div>
        </form>
      </SheetContent>
    </Sheet>
  );
}
