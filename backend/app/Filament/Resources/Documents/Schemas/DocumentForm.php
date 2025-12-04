<?php

namespace App\Filament\Resources\Documents\Schemas;

use Filament\Forms\Components\FileUpload;
use Filament\Forms\Components\TextInput;
use Filament\Forms\Components\Select;
use Filament\Schemas\Schema;
use Filament\Forms\Components\SpatieMediaLibraryFileUpload;


class DocumentForm
{
    public static function configure(Schema $schema): Schema
    {
        return $schema
            ->components([
                TextInput::make('name')
                    ->label('Название документа')
                    ->required(),

                SpatieMediaLibraryFileUpload::make('file')
                    ->label('Файл документа')
                    ->required()
                    ->disk('documents')
                    ->collection('documents')
                    ->rules(['file', 'mimes:pdf,doc,docx,xls,xlsx,ppt,pptx,txt,md,csv', 'max:51200'])
                    ->maxSize(51200)
                    ->helperText('Поддерживаемые форматы: PDF, DOC, DOCX, XLS, XLSX, PPT, PPTX, TXT, MD, CSV (макс. 50 МБ)'),

                Select::make('roles')
                    ->relationship('roles', 'name')
                    ->multiple()
                    ->preload()
                    ->searchable()
                    ->label('Роли'),
                Select::make('permissions')
                    ->relationship('permissions', 'name')
                    ->multiple()
                    ->preload()
                    ->searchable()
                    ->label('Разрешения')
            ]);
    }
}