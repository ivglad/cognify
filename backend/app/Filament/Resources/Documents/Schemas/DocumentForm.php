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
                    ->visible(fn () => auth()->user()->is_super_admin)
                    ->live(),

                // ... file upload ...
                SpatieMediaLibraryFileUpload::make('file')
                    ->label('Файл документа')
                    ->required()
                    ->disk('documents')
                    ->collection('documents')
                    ->rules(['file', 'mimes:pdf,doc,docx,xls,xlsx,ppt,pptx,txt,md,csv', 'max:51200'])
                    ->maxSize(51200)
                    ->helperText('Поддерживаемые форматы: PDF, DOCX, XLSX, PPT, PPTX, TXT, MD, CSV (макс. 50 МБ)')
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
                    ->relationship('roles', 'name')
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
                    ->relationship('permissions', 'name')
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
}