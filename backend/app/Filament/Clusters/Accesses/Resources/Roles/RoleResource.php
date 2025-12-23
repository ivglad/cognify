<?php

namespace App\Filament\Clusters\Accesses\Resources\Roles;

use App\Filament\Clusters\Accesses\AccessesCluster;
use App\Filament\Clusters\Accesses\Resources\Roles\Pages\CreateRole;
use App\Filament\Clusters\Accesses\Resources\Roles\Pages\EditRole;
use App\Filament\Clusters\Accesses\Resources\Roles\Pages\ListRoles;
use App\Filament\Clusters\Accesses\Resources\Roles\Schemas\RoleForm;
use App\Filament\Clusters\Accesses\Resources\Roles\Tables\RolesTable;
use App\Models\Role;
use BackedEnum;
use Filament\Resources\Resource;
use Filament\Schemas\Schema;
use Filament\Support\Icons\Heroicon;
use Filament\Tables\Table;
use Illuminate\Database\Eloquent\Builder;

class RoleResource extends Resource
{
    protected static ?string $model = Role::class;

    protected static string|BackedEnum|null $navigationIcon = Heroicon::OutlinedExclamationCircle;

    protected static ?string $cluster = AccessesCluster::class;

    protected static ?string $recordTitleAttribute = 'Роли';
    protected static ?string $navigationLabel = 'Роли';
    protected static ?string $pluralLabel = 'Роли';
    protected static ?string $label = 'Роли';

    public static function getEloquentQuery(): Builder
    {
        $query = parent::getEloquentQuery();
        $user = auth()->user();

        // Супер-админ видит все роли
        if ($user?->is_super_admin) {
            return $query;
        }

        // Обычный админ видит только роли своего tenant'а или глобальные
        return $query->where(function ($q) use ($user) {
            $q->where($q->qualifyColumn('tenant_id'), $user?->tenant_id)
              ->orWhereNull($q->qualifyColumn('tenant_id'));
        });
    }

    public static function form(Schema $schema): Schema
    {
        return RoleForm::configure($schema);
    }

    public static function table(Table $table): Table
    {
        return RolesTable::configure($table);
    }

    public static function getRelations(): array
    {
        return [
            //
        ];
    }

    public static function getPages(): array
    {
        return [
            'index' => ListRoles::route('/'),
            'create' => CreateRole::route('/create'),
            'edit' => EditRole::route('/{record}/edit'),
        ];
    }
}
