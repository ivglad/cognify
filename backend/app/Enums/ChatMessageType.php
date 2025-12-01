<?php

namespace App\Enums;

use InvalidArgumentException;

enum ChatMessageType: string
{
    case TEXT  = 'text';
    case VOICE = 'voice';
    case RAG   = 'rag';
    case ERROR = 'error';

    public static function fromString(?string $value): self
    {
        return match ($value) {
            'text'  => self::TEXT,
            'voice' => self::VOICE,
            'rag'   => self::RAG,
            'error' => self::ERROR,
            default => throw new InvalidArgumentException("Unknown MessageType: $value"),
        };
    }
}
