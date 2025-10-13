<?php

namespace App\Http\Controllers;

use App\Models\User;
use Illuminate\Http\Request;
use App\Repositories\DocumentRepository;
use App\Http\Resources\Documents\DocumentCollection;
use App\Http\Responses\NotExistsResponse;

class DocumentController extends Controller
{
    public function __construct(
        private DocumentRepository $documentRepository
    ) {}

    public function list(Request $request): DocumentCollection | NotExistsResponse
    {
        $user = User::where('email', 'admin@example.com')->first(); // for test
        
        if (!$user) {
            return new NotExistsResponse("Пользователь не найден");
        }

        $documents = $this->documentRepository->list($user);

        return new DocumentCollection($documents);
    }
}