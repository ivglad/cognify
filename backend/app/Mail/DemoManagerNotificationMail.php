<?php

namespace App\Mail;

use Illuminate\Bus\Queueable;
use Illuminate\Mail\Mailable;
use Illuminate\Mail\Mailables\Content;
use Illuminate\Mail\Mailables\Envelope;
use Illuminate\Queue\SerializesModels;

class DemoManagerNotificationMail extends Mailable
{
    use Queueable, SerializesModels;

    public function __construct(
        public readonly string $clientName,
        public readonly string $clientEmail,
        public readonly string $clientPhone,
        public readonly string $companyName,
        public readonly string $source,
        public readonly string $expiresAt,
        public readonly int $requestId,
    ) {}

    public function envelope(): Envelope
    {
        return new Envelope(
            subject: 'Выдан demo-доступ: ' . $this->companyName,
        );
    }

    public function content(): Content
    {
        return new Content(
            view: 'emails.demo-manager-notification',
            with: [
                'clientName' => $this->clientName,
                'clientEmail' => $this->clientEmail,
                'clientPhone' => $this->clientPhone,
                'companyName' => $this->companyName,
                'source' => $this->source,
                'expiresAt' => $this->expiresAt,
                'requestId' => $this->requestId,
            ],
        );
    }

    public function attachments(): array
    {
        return [];
    }
}
