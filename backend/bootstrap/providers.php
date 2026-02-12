<?php

return [
    App\Providers\AppServiceProvider::class,
    ...(((($_ENV['APP_ENV'] ?? getenv('APP_ENV')) ?: 'production') === 'production') ? [] : [App\Providers\TelescopeServiceProvider::class]),
];
