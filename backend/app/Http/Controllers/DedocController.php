<?php

namespace App\Http\Controllers;

use App\Services\DedocService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

class DedocController extends Controller
{
    public function __construct(
        protected DedocService $dedocService
    ) {}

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
            'file' => ['required', 'file'],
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

    public function version(): JsonResponse
    {
        return response()->json([
            'dedoc_url' => config('services.dedoc.url'),
            'version' => $this->dedocService->version(),
            'timeout' => config('services.dedoc.timeout'),
        ]);
    }
}