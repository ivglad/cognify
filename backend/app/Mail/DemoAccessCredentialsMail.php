<?php

namespace App\Mail;

use Illuminate\Bus\Queueable;
use Illuminate\Mail\Mailable;
use Illuminate\Mail\Mailables\Content;
use Illuminate\Mail\Mailables\Envelope;
use Illuminate\Queue\SerializesModels;

class DemoAccessCredentialsMail extends Mailable
{
    use Queueable, SerializesModels;

    public function __construct(
        public readonly string $recipientName,
        public readonly string $companyName,
        public readonly string $email,
        public readonly string $temporaryPassword,
        public readonly string $expiresAt,
        public readonly string $frontendUrl,
        public readonly string $adminUrl,
    ) {}

    public function envelope(): Envelope
    {
        return new Envelope(
            subject: 'Ваш demo-доступ к Docwise',
        );
    }

    public function content(): Content
    {
        return new Content(
            view: 'emails.demo-access-credentials',
            with: [
                'recipientName' => $this->recipientName,
                'companyName' => $this->companyName,
                'email' => $this->email,
                'temporaryPassword' => $this->temporaryPassword,
                'expiresAt' => $this->expiresAt,
                'frontendUrl' => $this->frontendUrl,
                'adminUrl' => $this->adminUrl,
            ],
        );
    }

    public function attachments(): array
    {
        return [];
    }
}
