import { HttpTestingController } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { API, errorBody, pick } from '../../../testing/api-fixtures';
import { FakeAuth } from '../../../testing/fake-auth';
import { provideTestApp } from '../../../testing/providers';
import { CardNote } from './card-note';
import { Conversation } from './conversation';

const settle = () => new Promise((resolve) => setTimeout(resolve));

describe('CardNote', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    const auth = new FakeAuth();
    auth.signIn();
    TestBed.configureTestingModule({ providers: [...provideTestApp(auth), Conversation] });
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  function render() {
    const fixture = TestBed.createComponent(CardNote);
    fixture.componentRef.setInput('pick', pick());
    fixture.detectChanges();
    const element: HTMLElement = fixture.nativeElement;
    const button = (text: string) =>
      [...element.querySelectorAll('button')].find((b) => b.textContent?.includes(text));
    const chooseTone = (label: string) => {
      const radio = [...element.querySelectorAll('label')]
        .find((l) => l.textContent?.includes(label))!
        .querySelector('input')!;
      radio.checked = true;
      radio.dispatchEvent(new Event('change'));
      fixture.detectChanges();
    };
    return { fixture, element, button, chooseTone };
  }

  it('writes a note in the chosen tone, which can be edited and copied', async () => {
    const { fixture, element, button, chooseTone } = render();
    expect(element.querySelector('textarea')).toBeNull();

    chooseTone('Funny');
    button('Write note')!.click();
    fixture.detectChanges();
    expect(button('Writing…')!.disabled).toBe(true);
    await settle();
    const request = http.expectOne(`${API}/api/v1/recommendations/pick-1/card-message`);
    expect(request.request.body).toEqual({ tone: 'funny' });
    request.flush({ text: 'Happy birthday, Priya!' });
    await settle();
    fixture.detectChanges();

    const textarea = element.querySelector('textarea')!;
    expect(textarea.value).toBe('Happy birthday, Priya!');
    textarea.value = 'Happy birthday, Priya! Love, Sam';
    textarea.dispatchEvent(new Event('input'));

    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, 'clipboard', { value: { writeText }, configurable: true });
    button('Copy')!.click();
    await settle();
    fixture.detectChanges();

    expect(writeText).toHaveBeenCalledWith('Happy birthday, Priya! Love, Sam');
    expect(button('Copied')).toBeDefined();
    expect(button('Try another')).toBeDefined();
  });

  it('shows why a note could not be written', async () => {
    const { fixture, element, button } = render();

    button('Write note')!.click();
    await settle();
    http
      .expectOne(`${API}/api/v1/recommendations/pick-1/card-message`)
      .flush(errorBody('rate_limited', "You've used today's 40 assistant replies."), {
        status: 429,
        statusText: 'Too Many Requests',
      });
    await settle();
    fixture.detectChanges();

    expect(element.querySelector('[role=alert]')?.textContent).toContain("today's 40");
    expect(element.querySelector('textarea')).toBeNull();
  });
});
