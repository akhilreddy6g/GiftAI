import { ChangeDetectionStrategy, Component, inject, input, signal } from '@angular/core';

import type { CardTone, RecommendationRead } from '../../core/api/api-types';
import { Icon } from '../../core/ui/icon';
import { Conversation } from './conversation';

const TONES: { value: CardTone; label: string }[] = [
  { value: 'warm', label: 'Warm' },
  { value: 'funny', label: 'Funny' },
  { value: 'heartfelt', label: 'Heartfelt' },
  { value: 'formal', label: 'Formal' },
];

let nextId = 0;

/** Drafts a short note for the gift card in a chosen tone; the user can edit and copy it. */
@Component({
  selector: 'app-card-note',
  imports: [Icon],
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { class: 'block' },
  template: `
    <div class="mt-3 rounded-lg bg-surface-muted p-3 text-sm">
      <fieldset>
        <legend class="font-medium">Write a note for the card</legend>
        <div class="mt-2 flex flex-wrap gap-1.5">
          @for (option of tones; track option.value) {
            <label
              class="inline-flex min-h-11 cursor-pointer items-center rounded-full border border-line-strong bg-surface px-3.5 text-sm has-checked:border-accent has-checked:bg-accent-soft has-checked:font-medium has-checked:text-accent-text has-focus-visible:outline-2 has-focus-visible:outline-accent"
            >
              <input
                type="radio"
                class="sr-only"
                [name]="id + '-tone'"
                [value]="option.value"
                [checked]="tone() === option.value"
                (change)="tone.set(option.value)"
              />
              {{ option.label }}
            </label>
          }
        </div>
      </fieldset>

      @if (text() !== null) {
        <label class="sr-only" [for]="id + '-text'">Card note</label>
        <textarea
          class="field-input mt-3 min-h-28 resize-y"
          [id]="id + '-text'"
          [value]="text()"
          (input)="edit($event)"
        ></textarea>
      }

      <div class="mt-3 flex flex-wrap items-center gap-2">
        <button type="button" class="btn btn-primary" [disabled]="writing()" (click)="write()">
          {{ writing() ? 'Writing…' : text() === null ? 'Write note' : 'Try another' }}
        </button>
        @if (text()) {
          <button type="button" class="btn btn-secondary" (click)="copy()">
            <app-icon [name]="copied() ? 'check' : 'copy'" [size]="18" />
            {{ copied() ? 'Copied' : 'Copy' }}
          </button>
        }
      </div>
      <p class="sr-only" aria-live="polite">{{ status() }}</p>
      @if (error(); as message) {
        <p class="field-error" role="alert">{{ message }}</p>
      }
    </div>
  `,
})
export class CardNote {
  readonly pick = input.required<RecommendationRead>();

  private readonly conversation = inject(Conversation);

  protected readonly id = `note-${nextId++}`;
  protected readonly tones = TONES;
  protected readonly tone = signal<CardTone>('warm');
  protected readonly text = signal<string | null>(null);
  protected readonly writing = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly copied = signal(false);
  protected readonly status = signal('');

  protected async write(): Promise<void> {
    this.writing.set(true);
    this.error.set(null);
    this.copied.set(false);
    const result = await this.conversation.writeCardNote(this.pick(), this.tone());
    this.writing.set(false);
    if (result.ok) {
      this.text.set(result.text);
      this.status.set('Note written. You can edit it below.');
    } else {
      this.error.set(result.error.message);
    }
  }

  protected edit(event: Event): void {
    this.text.set((event.target as HTMLTextAreaElement).value);
    this.copied.set(false);
  }

  protected async copy(): Promise<void> {
    try {
      await navigator.clipboard.writeText(this.text() ?? '');
      this.copied.set(true);
      this.status.set('Copied to the clipboard.');
    } catch {
      this.error.set("Couldn't copy. Select the text and copy it yourself.");
    }
  }
}
