<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Выдан demo-доступ — Docwise</title>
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
            <h1 style="margin: 0; font-size: 22px;">Новый demo-доступ выдан</h1>
            <p style="margin: 6px 0 0; font-size: 14px; color: #cce5ff;">Уведомление для менеджера</p>
        </td>
    </tr>
    <tr>
        <td style="padding: 24px;">
            <h2 style="font-size: 16px; margin: 0 0 16px;">Данные клиента</h2>
            <table cellpadding="6" cellspacing="0" width="100%" style="border-collapse: collapse;">
                <tr style="border-bottom: 1px solid #e5e7eb;">
                    <td style="font-weight: bold; width: 40%; color: #6b7280; font-size: 14px;">Имя</td>
                    <td style="font-size: 14px;">{{ $clientName }}</td>
                </tr>
                <tr style="border-bottom: 1px solid #e5e7eb;">
                    <td style="font-weight: bold; color: #6b7280; font-size: 14px;">Email</td>
                    <td style="font-size: 14px;"><a href="mailto:{{ $clientEmail }}" style="color: #1389FF;">{{ $clientEmail }}</a></td>
                </tr>
                <tr style="border-bottom: 1px solid #e5e7eb;">
                    <td style="font-weight: bold; color: #6b7280; font-size: 14px;">Телефон</td>
                    <td style="font-size: 14px;">{{ $clientPhone ?: '—' }}</td>
                </tr>
                <tr style="border-bottom: 1px solid #e5e7eb;">
                    <td style="font-weight: bold; color: #6b7280; font-size: 14px;">Компания</td>
                    <td style="font-size: 14px;">{{ $companyName }}</td>
                </tr>
                <tr style="border-bottom: 1px solid #e5e7eb;">
                    <td style="font-weight: bold; color: #6b7280; font-size: 14px;">Доступ до</td>
                    <td style="font-size: 14px;">{{ $formattedDate }}</td>
                </tr>
                <tr>
                    <td style="font-weight: bold; color: #6b7280; font-size: 14px;">ID заявки</td>
                    <td style="font-size: 14px;">#{{ $requestId }}</td>
                </tr>
            </table>
        </td>
    </tr>
    <tr>
        <td style="padding: 16px 24px; background: #f9fafb; font-size: 12px; color: #9ca3af; text-align: center;">
            Docwise — автоматическое уведомление
        </td>
    </tr>
</table>
</body>
</html>
