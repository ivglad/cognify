<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Demo-доступ к Docwise</title>
</head>
@php
    $months = ['января','февраля','марта','апреля','мая','июня','июля','августа','сентября','октября','ноября','декабря'];
    $dt = \Carbon\Carbon::parse($expiresAt)->setTimezone(config('app.timezone'));
    $formattedDate = $dt->day . ' ' . $months[$dt->month - 1] . ' ' . $dt->year . ' г.';
@endphp
<body style="font-family: Arial, sans-serif; background: #f4f5f7; margin: 0; padding: 24px; color: #1f2937;">
<table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="max-width: 620px; margin: 0 auto; background: #ffffff; border-radius: 12px; overflow: hidden;">
    <tr>
        <td style="padding: 24px; background: #1389FF; color: #ffffff;">
            <h1 style="margin: 0; font-size: 24px;">Ваш demo-доступ готов</h1>
        </td>
    </tr>
    <tr>
        <td style="padding: 24px;">
            <p style="margin-top: 0;">Здравствуйте, {{ $recipientName }}!</p>
            <p>Для компании <strong>{{ $companyName }}</strong> создан demo-доступ к системе Docwise.</p>

            <h2 style="font-size: 18px; margin-bottom: 8px;">Данные для входа</h2>
            <p style="margin: 4px 0;"><strong>Email:</strong> {{ $email }}</p>
            <p style="margin: 4px 0;"><strong>Временный пароль:</strong> {{ $temporaryPassword }}</p>
            <p style="margin: 4px 0;"><strong>Доступ действует до:</strong> {{ $formattedDate }}</p>

            <h2 style="font-size: 18px; margin-bottom: 8px;">Ссылки</h2>
            <p style="margin: 8px 0;"><a href="{{ $frontendUrl }}" style="color: #1389FF;">Открыть пользовательский интерфейс</a></p>
            <p style="margin: 8px 0;"><a href="{{ $adminUrl }}" style="color: #1389FF;">Открыть admin-интерфейс</a></p>

        </td>
    </tr>
</table>
</body>
</html>
