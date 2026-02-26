<?php

namespace App\Exceptions;

use RuntimeException;

class DemoAccessException extends RuntimeException
{
    public function __construct(
        public readonly string $errorCode,
        string $message,
        public readonly int $status = 403,
        public readonly array $context = [],
    ) {
        parent::__construct($message);
    }

    public function toArray(): array
    {
        return [
            'success' => false,
            'code' => $this->errorCode,
            'message' => $this->getMessage(),
            'context' => $this->context,
        ];
    }
}
