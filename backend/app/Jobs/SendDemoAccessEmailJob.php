<?php

namespace App\Jobs;

use App\Mail\DemoAccessCredentialsMail;
use Illuminate\Bus\Queueable;
use Illuminate\Foundation\Bus\Dispatchable;
use Illuminate\Contracts\Queue\ShouldQueue;
use Illuminate\Queue\InteractsWithQueue;
use Illuminate\Queue\SerializesModels;
use Illuminate\Support\Facades\Mail;

class SendDemoAccessEmailJob implements ShouldQueue
{
    use Dispatchable, InteractsWithQueue, Queueable, SerializesModels;

    public function __construct(
        private readonly string $email,
        private readonly string $recipientName,
        private readonly string $companyName,
        private readonly string $temporaryPassword,
        private readonly string $expiresAt,
        private readonly string $frontendUrl,
        private readonly string $adminUrl,
    ) {}

    public function handle(): void
    {
        Mail::to($this->email)->send(new DemoAccessCredentialsMail(
            recipientName: $this->recipientName,
            companyName: $this->companyName,
            email: $this->email,
            temporaryPassword: $this->temporaryPassword,
            expiresAt: $this->expiresAt,
            frontendUrl: $this->frontendUrl,
            adminUrl: $this->adminUrl,
        ));
    }
}
