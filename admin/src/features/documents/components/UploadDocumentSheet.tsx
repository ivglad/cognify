import { useState, useRef } from 'react';
import { Upload, X, FileText } from 'lucide-react';
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { cn } from '@/lib/utils';
import type { UploadDocumentDto, Role } from '../types';

// Тип организации
interface Organization {
  id: number;
  name: string;
}

interface UploadDocumentSheetProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSubmit: (data: UploadDocumentDto) => Promise<void>;
  isSubmitting?: boolean;
  roles?: Role[];
  organizations?: Organization[];
}

// Поддерживаемые форматы
const ACCEPTED_FORMATS = '.pdf,.docx,.pptx,.xlsx,.html,.md,.csv,.png,.jpeg,.jpg,.tiff,.bmp,.webp,.vtt,.xml';
const MAX_FILE_SIZE = 30 * 1024 * 1024; // 30 МБ

export function UploadDocumentSheet({
  open,
  onOpenChange,
  onSubmit,
  isSubmitting = false,
  roles = [],
  organizations = [],
}: UploadDocumentSheetProps) {
  const [file, setFile] = useState<File | null>(null);
  const [name, setName] = useState('');
  const [tenantId, setTenantId] = useState<string>('');
  const [selectedRoles, setSelectedRoles] = useState<number[]>([]);
  const [dragActive, setDragActive] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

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

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      const validationError = validateFile(droppedFile);
      if (validationError) {
        setError(validationError);
        return;
      }
      setFile(droppedFile);
      setError(null);
      if (!name) {
        setName(droppedFile.name.replace(/\.[^/.]+$/, ''));
      }
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      const validationError = validateFile(selectedFile);
      if (validationError) {
        setError(validationError);
        return;
      }
      setFile(selectedFile);
      setError(null);
      if (!name) {
        setName(selectedFile.name.replace(/\.[^/.]+$/, ''));
      }
    }
  };

  const handleRoleToggle = (roleId: number) => {
    setSelectedRoles((prev) =>
      prev.includes(roleId)
        ? prev.filter((id) => id !== roleId)
        : [...prev, roleId]
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;

    await onSubmit({
      file,
      name: name || undefined,
      tenant_id: tenantId ? parseInt(tenantId, 10) : undefined,
      roles: selectedRoles.length > 0 ? selectedRoles : undefined,
    });

    // Сброс формы
    setFile(null);
    setName('');
    setTenantId('');
    setSelectedRoles([]);
    setError(null);
  };

  const handleClose = () => {
    setFile(null);
    setName('');
    setTenantId('');
    setSelectedRoles([]);
    setError(null);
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
              onClick={() => onOpenChange(false)}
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
              file && 'border-green-500/50 bg-green-500/10'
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
              accept={ACCEPTED_FORMATS}
              onChange={handleFileChange}
              className="hidden"
            />

            {file ? (
              <div className="flex flex-col items-center gap-3">
                <div className="w-12 h-12 rounded-lg bg-green-500/20 flex items-center justify-center">
                  <FileText className="w-6 h-6 text-green-400" />
                </div>
                <div>
                  <p className="text-white font-medium">{file.name}</p>
                  <p className="text-slate-400 text-sm">
                    {(file.size / 1024 / 1024).toFixed(2)} МБ
                  </p>
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={(e) => {
                    e.stopPropagation();
                    setFile(null);
                  }}
                  className="text-red-400 hover:text-red-300"
                >
                  <X className="w-4 h-4 mr-1" />
                  Удалить
                </Button>
              </div>
            ) : (
              <div className="flex flex-col items-center gap-3">
                <div className="w-12 h-12 rounded-lg bg-white/10 flex items-center justify-center">
                  <Upload className="w-6 h-6 text-slate-400" />
                </div>
                <div>
                  <p className="text-white font-medium">
                    Перетащите файл или нажмите для выбора
                  </p>
                  <p className="text-slate-400 text-sm mt-1">
                    PDF, DOCX, PPTX, XLSX, HTML, MD и другие. Макс. 30 МБ
                  </p>
                </div>
              </div>
            )}
          </div>

          {error && (
            <p className="text-red-400 text-sm">{error}</p>
          )}

          {/* Название */}
          <div className="space-y-2">
            <Label htmlFor="name" className="text-slate-300">
              Название (опционально)
            </Label>
            <Input
              id="name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Будет взято из имени файла"
              className="glass-input border-white/10 text-white"
            />
          </div>

          {/* Организация */}
          {organizations.length > 0 && (
            <div className="space-y-2">
              <Label className="text-slate-300">Организация</Label>
              <Select value={tenantId} onValueChange={setTenantId}>
                <SelectTrigger className="glass-input border-white/10 text-white">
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
                К какой организации привязать документ
              </p>
            </div>
          )}

          {/* Роли доступа */}
          {roles.length > 0 && (
            <div className="space-y-2">
              <Label className="text-slate-300">Ограничить доступ по ролям</Label>
              <div className="flex flex-wrap gap-2">
                {roles.map((role) => (
                  <button
                    key={role.id}
                    type="button"
                    onClick={() => handleRoleToggle(role.id)}
                    className={cn(
                      'px-3 py-1.5 rounded-lg text-sm font-medium transition-colors',
                      selectedRoles.includes(role.id)
                        ? 'bg-primary-500 text-white'
                        : 'bg-white/10 text-slate-300 hover:bg-white/20'
                    )}
                  >
                    {role.name}
                  </button>
                ))}
              </div>
              <p className="text-slate-500 text-xs">
                Если не выбрано — документ доступен всем
              </p>
            </div>
          )}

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
              disabled={!file || isSubmitting}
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
