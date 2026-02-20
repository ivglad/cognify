<?php

namespace App\Http\Controllers;

use App\Http\Requests\Auth\LoginRequest;
use App\Http\Requests\Auth\RegisterRequest;
use App\Http\Resources\Users\UserResource;
use App\Http\Responses\NoContentResponse;
use App\Http\Responses\UnauthorizedResponse;
use App\Repositories\UserRepository;
use App\Services\TenantAccessService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class UserController extends Controller
{
    public function __construct(
        private UserRepository $userRepository,
        private TenantAccessService $tenantAccessService,
    ) {}

    public function register(RegisterRequest $request): UserResource
    {
        $user = $this->userRepository->create(
            $request->name,
            $request->email,
            $request->password,
        );

        $token = $this->userRepository->createToken($user);

        return (new UserResource($user))->withToken($token);
    }

    public function login(LoginRequest $request): UserResource|UnauthorizedResponse
    {
        $user = $this->userRepository->findByEmail($request->email);

        if (!$user || !$this->userRepository->checkPassword($user, $request->password)) {
            return new UnauthorizedResponse();
        }

        $this->tenantAccessService->assertUserCanAuthenticate($user);

        $token = $this->userRepository->createToken($user);

        return (new UserResource($user))->withToken($token);
    }

    public function logout(Request $request): NoContentResponse
    {
        $this->userRepository->revokeCurrentToken($request->user());

        return new NoContentResponse();
    }

    public function profile(Request $request): UserResource
    {
        return new UserResource($request->user());
    }

    public function accessState(Request $request): JsonResponse
    {
        return response()->json([
            'success' => true,
            'data' => $this->tenantAccessService->getAccessStateForUser($request->user()),
        ]);
    }
}
