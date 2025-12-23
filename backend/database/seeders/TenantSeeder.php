<?php

namespace Database\Seeders;

use App\Models\Tenant;
use App\Models\User;
use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;
use Spatie\Permission\Models\Permission;
use Spatie\Permission\Models\Role;

class TenantSeeder extends Seeder
{
    /**
     * Run the database seeds.
     */
    public function run(): void
    {
        // Сбросим team_id для создания глобального пермишена
        setPermissionsTeamId(null);
        
        $permissionName = 'documents.read';
        $permission = Permission::firstOrCreate(
            ['name' => $permissionName, 'guard_name' => 'web', 'tenant_id' => null]
        );

        $organizations = [
            [
                'name' => 'Organization 1',
                'email' => 'user1@example.com',
            ],
            [
                'name' => 'Organization 2',
                'email' => 'user2@example.com',
            ],
            [
                'name' => 'Organization 3',
                'email' => 'user3@example.com',
            ],
        ];

        foreach ($organizations as $org) {
            // Создаем организацию (Tenant)
            $tenant = Tenant::firstOrCreate(
                ['slug' => Str::slug($org['name'])],
                [
                    'name' => $org['name'],
                    'is_active' => true,
                ]
            );

            // Устанавливаем контекст тенанта для Spatie
            setPermissionsTeamId($tenant->id);

            // Создаем роль "Читатель" для конкретного тенанта
            $role = Role::firstOrCreate(
                ['name' => 'reader', 'guard_name' => 'web', 'tenant_id' => $tenant->id]
            );

            // Выдаем роли разрешение (глобальное)
            if (!$role->hasPermissionTo($permission)) {
                $role->givePermissionTo($permission);
            }

            // Создаем пользователя
            $user = User::firstOrCreate(
                ['email' => $org['email']],
                [
                    'name' => 'User ' . $org['name'],
                    'password' => Hash::make('password'),
                    'tenant_id' => $tenant->id,
                    'is_super_admin' => false,
                ]
            );

            // Назначаем роль пользователю
            if (!$user->hasRole('reader')) {
                $user->assignRole($role);
            }
        }
    }
}
