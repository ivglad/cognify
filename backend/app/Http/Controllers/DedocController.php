<?php

namespace App\Http\Controllers;

use App\Models\Document;
use App\Services\DedocService;
use Illuminate\Http\Request;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Facades\Storage;
use Illuminate\View\View;
use Symfony\Component\HttpFoundation\Response;

class DedocController extends Controller
{
    protected DedocService $dedocService;

    public function __construct(DedocService $dedocService)
    {
        $this->dedocService = $dedocService;
    }

    public function index(): View
    {
        $dedoc = [
            'version' => $this->dedocService->version(),
            'url' => config('services.dedoc.url')
        ];

        return view('dedoc.index', compact('dedoc'));
    }

    public function parse(Request $request): JsonResponse
    {
        try {

            $request->validate(['file' => ['required']]);

            $file = $request->file('file');
            
            $parameters = array_filter([
                'return_format' => $request->input('return_format', 'json'),
                'structure_type' => $request->input('structure_type'),
                'language' => $request->input('language'),
                'pages' => $request->input('pages'),
                'need_header_footer_analysis' => $request->boolean('need_header_footer_analysis'),
                'need_pdf_table_analysis' => $request->boolean('need_pdf_table_analysis'),
                'need_binarization' => $request->boolean('need_binarization'),
            ]);

            $result = $this->dedocService->parse($file, $parameters);

            return response()->json([
                'success' => true,
                'document' => $file,
                'parsed_result' => $result,
                'message' => 'Документ успешно загружен и обработан'
            ]);

        } catch (\Illuminate\Validation\ValidationException $e) {
            return response()->json([
                'success' => false,
                'message' => 'Ошибка валидации',
                'errors' => $e->errors()
            ], Response::HTTP_UNPROCESSABLE_ENTITY);

        } catch (\Exception $e) {
            Log::error('Ошибка при обработке документа', [
                'error' => $e->getMessage(),
                'trace' => $e->getTraceAsString()
            ]);

            return response()->json([
                'success' => false,
                'message' => 'Произошла ошибка при обработке документа: ' . $e->getMessage()
            ], Response::HTTP_INTERNAL_SERVER_ERROR);
        }
    }

    public function version(): JsonResponse
    {
        $version = $this->dedocService->version();
        
        return response()->json([
            'dedoc_url' => config('services.dedoc.url'),
            'version' => $version,
            'timeout' => config('services.dedoc.timeout')
        ]);
    }
}