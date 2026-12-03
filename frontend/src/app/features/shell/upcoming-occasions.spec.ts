import { computed, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { ApiClient } from '../../core/api/api-client';
import type { ChatRead, UpcomingOccasion } from '../../core/api/api-types';
import { chat } from '../../../testing/api-fixtures';
import { ChatsStore } from '../chats/chats.store';
import { UpcomingOccasions } from './upcoming-occasions';

function inDays(days: number): string {
  const date = new Date();
  date.setDate(date.getDate() + days);
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

function occasion(fields: Partial<UpcomingOccasion>): UpcomingOccasion {
  return {
    chat_id: 'chat-1',
    title: 'Priya, birthday',
    occasion: 'birthday',
    occasion_date: inDays(20),
    order_by: inDays(13),
    days_until: 20,
    ...fields,
  };
}

const settle = () => new Promise((resolve) => setTimeout(resolve));

describe('UpcomingOccasions', () => {
  async function setup(items: UpcomingOccasion[]) {
    const chats = signal<ChatRead[]>([chat()]);
    const get = vi.fn().mockResolvedValue({ items });
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        { provide: ApiClient, useValue: { get } },
        { provide: ChatsStore, useValue: { chats, isLoaded: computed(() => true) } },
      ],
    });
    const fixture = TestBed.createComponent(UpcomingOccasions);
    fixture.detectChanges();
    await settle();
    fixture.detectChanges();
    const element: HTMLElement = fixture.nativeElement;
    return { fixture, element, chats, get };
  }

  it('lists occasions with the day to order by', async () => {
    const { element, get } = await setup([
      occasion({ chat_id: 'soon', title: 'Mom, anniversary', days_until: 3, order_by: inDays(0) }),
      occasion({}),
    ]);

    expect(get).toHaveBeenCalledWith('/api/v1/reminders/upcoming', {});
    const rows = [...element.querySelectorAll('li')].map((li) => li.textContent?.trim());
    expect(element.textContent).toContain('Coming up');
    expect(rows[0]).toContain('Mom, anniversary');
    expect(rows[0]).toContain('In 3 days · Order today, it may arrive late');
    expect(rows[1]).toContain('In 20 days · Order by');
    expect(element.querySelector('a')?.getAttribute('href')).toBe('/chats/soon');
  });

  it('is hidden when nothing is coming up', async () => {
    const { element } = await setup([]);
    expect(element.textContent?.trim()).toBe('');
  });

  it('reloads when a chat changes', async () => {
    const { fixture, chats, get } = await setup([]);

    chats.set([{ ...chat(), occasion_date: inDays(5) }]);
    fixture.detectChanges();
    await settle();

    expect(get).toHaveBeenCalledTimes(2);
  });
});
