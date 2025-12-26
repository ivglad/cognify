<?php

namespace App\Filament\Resources\Documents\Schemas;

use Filament\Forms\Components\FileUpload;
use Filament\Forms\Components\TextInput;
use Filament\Forms\Components\Select;
use Filament\Schemas\Schema;
use Filament\Forms\Components\SpatieMediaLibraryFileUpload;
use Filament\Forms\Set;
use Filament\Forms\Get;
use Spatie\Permission\PermissionRegistrar;
use Illuminate\Support\Facades\Storage;
use Illuminate\Database\Eloquent\Builder;


class DocumentForm
{
    public static function configure(Schema $schema): Schema
    {
        return $schema
            ->components([
                TextInput::make('name')
                    ->label('Название документа')
                    ->required()
                    ->disabled(fn ($get) => empty($get('file')))
                    ->dehydrated(),

                Select::make('tenant_id')
                    ->label('Организация')
                    ->relationship('tenant', 'name')
                    ->searchable()
                    ->preload()
                    ->required()
                    // Только супер-админ может видеть и выбирать организацию
                    ->visible(fn () => auth()->user()?->is_super_admin ?? false)
                    // Для обычных админов устанавливаем их tenant_id по умолчанию
                    ->default(fn () => auth()->user()?->tenant_id)
                    ->live(),

                SpatieMediaLibraryFileUpload::make('file')
                    ->label('Файл документа')
                    ->required()
                    ->disk('documents')
                    ->collection('documents')
                    ->rules(['file', 'mimes:pdf,docx,pptx,xlsx,html,htm,md,adoc,asciidoc,csv,png,jpg,jpeg,tiff,tif,bmp,webp,vtt,xml'])
                    ->maxSize((int) env('UPLOAD_MAX_SIZE_MB', 30) * 1024) // env в килобайтах
                    ->helperText('Поддерживаемые форматы: PDF, DOCX, PPTX, XLSX, HTML, MD, AsciiDoc, CSV, изображения (PNG, JPEG, TIFF, BMP, WEBP), VTT, XML. Макс. ' . env('UPLOAD_MAX_SIZE_MB', 30) . ' МБ')
                    ->live()
                    ->afterStateUpdated(function ($state, $set, $get) {
                        // Автозаполнение названия
                        if (empty($get('name')) && !empty($state)) {
                            $file = is_array($state) ? (array_values($state)[0] ?? null) : $state;
                            if ($file && method_exists($file, 'getClientOriginalName')) {
                                $basename = pathinfo($file->getClientOriginalName(), PATHINFO_FILENAME);
                                if ($basename) {
                                    $set('name', $basename);
                                }
                            }
                        }
                    }),


                Select::make('roles')
                    ->relationship(
                        'roles',
                        'name',
                        fn (Builder $query, $get) => self::filterByTenant($query, $get)
                    )
                    ->multiple()
                    ->preload()
                    ->searchable()
                    ->label('Роли')
                    ->saveRelationshipsUsing(function ($component, $state) {
                        $record = $component->getRecord();
                        $tenantId = $record->tenant_id;
                        $teamKey = config('permission.column_names.team_foreign_key') ?? 'tenant_id';
                        $record->roles()->syncWithPivotValues($state, [$teamKey => $tenantId]);
                    }),

                Select::make('permissions')
                    ->relationship(
                        'permissions',
                        'name',
                        fn (Builder $query, $get) => self::filterByTenant($query, $get)
                    )
                    ->multiple()
                    ->preload()
                    ->searchable()
                    ->label('Разрешения')
                    ->saveRelationshipsUsing(function ($component, $state) {
                        $record = $component->getRecord();
                        $tenantId = $record->tenant_id;
                        $teamKey = config('permission.column_names.team_foreign_key') ?? 'tenant_id';
                        $record->permissions()->syncWithPivotValues($state, [$teamKey => $tenantId]);
                    })
            ]);
    }

    /**
     * Фильтрует роли и разрешения по tenant_id текущего пользователя
     */
    private static function filterByTenant(Builder $query, $get): Builder
    {
        $user = auth()->user();
        $selectedTenantId = $get('tenant_id');

        // Супер-админ: фильтруем по выбранному tenant
        if ($user?->is_super_admin) {
            if ($selectedTenantId) {
                return $query->where(function ($q) use ($selectedTenantId) {
                    $q->where($q->qualifyColumn('tenant_id'), $selectedTenantId)
                      ->orWhereNull($q->qualifyColumn('tenant_id'));
                });
            }
            return $query->whereNull($query->qualifyColumn('tenant_id'));
        }

        // Обычный админ: только его tenant или глобальные
        return $query->where(function ($q) use ($user) {
            $q->where($q->qualifyColumn('tenant_id'), $user?->tenant_id)
              ->orWhereNull($q->qualifyColumn('tenant_id'));
        });
    }
}