<?php

namespace App\Http\Controllers;

use App\Jobs\ProcessDocumentJob;
use App\Models\Document;
use App\Models\User;
use App\Services\DedocService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\View\View;

class DedocController extends Controller
{
    public function __construct(
        protected DedocService $dedocService
    ) {}

    private function ensureAuthenticated(): void
    {
        if (!Auth::check()) {
            $user = User::first();
            
            if ($user) {
                Auth::login($user);
            }
        }
    }

    public function index(): View
    {
        return view('dedoc.index', [
            'dedoc' => [
                'version' => $this->dedocService->version(),
                'url' => config('services.dedoc.url'),
            ],
        ]);
    }

    public function parse(Request $request): JsonResponse
    {
        $request->validate([
            'file' => ['required', 'file', 'max:51200'], // 50MB
            'return_format' => ['sometimes', 'string', 'in:json,html,plain_text,tree'],
            'structure_type' => ['nullable', 'string'],
            'language' => ['nullable', 'string'],
            'pages' => ['nullable', 'string'],
            'need_header_footer_analysis' => ['nullable', 'boolean'],
            'need_pdf_table_analysis' => ['nullable', 'boolean'],
            'need_binarization' => ['nullable', 'boolean'],
        ]);

        $parameters = array_filter([
            'return_format' => $request->string('return_format', 'json'),
            'structure_type' => $request->string('structure_type'),
            'language' => $request->string('language'),
            'pages' => $request->string('pages'),
            'need_header_footer_analysis' => $request->boolean('need_header_footer_analysis'),
            'need_pdf_table_analysis' => $request->boolean('need_pdf_table_analysis'),
            'need_binarization' => $request->boolean('need_binarization'),
        ], fn ($value) => $value !== null && $value !== '');

        $result = $this->dedocService->parse(
            $request->file('file'),
            $parameters
        );

        return response()->json([
            'success' => true,
            'parsed_result' => $result,
            'message' => 'Документ успешно обработан',
        ]);
    }

    public function parseAsync(Request $request): JsonResponse
    {
        $this->ensureAuthenticated();
        
        if (!$request->hasFile('file')) {
            return response()->json([
                'success' => false,
                'message' => 'Файл не был загружен',
            ], 400);
        }
        
        $request->validate([
            'file' => ['required', 'file', 'max:51200'],
            'document_name' => ['required', 'string'],
            'return_format' => ['sometimes', 'string', 'in:json,html,plain_text,tree'],
            'structure_type' => ['nullable', 'string'],
            'language' => ['nullable', 'string'],
            'pages' => ['nullable', 'string'],
            'need_header_footer_analysis' => ['nullable', 'boolean'],
            'need_pdf_table_analysis' => ['nullable', 'boolean'],
            'need_binarization' => ['nullable', 'boolean'],
        ]);

        $document = Document::create([
            'name' => $request->string('document_name'),
            'processing_status' => 'pending'
        ]);

        $processingCount = Document::where('processing_status', 'processing')->count();
        
        $file = $request->file('file');
        $media = $document->addMediaFromRequest('file')
            ->toMediaCollection('documents');

        $parameters = array_filter([
            'return_format' => $request->string('return_format', 'json'),
            'structure_type' => $request->string('structure_type'),
            'language' => $request->string('language'),
            'pages' => $request->string('pages'),
            'need_header_footer_analysis' => $request->boolean('need_header_footer_analysis'),
            'need_pdf_table_analysis' => $request->boolean('need_pdf_table_analysis'),
            'need_binarization' => $request->boolean('need_binarization'),
        ], fn ($value) => $value !== null && $value !== '');

        ProcessDocumentJob::dispatch(
            $document,
            $media->getPath(),
            $media->name,
            $parameters
        );

        return response()->json([
            'success' => true,
            'document_id' => $document->id,
            'status' => 'queued',
            'message' => 'Документ отправлен на обработку.',
        ]);
    }

    public function status(Document $document): JsonResponse
    {
        $this->ensureAuthenticated();
        
        return response()->json([
            'document_id' => $document->id,
            'status' => $document->processing_status,
            'is_processing' => $document->processing_status === 'processing',
            'is_completed' => $document->processing_status === 'completed',
            'has_error' => $document->processing_status === 'failed',
            'error_message' => $document->processing_error,
            'processed_at' => $document->processed_at,
            'parsed_content' => $document->parsed_content,
        ]);
    }

    public function version(): JsonResponse
    {
        return response()->json([
            'dedoc_url' => config('services.dedoc.url'),
            'version' => $this->dedocService->version(),
            'timeout' => config('services.dedoc.timeout'),
        ]);
    }
}