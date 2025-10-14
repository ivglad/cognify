<?php

namespace App\Http\Controllers;

use App\Models\User;
use Illuminate\Http\Request;
use App\Repositories\DocumentRepository;
use App\Repositories\UserRepository;
use App\Http\Resources\Documents\DocumentCollection;
use App\Http\Responses\NotExistsResponse;
use Illuminate\Http\JsonResponse;

class DocumentController extends Controller
{
    public function __construct(
        private DocumentRepository $documentRepository,
        private UserRepository $userRepository
    ) {}

    public function list(Request $request): DocumentCollection | NotExistsResponse
    {
        if ($request->telegram_id) {
            $user = $this->userRepository->findByTelegramId($request->telegram_id);
        } else {
            $user = User::where('email', 'admin@example.com')->first(); // for test
        }
        
        if (!$user) {
            return new NotExistsResponse("Пользователь не найден");
        }

        $documents = $this->documentRepository->list($user);

        return new DocumentCollection($documents);
    }
}