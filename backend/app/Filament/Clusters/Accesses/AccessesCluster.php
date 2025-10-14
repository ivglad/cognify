<?php

namespace App\Filament\Clusters\Accesses;

use BackedEnum;
use Filament\Clusters\Cluster;
use Filament\Support\Icons\Heroicon;

class AccessesCluster extends Cluster
{
    protected static string|BackedEnum|null $navigationIcon = Heroicon::OutlinedShieldCheck;

    protected static ?string $recordTitleAttribute = 'Доступы';
    protected static ?string $navigationLabel = 'Доступы';
    protected static ?string $modelLabel = 'Доступы';
    protected static ?string $pluralModelLabel = 'Доступы';
    protected static ?string $pluralLabel = 'Доступы';
    protected static ?string $clusterTitle = 'Доступы';
    protected static ?string $clusterBreadcrumb = 'Доступы';

    protected static ?int $navigationSort = 3;
}
