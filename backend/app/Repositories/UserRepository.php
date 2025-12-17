<?php

namespace App\Repositories;

use App\Models\User;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;

class UserRepository
{
    public function findById(int $id): ?User
    {
        return User::find($id);
    }

    public function findByEmail(string $email): ?User
    {
        return User::where('email', $email)->first();
    }

    public function findByTelegramId(string $telegramId): ?User
    {
        return User::where('telegram_id', $telegramId)->first();
    }

    public function create(string $name, string $email, string $password): User
    {
        $user = User::create([
            'name' => $name,
            'email' => $email,
            'password' => Hash::make($password),
        ]);

        $user->assignRole('пользователь');

        return $user;
    }

    public function createFromTelegram(array $telegramData, ?int $tenantId = null): User
    {
        $telegramId = (string) $telegramData['id'];

        $name = $this->generateNameFromTelegramData($telegramData);

        $user = User::create([
            'name' => $name,
            'email' => 'telegram_' . $telegramId . '@telegram.local',
            'password' => Hash::make(Str::random(32)),
            'telegram_id' => $telegramId,
            'telegram_data' => $telegramData,
            'tenant_id' => $tenantId,
        ]);

        $user->assignRole('пользователь');

        return $user;
    }

    public function checkPassword(User $user, string $password): bool
    {
        return Hash::check($password, $user->password);
    }

    public function createToken(User $user, string $name = 'auth_token'): string
    {
        return $user->createToken($name)->plainTextToken;
    }

    public function revokeCurrentToken(User $user): void
    {
        $user->currentAccessToken()->delete();
    }

    private function generateNameFromTelegramData(array $telegramData): string
    {
        $name = '';

        if (isset($telegramData['first_name'])) {
            $name = $telegramData['first_name'];
        }

        if (isset($telegramData['last_name'])) {
            $name .= ' ' . $telegramData['last_name'];
        }

        if (!$name && isset($telegramData['username'])) {
            $name = $telegramData['username'];
        }

        if (!$name) {
            $name = 'Пользователь ' . $telegramData['id'];
        }

        return trim($name);
    }
}