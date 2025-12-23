<?php

namespace App\Filament\Clusters\Accesses\Resources\Permissions;

use App\Filament\Clusters\Accesses\AccessesCluster;
use App\Filament\Clusters\Accesses\Resources\Permissions\Pages\CreatePermission;
use App\Filament\Clusters\Accesses\Resources\Permissions\Pages\EditPermission;
use App\Filament\Clusters\Accesses\Resources\Permissions\Pages\ListPermissions;
use App\Filament\Clusters\Accesses\Resources\Permissions\Schemas\PermissionForm;
use App\Filament\Clusters\Accesses\Resources\Permissions\Tables\PermissionsTable;
use App\Models\Permission;
use BackedEnum;
use Filament\Resources\Resource;
use Filament\Schemas\Schema;
use Filament\Support\Icons\Heroicon;
use Filament\Tables\Table;
use Illuminate\Database\Eloquent\Builder;

class PermissionResource extends Resource
{
    protected static ?string $model = Permission::class;

    protected static string|BackedEnum|null $navigationIcon = Heroicon::OutlinedShieldExclamation;

    protected static ?string $cluster = AccessesCluster::class;

    protected static ?string $recordTitleAttribute = 'Разрешения';
    protected static ?string $navigationLabel = 'Разрешения';
    protected static ?string $pluralLabel = 'Разрешения';
    protected static ?string $label = 'Разрешение';

    public static function getEloquentQuery(): Builder
    {
        $query = parent::getEloquentQuery();
        $user = auth()->user();

        // Супер-админ видит все разрешения
        if ($user?->is_super_admin) {
            return $query;
        }

        // Обычный админ видит только разрешения своего tenant'а или глобальные
        return $query->where(function ($q) use ($user) {
            $q->where($q->qualifyColumn('tenant_id'), $user?->tenant_id)
              ->orWhereNull($q->qualifyColumn('tenant_id'));
        });
    }

    public static function form(Schema $schema): Schema
    {
        return PermissionForm::configure($schema);
    }

    public static function table(Table $table): Table
    {
        return PermissionsTable::configure($table);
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
            'index' => ListPermissions::route('/'),
            'create' => CreatePermission::route('/create'),
            'edit' => EditPermission::route('/{record}/edit'),
        ];
    }
}
