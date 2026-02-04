<x-filament-widgets::widget>
    <x-filament::section>
        <x-slot name="heading">
            Общие настройки LLM
        </x-slot>

        <form wire:submit="save" class="flex flex-col gap-4">
            {{ $this->form }}

            <div class="flex justify-end" style="margin-top: 1rem;">
                <x-filament::button type="submit">
                    Сохранить
                </x-filament::button>
            </div>
        </form>
    </x-filament::section>
</x-filament-widgets::widget>
