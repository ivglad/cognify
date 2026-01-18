<?php

return [

    /*
    |--------------------------------------------------------------------------
    | Third Party Services
    |--------------------------------------------------------------------------
    |
    | This file is for storing the credentials for third party services such
    | as Mailgun, Postmark, AWS and more. This file provides the de facto
    | location for this type of information, allowing packages to have
    | a conventional file to locate the various service credentials.
    |
    */

    'postmark' => [
        'token' => env('POSTMARK_TOKEN'),
    ],

    'resend' => [
        'key' => env('RESEND_KEY'),
    ],

    'ses' => [
        'key' => env('AWS_ACCESS_KEY_ID'),
        'secret' => env('AWS_SECRET_ACCESS_KEY'),
        'region' => env('AWS_DEFAULT_REGION', 'us-east-1'),
    ],

    'slack' => [
        'notifications' => [
            'bot_user_oauth_token' => env('SLACK_BOT_USER_OAUTH_TOKEN'),
            'channel' => env('SLACK_BOT_USER_DEFAULT_CHANNEL'),
        ],
    ],

    'yandex' => [
        'api_key' => env('YANDEX_API_KEY'),
        'folder_id' => env('YANDEX_FOLDER_ID'),
        'url' => env('YANDEX_API_URL'),
    ],

    'rag' => [
        'url' => env('RAG_URL', 'http://rag:8000'),
        'timeout' => env('RAG_TIMEOUT', 60),
        'job_timeout' => env('RAG_JOB_TIMEOUT', 7200),
        'api_key' => env('RAG_API_KEY'),
        'shared_path' => env('RAG_SHARED_PATH', '/app/uploads/tenants'),
        'local_tenants_path' => env('RAG_LOCAL_TENANTS_PATH', 'app/tenants'),
    ],

    'llm_proxy' => [
        'base_url' => env('LLM_PROXY_BASE_URL'),
        'api_key' => env('LLM_PROXY_API_KEY'),
    ],

    'speechkit' => [
        'url' => env('SPEECHKIT_URL', 'http://speech:8000'),
        'timeout' => env('SPEECHKIT_TIMEOUT', 30),
    ],
];
