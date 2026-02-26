<?php

namespace App\Http\Controllers;

use App\Models\User;
use Illuminate\Http\Request;
use App\Repositories\DocumentRepository;
use App\Repositories\UserRepository;
use App\Services\TenantAccessService;
use App\Http\Resources\Documents\DocumentCollection;
use App\Http\Responses\NotExistsResponse;
use Illuminate\Http\JsonResponse;

class DocumentController extends Controller
{
    public function __construct(
        private DocumentRepository $documentRepository,
        private UserRepository $userRepository,
        private TenantAccessService $tenantAccessService,
    ) {}

    public function list(Request $request): DocumentCollection | NotExistsResponse
    {
        $user = auth()->user();

        if (!$user && $request->telegram_id) {
            if ($request->tenant_id) {
                $user = $this->userRepository->findByTelegramIdAndTenant($request->telegram_id, $request->tenant_id);
                if ($user) {
                    auth()->setUser($user);
                    setPermissionsTeamId($request->tenant_id);
                }
            } else {
                $user = $this->userRepository->findByTelegramId($request->telegram_id);
                if ($user) {
                    auth()->setUser($user);
                }
            }
        }
        
        if (!$user) {
            return new NotExistsResponse("Пользователь не найден");
        }

        $this->tenantAccessService->assertTenantAccessForUser($user);

        $documents = $this->documentRepository->list($user);

        return new DocumentCollection($documents);
    }
}