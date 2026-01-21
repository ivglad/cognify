import { Building } from 'lucide-react';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';

interface Tenant {
  id: number;
  name: string;
}

// Mock данные для тенантов
const mockTenants: Tenant[] = [
  { id: 1, name: 'GlobalTech' },
  { id: 2, name: 'TechStart' },
  { id: 3, name: 'Acme Corp' },
];

interface TenantSelectorProps {
  value: number | null;
  onChange: (value: number | null) => void;
}

export function TenantSelector({ value, onChange }: TenantSelectorProps) {
  const tenants = mockTenants;
  const isLoading = false;

  const handleChange = (val: string) => {
    onChange(val === 'all' ? null : Number(val));
  };

  return (
    <Select value={value?.toString() ?? 'all'} onValueChange={handleChange}>
      <SelectTrigger className="w-[220px] glass-input border-white/10 text-white">
        <Building className="w-4 h-4 mr-2 text-slate-400" />
        <SelectValue placeholder={isLoading ? 'Загрузка...' : 'Все организации'} />
      </SelectTrigger>
      <SelectContent className="glass-panel border-white/10">
        <SelectItem value="all" className="text-white hover:bg-white/10">
          Все организации
        </SelectItem>
        {tenants?.map((tenant) => (
          <SelectItem
            key={tenant.id}
            value={tenant.id.toString()}
            className="text-white hover:bg-white/10"
          >
            {tenant.name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
