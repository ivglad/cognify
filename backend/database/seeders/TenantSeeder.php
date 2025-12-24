<?php

namespace Database\Seeders;

use App\Models\Permission;
use App\Models\Role;
use App\Models\Tenant;
use App\Models\User;
use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;
use Spatie\Permission\PermissionRegistrar;

class TenantSeeder extends Seeder
{
    /**
     * Конфигурация организаций
     */
    private const ORGANIZATIONS = [
        ['name' => 'Сфера', 'admin_email' => 'admin@sfera.com', 'admin_password' => 'sfera'],
        ['name' => 'Квант', 'admin_email' => 'admin@kvant.com', 'admin_password' => 'kvant'],
        ['name' => 'Атлант', 'admin_email' => 'admin@atlant.com', 'admin_password' => 'atlant'],
    ];

    public function run(): void
    {
        $permissionRegistrar = app(PermissionRegistrar::class);

        foreach (self::ORGANIZATIONS as $config) {
            $tenant = Tenant::firstOrCreate(
                ['slug' => Str::slug($config['name'])],
                ['name' => $config['name'], 'is_active' => true]
            );

            $permissionRegistrar->setPermissionsTeamId($tenant->id);

            // Одно разрешение "чтение" для тенанта
            $permission = Permission::firstOrCreate([
                'name' => 'чтение',
                'guard_name' => 'web',
                'tenant_id' => $tenant->id,
            ]);

            // Роли
            $roleUser = Role::firstOrCreate([
                'name' => 'пользователь',
                'guard_name' => 'web',
                'tenant_id' => $tenant->id,
            ]);
            $roleUser->syncPermissions([$permission]);

            $roleAdmin = Role::firstOrCreate([
                'name' => 'админ',
                'guard_name' => 'web',
                'tenant_id' => $tenant->id,
            ]);
            $roleAdmin->syncPermissions([$permission]);

            // Администратор организации
            $admin = User::updateOrCreate(
                ['email' => $config['admin_email']],
                [
                    'name' => 'Администратор ' . $config['name'],
                    'password' => Hash::make($config['admin_password']),
                    'tenant_id' => $tenant->id,
                    'is_super_admin' => false,
                ]
            );
            $admin->syncRoles([$roleAdmin]);
        }

        $permissionRegistrar->setPermissionsTeamId(null);
    }
}
