import { Building } from 'lucide-react';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { useOrganizations } from '@/features/organizations/api';

interface TenantSelectorProps {
  value: number | null;
  onChange: (value: number | null) => void;
}

export function TenantSelector({ value, onChange }: TenantSelectorProps) {
  const { data, isLoading } = useOrganizations({ per_page: 100 });
  const tenants = data?.data ?? [];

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
