<?php

namespace App\Http\Controllers;

use App\Http\Requests\Public\CreateDemoAccessRequest;
use App\Services\DemoProvisioningService;
use Illuminate\Http\JsonResponse;

class PublicDemoAccessController extends Controller
{
    public function __construct(
        private readonly DemoProvisioningService $demoProvisioningService,
    ) {}

    public function store(CreateDemoAccessRequest $request): JsonResponse
    {
        $this->demoProvisioningService->assertApiKey(
            providedApiKey: $request->header('X-API-Key'),
            payload: $request->validated(),
            ipAddress: $request->ip(),
            userAgent: $request->userAgent(),
        );

        $result = $this->demoProvisioningService->createDemoAccess(
            payload: $request->validated(),
            ipAddress: $request->ip(),
            userAgent: $request->userAgent(),
        );

        return response()->json([
            'success' => true,
            'data' => [
                'request_id' => $result['request_id'],
                'demo_expires_at' => $result['demo_expires_at'],
                'message' => 'Ссылка на demo-доступ отправлена на email.',
            ],
        ], 201);
    }
}
