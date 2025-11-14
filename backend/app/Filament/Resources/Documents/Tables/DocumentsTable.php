<?php

namespace App\Filament\Resources\Documents\Tables;

use Filament\Actions\BulkActionGroup;
use Filament\Actions\DeleteBulkAction;
use Filament\Actions\EditAction;
use Filament\Actions\Action;
use Filament\Tables\Columns\TextColumn;
use Filament\Tables\Columns\TagsColumn;
use Filament\Tables\Table;
use App\Services\RagService;
use Filament\Notifications\Notification;

class DocumentsTable
{
    public static function configure(Table $table): Table
    {
        return $table
            ->columns([
                TextColumn::make('name')
                    ->label('Название')
                    ->searchable()
                    ->sortable(),
                TextColumn::make('user.name')
                    ->label('Владелец')
                    ->searchable()
                    ->sortable(),
                TextColumn::make('processing_status')
                    ->label('Статус')
                    ->badge()
                    ->color(fn (string $state): string => match ($state) {
                        'pending' => 'warning',
                        'processing' => 'info',
                        'completed' => 'success',
                        'failed' => 'danger',
                        default => 'gray',
                    }),
                TextColumn::make('rag_status')
                    ->label('RAG Статус')
                    ->badge()
                    ->color(fn (string $state): string => match ($state) {
                        'pending' => 'gray',
                        'uploaded' => 'warning',
                        'converted' => 'info',
                        'chunked' => 'info',
                        'embedded' => 'info',
                        'indexed' => 'success',
                        'error' => 'danger',
                        default => 'gray',
                    })
                    ->formatStateUsing(fn (string $state): string => match ($state) {
                        'pending' => 'Ожидание',
                        'uploaded' => 'Загружен',
                        'converted' => 'Конвертирован',
                        'chunked' => 'Разбит',
                        'embedded' => 'Векторизован',
                        'indexed' => 'Проиндексирован',
                        'error' => 'Ошибка',
                        default => $state,
                    }),
                TagsColumn::make('roles.name')
                    ->label('Роли')
                    ->separator(','),
                TagsColumn::make('permissions.name')
                    ->label('Разрешения')
                    ->separator(','),
                TextColumn::make('created_at')
                    ->label('Создан')
                    ->dateTime()
                    ->sortable()
                    ->toggleable(isToggledHiddenByDefault: true),
                TextColumn::make('updated_at')
                    ->label('Обновлен')
                    ->dateTime()
                    ->sortable()
                    ->toggleable(isToggledHiddenByDefault: true),
            ])
            ->filters([
                //
            ])
            ->recordActions([
                EditAction::make(),
                Action::make('upload_to_rag')
                    ->label('Загрузить в RAG')
                    ->icon('heroicon-o-cloud-arrow-up')
                    ->color('success')
                    ->action(function ($record) {
                        $media = $record->getFirstMedia('documents');
                        
                        if (!$media) {
                            Notification::make()
                                ->title('Нет файла')
                                ->warning()
                                ->body('У документа нет прикрепленного файла')
                                ->send();
                            return;
                        }

                        try {
                            $ragService = app(RagService::class);
                            $tenantId = (string) $record->user_id;

                            $result = $ragService->uploadDocument(
                                $tenantId,
                                new \Illuminate\Http\UploadedFile(
                                    $media->getPath(),
                                    $media->file_name,
                                    $media->mime_type
                                ),
                                [
                                    'document_id' => $record->id,
                                    'original_basename' => $media->name,
                                ]
                            );

                            if ($result && isset($result['documents'][0])) {
                                $doc = $result['documents'][0];
                                $record->update([
                                    'rag_document_id' => $doc['document_id'],
                                    'rag_job_id' => $doc['job_id'],
                                    'rag_status' => 'uploaded',
                                ]);

                                Notification::make()
                                    ->title('Загружено в RAG')
                                    ->success()
                                    ->body('Job ID: ' . $doc['job_id'])
                                    ->send();
                            } else {
                                Notification::make()
                                    ->title('Ошибка загрузки')
                                    ->danger()
                                    ->body('Неверный ответ от RAG API')
                                    ->send();
                            }
                        } catch (\Exception $e) {
                            $record->update([
                                'rag_status' => 'error',
                                'rag_error' => $e->getMessage(),
                            ]);

                            Notification::make()
                                ->title('Ошибка')
                                ->danger()
                                ->body($e->getMessage())
                                ->send();
                        }
                    })
                    ->visible(fn ($record) => !$record->rag_job_id),
                Action::make('update_rag_status')
                    ->label('Обновить статус')
                    ->icon('heroicon-o-arrow-path')
                    ->action(function ($record) {
                        if (!$record->rag_job_id) {
                            Notification::make()
                                ->title('Нет Job ID')
                                ->warning()
                                ->send();
                            return;
                        }

                        $ragService = app(RagService::class);
                        $status = $ragService->getJobStatus($record->rag_job_id);

                        if ($status) {
                            $record->update([
                                'rag_status' => $status['status'],
                                'rag_indexed_at' => $status['status'] === 'indexed' ? now() : null,
                            ]);

                            Notification::make()
                                ->title('Статус обновлен')
                                ->success()
                                ->body('Текущий статус: ' . $status['status'])
                                ->send();
                        } else {
                            Notification::make()
                                ->title('Не удалось получить статус')
                                ->danger()
                                ->send();
                        }
                    })
                    ->visible(fn ($record) => $record->rag_job_id !== null),
            ])
            ->toolbarActions([
                BulkActionGroup::make([
                    DeleteBulkAction::make(),
                ]),
            ]);
    }
}
