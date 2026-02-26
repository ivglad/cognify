<?php

return [
    'enabled' => (bool) env('DEMO_ACCESS_ENABLED', true),
    'api_key' => env('DEMO_FORM_API_KEY'),

    'frontend_url' => env('DEMO_FRONTEND_URL', env('APP_URL', 'http://localhost') . '/chat'),
    'admin_url' => env('DEMO_ADMIN_URL', env('APP_URL', 'http://localhost') . '/dashboard/auth'),

    'days' => (int) env('DEMO_DAYS', 3),
    'cooldown_hours' => (int) env('DEMO_COOLDOWN_HOURS', 72),

    'throttle_per_hour' => (int) env('DEMO_THROTTLE_PER_HOUR', 10),
    'throttle_per_day' => (int) env('DEMO_THROTTLE_PER_DAY', 30),

    'limits' => [
        'max_users' => (int) env('DEMO_LIMIT_MAX_USERS', 1),
        'max_documents' => (int) env('DEMO_LIMIT_MAX_DOCUMENTS', 3),
        'max_storage_mb' => (int) env('DEMO_LIMIT_MAX_STORAGE_MB', 100),
        'max_document_size_mb' => (int) env('DEMO_LIMIT_MAX_DOCUMENT_SIZE_MB', 30),
        'max_chat_requests_per_day' => (int) env('DEMO_LIMIT_MAX_CHAT_REQUESTS_PER_DAY', 20),
        'max_rag_requests_per_day' => (int) env('DEMO_LIMIT_MAX_RAG_REQUESTS_PER_DAY', 20),
        'max_rag_tokens_per_day' => (int) env('DEMO_LIMIT_MAX_RAG_TOKENS_PER_DAY', 250000),
        'max_stt_seconds_per_day' => (int) env('DEMO_LIMIT_MAX_STT_SECONDS_PER_DAY', 1800),
    ],
];
