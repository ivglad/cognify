<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        $tableNames = config('permission.table_names');
        $columnNames = config('permission.column_names');
        $teamForeignKey = $columnNames['team_foreign_key'];

        // Добавляем tenant_id в таблицу roles
        Schema::table($tableNames['roles'], function (Blueprint $table) use ($teamForeignKey) {
            if (!Schema::hasColumn($tableNames['roles'] ?? 'roles', $teamForeignKey)) {
                $table->unsignedBigInteger($teamForeignKey)->nullable()->after('id');
                $table->index($teamForeignKey, 'roles_tenant_id_index');
            }
        });

        // Добавляем tenant_id в model_has_roles
        Schema::table($tableNames['model_has_roles'], function (Blueprint $table) use ($teamForeignKey, $tableNames) {
            if (!Schema::hasColumn($tableNames['model_has_roles'], $teamForeignKey)) {
                $table->unsignedBigInteger($teamForeignKey)->nullable()->after('role_id');
                $table->index($teamForeignKey, 'model_has_roles_tenant_id_index');
            }
        });

        // Добавляем tenant_id в model_has_permissions
        Schema::table($tableNames['model_has_permissions'], function (Blueprint $table) use ($teamForeignKey, $tableNames) {
            if (!Schema::hasColumn($tableNames['model_has_permissions'], $teamForeignKey)) {
                $table->unsignedBigInteger($teamForeignKey)->nullable()->after('permission_id');
                $table->index($teamForeignKey, 'model_has_permissions_tenant_id_index');
            }
        });

        // Очищаем кэш разрешений
        app('cache')
            ->store(config('permission.cache.store') != 'default' ? config('permission.cache.store') : null)
            ->forget(config('permission.cache.key'));
    }

    public function down(): void
    {
        $tableNames = config('permission.table_names');
        $columnNames = config('permission.column_names');
        $teamForeignKey = $columnNames['team_foreign_key'];

        Schema::table($tableNames['roles'], function (Blueprint $table) use ($teamForeignKey) {
            $table->dropIndex('roles_tenant_id_index');
            $table->dropColumn($teamForeignKey);
        });

        Schema::table($tableNames['model_has_roles'], function (Blueprint $table) use ($teamForeignKey) {
            $table->dropIndex('model_has_roles_tenant_id_index');
            $table->dropColumn($teamForeignKey);
        });

        Schema::table($tableNames['model_has_permissions'], function (Blueprint $table) use ($teamForeignKey) {
            $table->dropIndex('model_has_permissions_tenant_id_index');
            $table->dropColumn($teamForeignKey);
        });
    }
};
