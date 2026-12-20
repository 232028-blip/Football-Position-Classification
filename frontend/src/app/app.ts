import { ForecastPanel } from './forecast';
import { CommonModule } from '@angular/common';
import { ChangeDetectorRef, Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { FEATURES } from './feature-schema';
import { PredictionResponse, PredictionService } from './prediction.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, FormsModule, ForecastPanel],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  tool: 'position' | 'forecast' = 'position';
  readonly fields = FEATURES;
  readonly groups = [...new Set(FEATURES.map(field => field.group))];
  readonly staticDemo = window.location.hostname.endsWith('.github.io');
  user = signal('');
  message = signal('');
  history = signal<{route:string; label:string; created:string}[]>([]);
  name = '';
  password = '';
  async account(action: 'login'|'register'|'logout'|'results'): Promise<void> {
    this.message.set('');
    try {
      const response = await fetch('/api/' + action, action === 'results' ? {} : {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify(action === 'logout' ? {} : {name:this.name,password:this.password})
      });
      const data = await response.json();
      if (!response.ok) {
        if (response.status === 401) this.user.set('');
        this.message.set(data.error || 'Request failed');
        return;
      }
      if (action === 'register') {
        this.message.set('Account created. Sign in to start.');
        return;
      }
      this.password = '';
      this.user.set(data.name || '');
      this.history.set(data.items || []);
      if (action === 'logout') {
        this.result = null;
        this.tool = 'position';
        this.name = '';
        this.values = Object.fromEntries(this.fields.map(field => [field.name,null]));
      }
    } catch { this.message.set('Could not reach the PHP service.'); }
  }
  values: Record<string, number | null> = Object.fromEntries(FEATURES.map(field => [field.name, null]));
  loading = false;
  error = '';
  result: PredictionResponse | null = null;
  private readonly changeDetector = inject(ChangeDetectorRef);
  private readonly api = inject(PredictionService);

  fieldsIn(group: string) {
    return this.fields.filter(field => field.group === group);
  }

  loadExample(): void {
    this.error = '';
    this.api.example().subscribe({
      next: sample => {
        this.values = Object.fromEntries(this.fields.map(field => [field.name, sample[field.name] ?? null]));
        this.changeDetector.markForCheck();
      },
      error: () => {
        this.error = 'Example player could not be loaded.';
        this.changeDetector.markForCheck();
      },
    });
  }

  submit(): void {
    this.error = '';
    this.result = null;
    if (this.staticDemo) {
      this.error = 'Static GitHub Pages demonstration: start Angular and Flask locally for predictions.';
      return;
    }
    const payload: Record<string, number | null> = {};
    for (const field of this.fields) {
      const value = this.values[field.name];
      if (value === null || value === undefined) {
        if (!field.required) { payload[field.name] = null; continue; }
        this.error = `Enter a value for ${field.label}.`;
        return;
      }
      if (!Number.isFinite(Number(value))) {
        this.error = `Enter a valid number for ${field.label}.`;
        return;
      }
      const numeric = Number(value);
      if (numeric < field.min || numeric > field.max) {
        this.error = `${field.label} must be between ${field.min} and ${field.max}.`;
        return;
      }
      payload[field.name] = numeric;
    }
    this.loading = true;
    this.api.predict(payload).subscribe({
      next: result => { this.result = result; this.loading = false; this.changeDetector.markForCheck(); },
      error: err => {
        this.error = `API error ${err.status || ''}: ${err.error?.error || err.message || 'Check Flask terminal'}`;
        this.loading = false;
      },
    });
  }
}
