import { HttpClient } from '@angular/common/http';
import { Component, inject, input, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

interface Player {
  id: number;
  name: string;
  edition: number;
  position: string;
  overall: number;
}

interface Factor {
  feature: string;
  contribution: number;
}

interface Forecast {
  next_edition: number;
  prediction: 'No record' | 'Fall' | 'Similar' | 'Rise';
  threshold: number;
  record_probability: number;
  probabilities: Record<string, number>;
  explanation: { baseline: number; most: Factor[]; supporting: Factor[]; opposing: Factor[]; least: Factor[] };
  scenarios: { feature: string; from: number; to: number; rise_probability_change: number }[];
}

@Component({
  selector: 'app-forecast',
  imports: [FormsModule],
  templateUrl: './forecast.html',
  styleUrl: './app.css',
})
export class ForecastPanel {
  readonly staticDemo = input.required<boolean>();
  protected readonly players = signal<Player[]>([]);
  protected readonly selected = signal<Player | null>(null);
  protected readonly result = signal<Forecast | null>(null);
  protected readonly busy = signal(false);
  protected readonly error = signal('');
  protected readonly searched = signal(false);
  protected query = '';
  protected edition = '22';
  protected readonly editions = Array.from({ length: 8 }, (_, index) => String(22 - index));
  private readonly http = inject(HttpClient);

  protected search(examples = false): void {
    if (this.busy()) return;
    this.busy.set(true);
    this.error.set('');
    this.players.set([]);
    this.searched.set(false);
    this.selected.set(null);
    this.result.set(null);
    this.http.get<Player[]>('/api/forecast/players', {
      params: { q: examples ? '' : this.query.trim(), edition: examples ? '22' : this.edition },
    }).subscribe({
      next: players => {
        this.players.set(players);
        this.searched.set(true);
        this.busy.set(false);
      },
      error: error => this.fail(error),
    });
  }

  protected predict(player: Player): void {
    if (this.busy()) return;
    this.busy.set(true);
    this.error.set('');
    this.result.set(null);
    this.selected.set(player);
    this.http.get<Forecast>(`/api/forecast/players/${player.id}/${player.edition}`).subscribe({
      next: result => {
        this.result.set(result);
        this.busy.set(false);
      },
      error: error => this.fail(error),
    });
  }

  protected label(feature: string): string {
    return feature.replaceAll('_', ' ');
  }

  protected percent(value: number): string {
    return (100 * value).toFixed(1) + '%';
  }

  protected points(value: number): string {
    return (value > 0 ? '+' : '') + (value * 100).toFixed(3) + ' pp';
  }

  private fail(error: { error?: { error?: string } }): void {
    this.error.set(error.error?.error ?? 'The Flask API could not return a forecast.');
    this.busy.set(false);
  }
}
