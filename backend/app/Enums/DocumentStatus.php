<?php

namespace App\Enums;

use InvalidArgumentException;

enum DocumentStatus: string
{
    case QUEUED     = 'queued';
    case CONVERTED  = 'converted';
    case CHUNKED    = 'chunked';
    case EMBEDDED   = 'embedded';
    case INDEXED    = 'indexed';

    case RETRYING   = 'retrying';
    case ERROR      = 'error';

    public static function fromString(?string $value): self
    {
        return match ($value) {
            'queued'    => self::QUEUED,
            'converted' => self::CONVERTED,
            'chunked'   => self::CHUNKED,
            'embedded'  => self::EMBEDDED,
            'indexed',
            'completed' => self::INDEXED,

            'retrying'  => self::RETRYING,
            'failed',
            'error'     => self::ERROR,

            default     => throw new InvalidArgumentException("Unknown DocumentStatus: $value"),
        };
    }

    public function isProcessing(): bool
    {
        return in_array($this, [
            self::QUEUED,
            self::CONVERTED,
            self::CHUNKED,
            self::EMBEDDED,
            self::RETRYING,
        ], true);
    }

    public function isSuccess(): bool
    {
        return $this === self::INDEXED;
    }

    public function isError(): bool
    {
        return $this === self::ERROR;
    }
}
