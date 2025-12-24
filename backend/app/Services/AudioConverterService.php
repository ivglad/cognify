<?php

namespace App\Services;

use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Storage;
use Exception;

class AudioConverterService
{
    /**
     * Конвертирует аудио файл в формат OGG
     * 
     * @param string $filePath Полный путь к исходному файлу
     * @param string $outputPath Путь для сохранения конвертированного файла (относительно диска audio)
     * @param bool $forceConvert Принудительно конвертировать, даже если файл уже OGG
     * @return string|null Путь к конвертированному файлу или null в случае ошибки
     */
    public function convertToOgg(string $filePath, string $outputPath, bool $forceConvert = false): ?string
    {
        try {
            // Проверяем существование исходного файла
            if (!file_exists($filePath)) {
                Log::error('AudioConverter: Source file not found', [
                    'file_path' => $filePath,
                ]);
                return null;
            }

            // Проверяем формат файла по реальному заголовку
            $mimeType = mime_content_type($filePath);
            if (!$forceConvert && $this->isOggFormat($mimeType, $filePath)) {
                // Файл действительно в формате OGG (проверено по заголовку)
                Log::info('AudioConverter: File is already in OGG format (validated by header)', [
                    'file_path' => $filePath,
                    'mime_type' => $mimeType,
                ]);
                
                // Файл уже в OGG, перемещаем в финальное место
                $fullOutputPath = Storage::disk('audio')->path($outputPath);
                $outputDir = dirname($fullOutputPath);
                
                // Создаем директорию если не существует
                if (!is_dir($outputDir)) {
                    mkdir($outputDir, 0755, true);
                }
                
                // Перемещаем файл если он не на месте
                if ($filePath !== $fullOutputPath) {
                    if (rename($filePath, $fullOutputPath)) {
                        Log::info('AudioConverter: OGG file moved to final location', [
                            'from' => $filePath,
                            'to' => $fullOutputPath,
                        ]);
                    } else {
                        // Если перемещение не удалось, копируем
                        if (copy($filePath, $fullOutputPath)) {
                            unlink($filePath);
                            Log::info('AudioConverter: OGG file copied to final location', [
                                'from' => $filePath,
                                'to' => $fullOutputPath,
                            ]);
                        } else {
                            Log::error('AudioConverter: Failed to move/copy OGG file', [
                                'from' => $filePath,
                                'to' => $fullOutputPath,
                            ]);
                            return null;
                        }
                    }
                }
                
                return $outputPath;
            }

            // Файл не является настоящим OGG (нет заголовка OggS), нужно конвертировать
            Log::info('AudioConverter: File is not a valid OGG format, will convert', [
                'file_path' => $filePath,
                'mime_type' => $mimeType,
                'force_convert' => $forceConvert,
            ]);

            // Полный путь для выходного файла
            $fullOutputPath = Storage::disk('audio')->path($outputPath);
            $outputDir = dirname($fullOutputPath);
            
            // Создаем директорию если не существует
            if (!is_dir($outputDir)) {
                mkdir($outputDir, 0755, true);
            }

            // Если входной и выходной файл совпадают, используем временный файл
            $tempOutputPath = null;
            $actualOutputPath = $fullOutputPath;
            if ($filePath === $fullOutputPath) {
                $tempOutputPath = $fullOutputPath . '.tmp.' . uniqid();
                $actualOutputPath = $tempOutputPath;
                Log::info('AudioConverter: Input and output paths are the same, using temp file', [
                    'temp_path' => $tempOutputPath,
                ]);
            }

            // Получаем путь к FFmpeg (используем прямой путь, так как знаем где он)
            $ffmpegPath = $this->getFfmpegPath();
            if (!$ffmpegPath) {
                Log::error('AudioConverter: FFmpeg path not found');
                return null;
            }

            // Проверяем, может ли FFmpeg прочитать исходный файл
            $probeCommand = sprintf(
                '%s -i %s 2>&1',
                escapeshellarg($ffmpegPath),
                escapeshellarg($filePath)
            );
            $probeOutput = [];
            $probeReturnCode = 0;
            @exec($probeCommand, $probeOutput, $probeReturnCode);
            
            // FFmpeg возвращает код 1 даже для валидных файлов (это нормально для -i без выходного файла)
            // Но если файл действительно поврежден, мы увидим это в выводе
            $probeOutputStr = implode("\n", $probeOutput);
            if (stripos($probeOutputStr, 'Invalid data found') !== false || 
                stripos($probeOutputStr, 'could not find codec parameters') !== false ||
                stripos($probeOutputStr, 'error') !== false) {
                Log::warning('AudioConverter: FFmpeg detected potential issues with source file', [
                    'source' => $filePath,
                    'probe_output' => $probeOutputStr,
                ]);
            }

            // Команда FFmpeg для конвертации в OGG (Opus codec)
            // Используем более мягкие параметры для поврежденных файлов
            $command = sprintf(
                '%s -i %s -c:a libopus -b:a 64k -ar 48000 -strict -2 -y %s 2>&1',
                escapeshellarg($ffmpegPath),
                escapeshellarg($filePath),
                escapeshellarg($actualOutputPath)
            );

            Log::info('AudioConverter: Starting conversion', [
                'ffmpeg_path' => $ffmpegPath,
                'source' => $filePath,
                'destination' => $fullOutputPath,
                'mime_type' => $mimeType,
                'source_size' => filesize($filePath),
                'probe_detected_issues' => stripos($probeOutputStr, 'error') !== false,
            ]);

            // Выполняем конвертацию
            exec($command, $output, $returnCode);

            if ($returnCode !== 0 || !file_exists($actualOutputPath)) {
                $errorOutput = implode("\n", $output);
                Log::warning('AudioConverter: Conversion with libopus failed, trying libvorbis fallback', [
                    'return_code' => $returnCode,
                    'output' => $errorOutput,
                    'source' => $filePath,
                ]);
                
                // Пробуем альтернативный кодек (libvorbis)
                $fallbackCommand = sprintf(
                    '%s -i %s -c:a libvorbis -q:a 5 -ar 48000 -y %s 2>&1',
                    escapeshellarg($ffmpegPath),
                    escapeshellarg($filePath),
                    escapeshellarg($actualOutputPath)
                );
                
                $fallbackOutput = [];
                $fallbackReturnCode = 0;
                exec($fallbackCommand, $fallbackOutput, $fallbackReturnCode);
                
                if ($fallbackReturnCode !== 0 || !file_exists($actualOutputPath)) {
                    $fallbackErrorOutput = implode("\n", $fallbackOutput);
                    Log::warning('AudioConverter: Both codecs failed, trying error correction mode', [
                        'source' => $filePath,
                    ]);
                    
                    // Последняя попытка: игнорируем ошибки и пытаемся "исправить" файл
                    $recoveryCommand = sprintf(
                        '%s -err_detect ignore_err -i %s -c:a libopus -b:a 64k -ar 48000 -strict -2 -y %s 2>&1',
                        escapeshellarg($ffmpegPath),
                        escapeshellarg($filePath),
                        escapeshellarg($actualOutputPath)
                    );
                    
                    $recoveryOutput = [];
                    $recoveryReturnCode = 0;
                    exec($recoveryCommand, $recoveryOutput, $recoveryReturnCode);
                    
                    if ($recoveryReturnCode !== 0 || !file_exists($actualOutputPath)) {
                        $recoveryErrorOutput = implode("\n", $recoveryOutput);
                        Log::error('AudioConverter: Conversion failed with all methods', [
                            'opus_return_code' => $returnCode,
                            'opus_output' => $errorOutput,
                            'vorbis_return_code' => $fallbackReturnCode,
                            'vorbis_output' => $fallbackErrorOutput,
                            'recovery_return_code' => $recoveryReturnCode,
                            'recovery_output' => $recoveryErrorOutput,
                            'source' => $filePath,
                            'destination' => $actualOutputPath,
                            'source_exists' => file_exists($filePath),
                            'source_readable' => file_exists($filePath) ? is_readable($filePath) : false,
                            'source_size' => file_exists($filePath) ? filesize($filePath) : 0,
                            'source_mime' => file_exists($filePath) ? mime_content_type($filePath) : null,
                        ]);
                        
                        // Удаляем временный файл если он был создан
                        if ($tempOutputPath && file_exists($tempOutputPath)) {
                            unlink($tempOutputPath);
                        }
                        return null;
                    }
                    
                    Log::info('AudioConverter: Conversion successful with error correction mode', [
                        'source' => $filePath,
                        'destination' => $actualOutputPath,
                    ]);
                }
                
                Log::info('AudioConverter: Conversion successful with libvorbis fallback', [
                    'source' => $filePath,
                    'destination' => $actualOutputPath,
                ]);
            }

            // Если использовался временный файл, перемещаем его на место
            if ($tempOutputPath && file_exists($tempOutputPath)) {
                // Удаляем старый файл если он существует
                if (file_exists($fullOutputPath)) {
                    unlink($fullOutputPath);
                }
                // Перемещаем временный файл на место
                if (!rename($tempOutputPath, $fullOutputPath)) {
                    Log::error('AudioConverter: Failed to move temp file to final location', [
                        'temp_path' => $tempOutputPath,
                        'final_path' => $fullOutputPath,
                    ]);
                    unlink($tempOutputPath);
                    return null;
                }
                Log::info('AudioConverter: Temp file moved to final location', [
                    'temp_path' => $tempOutputPath,
                    'final_path' => $fullOutputPath,
                ]);
            }

            // Проверяем размер файла
            $fileSize = filesize($fullOutputPath);
            if ($fileSize === 0) {
                Log::error('AudioConverter: Converted file is empty', [
                    'output_path' => $fullOutputPath,
                ]);
                unlink($fullOutputPath);
                return null;
            }

            Log::info('AudioConverter: Conversion successful', [
                'source' => $filePath,
                'destination' => $fullOutputPath,
                'file_size' => $fileSize,
            ]);

            return $outputPath;

        } catch (Exception $e) {
            Log::error('AudioConverter: Exception during conversion', [
                'message' => $e->getMessage(),
                'file_path' => $filePath,
                'trace' => $e->getTraceAsString(),
            ]);
            return null;
        }
    }

    /**
     * Проверяет, является ли файл форматом OGG
     * 
     * @param string|null $mimeType MIME-тип файла
     * @param string $filePath Путь к файлу
     * @return bool
     */
    private function isOggFormat(?string $mimeType, string $filePath): bool
    {
        // Проверяем реальный формат файла по заголовку (OGG файлы начинаются с "OggS")
        if ($this->hasOggHeader($filePath)) {
            return true;
        }

        // Проверяем по MIME-типу (но только если заголовок тоже OGG)
        if ($mimeType === 'audio/ogg' || $mimeType === 'audio/opus') {
            // Дополнительно проверяем заголовок, чтобы избежать ложных срабатываний
            return $this->hasOggHeader($filePath);
        }

        // Проверяем по расширению (но только если заголовок тоже OGG)
        $extension = strtolower(pathinfo($filePath, PATHINFO_EXTENSION));
        if ($extension === 'ogg' || $extension === 'opus') {
            // Дополнительно проверяем заголовок, чтобы избежать ложных срабатываний
            return $this->hasOggHeader($filePath);
        }

        return false;
    }

    /**
     * Проверяет, имеет ли файл корректный OGG заголовок
     * OGG файлы начинаются с магических байтов "OggS"
     * 
     * @param string $filePath Путь к файлу
     * @return bool
     */
    private function hasOggHeader(string $filePath): bool
    {
        if (!file_exists($filePath)) {
            return false;
        }

        $handle = @fopen($filePath, 'rb');
        if (!$handle) {
            return false;
        }

        // Читаем первые 4 байта (OGG заголовок: "OggS")
        $header = fread($handle, 4);
        fclose($handle);

        return $header === "OggS";
    }

    /**
     * Валидирует OGG файл перед отправкой в Yandex API
     * 
     * @param string $filePath Путь к файлу
     * @return bool
     */
    public function validateOggFile(string $filePath): bool
    {
        if (!file_exists($filePath)) {
            Log::warning('AudioConverter: File not found for validation', [
                'file_path' => $filePath,
            ]);
            return false;
        }

        // Проверяем заголовок OGG
        if (!$this->hasOggHeader($filePath)) {
            Log::warning('AudioConverter: File does not have OGG header', [
                'file_path' => $filePath,
            ]);
            return false;
        }

        // Проверяем размер файла
        $fileSize = filesize($filePath);
        if ($fileSize === 0) {
            Log::warning('AudioConverter: OGG file is empty', [
                'file_path' => $filePath,
            ]);
            return false;
        }

        return true;
    }

    /**
     * Получает путь к FFmpeg
     * 
     * @return string|null
     */
    public function getFfmpegPath(): ?string
    {
        // Используем прямой путь без проверки file_exists
        // PHP-FPM может не видеть файл из-за chroot или ограничений,
        // но команда может работать
        $ffmpegPath = '/usr/bin/ffmpeg';
        
        // Пробуем выполнить команду напрямую
        $output = [];
        $returnCode = 0;
        $lastError = error_get_last();
        @exec($ffmpegPath . ' -version 2>&1', $output, $returnCode);
        $errorAfterExec = error_get_last();
        
        if ($returnCode === 0 && !empty($output)) {
            Log::info('AudioConverter: FFmpeg works at /usr/bin/ffmpeg', [
                'output_sample' => implode("\n", array_slice($output, 0, 2)),
            ]);
            return $ffmpegPath;
        }
        
        // Логируем детали первой попытки
        Log::debug('AudioConverter: Direct path check failed', [
            'path' => $ffmpegPath,
            'return_code' => $returnCode,
            'output' => implode("\n", array_slice($output, 0, 5)),
            'error_before' => $lastError,
            'error_after' => $errorAfterExec,
        ]);
        
        // Если прямой путь не работает, пробуем просто 'ffmpeg'
        // (может работать если PATH настроен правильно)
        $output = [];
        $returnCode = 0;
        @exec('ffmpeg -version 2>&1', $output, $returnCode);
        if ($returnCode === 0 && !empty($output)) {
            Log::info('AudioConverter: FFmpeg works via PATH');
            return 'ffmpeg';
        }
        
        // Пробуем найти через which
        $output = [];
        $returnCode = 0;
        @exec('which ffmpeg 2>&1', $output, $returnCode);
        if ($returnCode === 0 && !empty($output[0])) {
            $path = trim($output[0]);
            // Проверяем, что найденный путь действительно работает
            $testOutput = [];
            $testReturnCode = 0;
            @exec($path . ' -version 2>&1', $testOutput, $testReturnCode);
            if ($testReturnCode === 0) {
                Log::info('AudioConverter: Found FFmpeg via which', ['path' => $path]);
                return $path;
            }
        }
        
        // Проверяем, может ли PHP вообще выполнять exec()
        $testOutput = [];
        $testReturnCode = 0;
        @exec('echo "test"', $testOutput, $testReturnCode);
        $execAvailable = ($testReturnCode === 0 && !empty($testOutput));
        
        Log::error('AudioConverter: FFmpeg not found', [
            'direct_path_return' => $returnCode,
            'direct_path_output' => implode("\n", array_slice($output, 0, 5)),
            'which_return' => $returnCode,
            'which_output' => implode("\n", array_slice($output, 0, 3)),
            'exec_available' => $execAvailable,
            'disabled_functions' => ini_get('disable_functions'),
        ]);
        
        return null;
    }

    /**
     * Проверяет доступность FFmpeg
     * 
     * @return bool
     */
    private function isFfmpegAvailable(): bool
    {
        return $this->getFfmpegPath() !== null;
    }

    /**
     * Получает MIME-тип файла
     * 
     * @param string $filePath Путь к файлу
     * @return string|null
     */
    public function getMimeType(string $filePath): ?string
    {
        if (!file_exists($filePath)) {
            return null;
        }

        return mime_content_type($filePath) ?: null;
    }
}

