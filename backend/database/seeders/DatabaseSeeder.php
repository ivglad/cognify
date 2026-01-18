<?php

namespace Database\Seeders;

use App\Models\User;
use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\Hash;

class DatabaseSeeder extends Seeder
{
    /**
     * Основной сидер базы данных.
     * Создаёт супер-админа и вызывает сидеры организаций.
     */
    public function run(): void
    {
        $this->createSuperAdmin();

        $this->call([
            TenantSeeder::class,
            LlmRoutingProfileSeeder::class,
        ]);
    }

    /**
     * Создаёт супер-админа системы (доступ ко всем организациям)
     */
    private function createSuperAdmin(): void
    {
        User::updateOrCreate(
            ['email' => 'analyticum@mail.ru'],
            [
                'name' => 'Super Admin',
                'password' => Hash::make('analyticumpro'),
                'is_super_admin' => true,
                'tenant_id' => null,
            ]
        );
    }
}
