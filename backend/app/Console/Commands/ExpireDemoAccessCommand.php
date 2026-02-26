<?php

namespace App\Console\Commands;

use App\Models\Tenant;
use App\Models\User;
use Illuminate\Console\Command;
use Illuminate\Support\Facades\Log;

class ExpireDemoAccessCommand extends Command
{
    protected $signature = 'demo:expire-access';

    protected $description = 'Блокирует истёкшие demo-организации и отзывает токены пользователей.';

    public function handle(): int
    {
        $expiredCount = 0;

        Tenant::query()
            ->withoutGlobalScopes()
            ->where('access_type', 'demo')
            ->where('access_status', 'active')
            ->whereNotNull('access_expires_at')
            ->where('access_expires_at', '<=', now())
            ->chunkById(100, function ($tenants) use (&$expiredCount) {
                foreach ($tenants as $tenant) {
                    $tenant->update([
                        'access_status' => 'expired',
                    ]);

                    User::query()
                        ->withoutGlobalScopes()
                        ->where('tenant_id', $tenant->id)
                        ->each(function (User $user) {
                            $user->tokens()->delete();
                        });

                    $expiredCount++;

                    Log::info('Demo tenant expired', [
                        'tenant_id' => $tenant->id,
                        'expires_at' => $tenant->access_expires_at?->toISOString(),
                    ]);
                }
            });

        $this->info("Expired demo tenants: {$expiredCount}");

        return self::SUCCESS;
    }
}
