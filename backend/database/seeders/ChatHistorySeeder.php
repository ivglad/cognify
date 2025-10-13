<?php

namespace Database\Seeders;

use App\Models\User;
use App\Models\ChatHistory;
use Illuminate\Database\Seeder;

class ChatHistorySeeder extends Seeder
{
    public function run(): void
    {
        $user = User::first();
        
        if (!$user) {
            return;
        }

        $testMessages = [
            [
                'user_message' => 'Привет!',
                'bot_response' => 'Привет! Как дела? Чем могу помочь?',
                'message_type' => 'text',
            ],
            [
                'user_message' => 'Что ты умеешь?',
                'bot_response' => 'Я могу отвечать на ваши вопросы и помогать с различными задачами. В будущем здесь будет подключен настоящий LLM!',
                'message_type' => 'text',
            ],
            [
                'user_message' => 'Расскажи анекдот',
                'bot_response' => 'Спасибо за ваше сообщение! Я получил: "Расскажи анекдот". Скоро здесь будет умный ИИ-помощник!',
                'message_type' => 'text',
            ],
        ];

        foreach ($testMessages as $message) {
            ChatHistory::create([
                'user_id' => $user->id,
                'user_message' => $message['user_message'],
                'bot_response' => $message['bot_response'],
                'message_type' => $message['message_type'],
                'metadata' => null,
            ]);
        }
    }
}