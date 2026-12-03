import {
  ChangeDetectionStrategy,
  Component,
  computed,
  inject,
  output,
  resource,
} from '@angular/core';
import { RouterLink } from '@angular/router';

import { ApiClient } from '../../core/api/api-client';
import type { UpcomingOccasion } from '../../core/api/api-types';
import { Icon } from '../../core/ui/icon';
import { ChatsStore } from '../chats/chats.store';

/** Days before the order-by date when a reminder turns urgent. */
const URGENT_DAYS = 2;
/** Matches the server's ordinary shipping estimate. */
const SHIPPING_DAYS = 7;

/**
 * Occasions in the next two months from the user's chats, with the last day to order
 * in time. Hidden when there are none. Reloads whenever a chat's date changes.
 */
@Component({
  selector: 'app-upcoming-occasions',
  imports: [RouterLink, Icon],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (items().length) {
      <section class="pb-3" aria-labelledby="upcoming-heading">
        <h2
          id="upcoming-heading"
          class="px-2 pt-2 pb-2 text-xs font-semibold tracking-wide text-ink-muted uppercase"
        >
          Coming up
        </h2>
        <ul class="space-y-0.5">
          @for (item of items(); track item.chat_id) {
            <li>
              <a
                [routerLink]="['/chats', item.chat_id]"
                class="flex min-h-11 items-start gap-3 rounded-lg px-2 py-2 text-sm hover:bg-surface-muted"
                (click)="navigated.emit()"
              >
                <app-icon name="calendar" [size]="18" class="mt-0.5 text-ink-muted" />
                <span class="min-w-0 flex-1">
                  <span class="block truncate">{{ item.title }}</span>
                  <span
                    class="block text-xs"
                    [class.text-ink-muted]="!isUrgent(item)"
                    [class.text-danger]="isUrgent(item)"
                    [class.font-medium]="isUrgent(item)"
                  >
                    {{ whenLabel(item) }} · {{ orderLabel(item) }}
                  </span>
                </span>
              </a>
            </li>
          }
        </ul>
      </section>
    }
  `,
})
export class UpcomingOccasions {
  readonly navigated = output();

  private readonly api = inject(ApiClient);
  private readonly store = inject(ChatsStore);

  // A chat's occasion date changes as the user talks to the assistant, which updates
  // the chat in the store; this key changes with it and reloads the list.
  private readonly datesKey = computed(() =>
    this.store.isLoaded()
      ? this.store
          .chats()
          .map((chat) => `${chat.id}:${chat.occasion_date ?? ''}:${chat.title}`)
          .join('|')
      : undefined,
  );

  private readonly upcoming = resource({
    params: () => this.datesKey(),
    loader: () => this.api.get('/api/v1/reminders/upcoming', {}),
  });

  // A failed load only hides the section: reminders are a helper, not the main view.
  protected readonly items = computed(() =>
    this.upcoming.hasValue() ? this.upcoming.value().items : [],
  );

  protected isUrgent(item: UpcomingOccasion): boolean {
    return daysBetween(today(), item.order_by) <= URGENT_DAYS;
  }

  protected whenLabel(item: UpcomingOccasion): string {
    if (item.days_until === 0) return 'Today';
    if (item.days_until === 1) return 'Tomorrow';
    return `In ${item.days_until} days`;
  }

  protected orderLabel(item: UpcomingOccasion): string {
    const days = daysBetween(today(), item.order_by);
    if (days <= 0)
      return item.days_until < SHIPPING_DAYS ? 'Order today, it may arrive late' : 'Order today';
    if (days === 1) return 'Order by tomorrow';
    return `Order by ${shortDate(item.order_by)}`;
  }
}

function today(): string {
  const now = new Date();
  return toIso(now.getFullYear(), now.getMonth() + 1, now.getDate());
}

function toIso(year: number, month: number, day: number): string {
  return `${year}-${String(month).padStart(2, '0')}-${String(day).padStart(2, '0')}`;
}

function parse(value: string): number {
  const [year, month, day] = value.split('-').map(Number);
  return Date.UTC(year ?? 0, (month ?? 1) - 1, day ?? 1);
}

function daysBetween(from: string, to: string): number {
  return Math.round((parse(to) - parse(from)) / 86_400_000);
}

function shortDate(value: string): string {
  return new Date(parse(value)).toLocaleDateString(undefined, {
    weekday: 'short',
    month: 'short',
    day: 'numeric',
    timeZone: 'UTC',
  });
}
