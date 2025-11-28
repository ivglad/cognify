<?php

namespace App\Console\Commands;

use App\Facades\RAG;
use Illuminate\Console\Command;

class AnswerInRAGCommand extends Command
{
    /**
     * The name and signature of the console command.
     *
     * @var string
     */
    protected $signature = 'rag:answer {query : Вопрос для RAG}';

    /**
     * The console command description.
     *
     * @var string
     */
    protected $description = 'Отправляет вопрос в RAG';

    /**
     * Execute the console command.
     */
    public function handle()
    {
        $query = $this->argument('query');

        $this->info("Отправляю вопрос в RAG: {$query}");

        RAG::answer($query);

        $this->info('Job отправлен в очередь. Проверьте логи.');

        return self::SUCCESS;
    }
}
