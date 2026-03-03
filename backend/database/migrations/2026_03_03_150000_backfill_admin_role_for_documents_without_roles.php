<?php

use App\Models\Document;
use Illuminate\Database\Migrations\Migration;
use Illuminate\Support\Facades\DB;

return new class extends Migration
{
    private const ADMIN_ROLE_NAMES = [
        'админ',
        'admin',
        'администратор',
        'administrator',
    ];

    public function up(): void
    {
        $tableNames = config('permission.table_names');
        $columnNames = config('permission.column_names');

        $rolesTable = $tableNames['roles'] ?? 'roles';
        $modelHasRolesTable = $tableNames['model_has_roles'] ?? 'model_has_roles';
        $teamForeignKey = $columnNames['team_foreign_key'] ?? 'tenant_id';
        $rolePivotKey = $columnNames['role_pivot_key'] ?? 'role_id';
        $modelMorphKey = $columnNames['model_morph_key'] ?? 'model_id';
        $documentModelType = Document::class;

        $adminRolesByTenant = DB::table($rolesTable)
            ->select('id', $teamForeignKey)
            ->whereNotNull($teamForeignKey)
            ->whereRaw('LOWER(name) IN (?, ?, ?, ?)', self::ADMIN_ROLE_NAMES)
            ->get()
            ->keyBy($teamForeignKey);

        if ($adminRolesByTenant->isEmpty()) {
            return;
        }

        DB::table('documents')
            ->select('id', 'tenant_id')
            ->whereNotNull('tenant_id')
            ->orderBy('id')
            ->chunkById(500, function ($documents) use (
                $adminRolesByTenant,
                $modelHasRolesTable,
                $teamForeignKey,
                $rolePivotKey,
                $modelMorphKey,
                $documentModelType
            ): void {
                $documentIds = $documents->pluck('id')->all();
                if (empty($documentIds)) {
                    return;
                }

                $existingRoleAssignments = DB::table($modelHasRolesTable)
                    ->where('model_type', $documentModelType)
                    ->whereIn($modelMorphKey, $documentIds)
                    ->pluck($modelMorphKey)
                    ->all();

                $existingRoleMap = array_flip(array_map('intval', $existingRoleAssignments));
                $insertRows = [];

                foreach ($documents as $document) {
                    $documentId = (int) $document->id;
                    $tenantId = (int) $document->tenant_id;

                    if (isset($existingRoleMap[$documentId])) {
                        continue;
                    }

                    $adminRole = $adminRolesByTenant->get($tenantId);
                    if (!$adminRole) {
                        continue;
                    }

                    $insertRows[] = [
                        $teamForeignKey => $tenantId,
                        $rolePivotKey => (int) $adminRole->id,
                        'model_type' => $documentModelType,
                        $modelMorphKey => $documentId,
                    ];
                }

                if (!empty($insertRows)) {
                    DB::table($modelHasRolesTable)->insertOrIgnore($insertRows);
                }
            });
    }

    public function down(): void
    {
        // Data migration is intentionally irreversible.
    }
};
