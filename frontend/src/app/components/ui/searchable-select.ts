import {
  Component, Input, Output, EventEmitter, OnChanges, SimpleChanges,
  HostListener, ElementRef, inject, forwardRef, signal, computed,
} from '@angular/core';
import { ControlValueAccessor, NG_VALUE_ACCESSOR, FormsModule } from '@angular/forms';

export interface SelectOption {
  value: string | number;
  label: string;
  /** Texte secondaire (ex: type, code…) */
  sub?: string;
}

type DropdownPlacement = 'auto' | 'top' | 'bottom';

interface DropdownPosition {
  top?: string;
  bottom?: string;
  left: string;
  width: string;
  minWidth: string;
}

@Component({
  selector: 'app-searchable-select',
  standalone: true,
  imports: [FormsModule],
  providers: [
    {
      provide: NG_VALUE_ACCESSOR,
      useExisting: forwardRef(() => SearchableSelectComponent),
      multi: true,
    },
  ],
  template: `
    <div class="ss-wrapper" [class.ss-open]="open()" [class.ss-disabled]="disabled">

      <!-- ── Déclencheur ──────────────────────────────────────── -->
      <button
        type="button"
        class="ss-trigger"
        (click)="toggle()"
        [disabled]="disabled"
        [attr.aria-expanded]="open()">
        <span class="ss-trigger-label" [class.ss-placeholder]="!selectedLabel()">
          {{ selectedLabel() || placeholder }}
        </span>
        <svg class="ss-chevron" [class.ss-chevron-up]="open()"
             xmlns="http://www.w3.org/2000/svg" width="14" height="14"
             viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"
             stroke-linecap="round" stroke-linejoin="round">
          <polyline points="6 9 12 15 18 9"/>
        </svg>
      </button>

      <!-- ── Dropdown (fixed pour échapper aux overflow parents) ── -->
      @if (open()) {
        <div
          class="ss-dropdown"
          [class.ss-dropdown--up]="dropUp()"
          role="listbox"
          [style.top]="dropdownStyle()?.top ?? null"
          [style.bottom]="dropdownStyle()?.bottom ?? null"
          [style.left]="dropdownStyle()?.left ?? null"
          [style.width]="dropdownStyle()?.width ?? null"
          [style.minWidth]="dropdownStyle()?.minWidth ?? null"
          (click)="$event.stopPropagation()">

          <!-- Champ de recherche -->
          <div class="ss-search-wrapper">
            <svg class="ss-search-icon" xmlns="http://www.w3.org/2000/svg" width="13" height="13"
                 viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"
                 stroke-linecap="round" stroke-linejoin="round">
              <circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>
            </svg>
            <input
              class="ss-search"
              type="text"
              [ngModel]="query()"
              (ngModelChange)="setQuery($event)"
              [placeholder]="searchPlaceholder"
              autocomplete="off"
              (keydown)="onKeydown($event)" />
            @if (query()) {
              <button class="ss-clear-query" type="button" (click)="setQuery('')">✕</button>
            }
          </div>

          <!-- Option vide/reset -->
          @if (allowClear) {
            <div class="ss-option ss-option-clear"
                 [class.ss-active]="highlighted() === -1"
                 role="option"
                 (click)="select(null)">
              {{ clearLabel }}
            </div>
          }

          <!-- Liste filtrée -->
          @if (filtered().length === 0) {
            <div class="ss-empty">Aucun résultat pour « {{ query() }} »</div>
          } @else {
            @for (opt of filtered(); track opt.value; let i = $index) {
              <div
                class="ss-option"
                role="option"
                [class.ss-selected]="opt.value == currentValue()"
                [class.ss-active]="highlighted() === i"
                (click)="select(opt)"
                (mouseenter)="highlighted.set(i)">
                <span class="ss-opt-label">{{ opt.label }}</span>
                @if (opt.sub) {
                  <span class="ss-opt-sub">{{ opt.sub }}</span>
                }
              </div>
            }
          }
        </div>
      }
    </div>
  `,
  styles: [`
    /* ── Wrapper ────────────────────────────────────────────────── */
    .ss-wrapper {
      position: relative;
      width: 100%;
      font-size: 0.875rem;
      font-family: inherit;
    }

    /* ── Trigger ────────────────────────────────────────────────── */
    .ss-trigger {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 0.5rem;
      width: 100%;
      padding: 0.5rem 0.75rem;
      background: var(--bg-card);
      border: 1px solid var(--border-color);
      border-radius: 4px;
      cursor: pointer;
      text-align: left;
      font-size: inherit;
      font-family: inherit;
      color: var(--text-primary);
      transition: border-color .15s, box-shadow .15s;
      min-height: 38px;
    }
    .ss-trigger:hover:not(:disabled) { border-color: var(--text-tertiary); }
    .ss-open .ss-trigger {
      border-color: var(--primary);
      box-shadow: 0 0 0 3px color-mix(in srgb, var(--primary) 15%, transparent);
    }
    .ss-trigger:disabled { opacity: .55; cursor: not-allowed; background: var(--bg-hover); }
    .ss-disabled .ss-trigger { opacity: .55; cursor: not-allowed; }

    .ss-trigger-label { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .ss-placeholder { color: var(--text-tertiary); }

    .ss-chevron { flex-shrink: 0; color: var(--text-secondary); transition: transform .18s; }
    .ss-chevron-up { transform: rotate(180deg); }

    /* ── Dropdown ────────────────────────────────────────────────── */
    .ss-dropdown {
      position: fixed;
      z-index: 1200;
      background: var(--bg-card);
      border: 1px solid var(--border-light);
      border-radius: 4px;
      box-shadow: 0 8px 24px rgba(0,0,0,.12), 0 2px 6px rgba(0,0,0,.06);
      max-height: min(300px, calc(100vh - 16px));
      display: flex;
      flex-direction: column;
      overflow: hidden;
      animation: ssSlideDown .14s cubic-bezier(.16,1,.3,1);
    }
    .ss-dropdown--up {
      animation: ssSlideUp .14s cubic-bezier(.16,1,.3,1);
    }
    @keyframes ssSlideDown {
      from { opacity: 0; transform: translateY(-6px); }
      to   { opacity: 1; transform: translateY(0); }
    }
    @keyframes ssSlideUp {
      from { opacity: 0; transform: translateY(6px); }
      to   { opacity: 1; transform: translateY(0); }
    }

    /* ── Recherche ───────────────────────────────────────────────── */
    .ss-search-wrapper {
      display: flex;
      align-items: center;
      gap: 0.4rem;
      padding: 0.5rem 0.6rem;
      border-bottom: 1px solid var(--neutral-bg);
      background: #fafafa;
      flex-shrink: 0;
    }
    .ss-search-icon { color: var(--text-tertiary); flex-shrink: 0; }
    .ss-search {
      flex: 1;
      border: none;
      outline: none;
      background: transparent;
      font-size: 0.82rem;
      color: var(--text-primary);
      font-family: inherit;
    }
    .ss-search::placeholder { color: var(--text-tertiary); }
    .ss-clear-query {
      background: none; border: none; cursor: pointer; color: var(--text-tertiary);
      font-size: 0.75rem; padding: 0.1rem; line-height: 1;
      display: flex; align-items: center;
    }
    .ss-clear-query:hover { color: var(--text-primary); }

    /* ── Liste ───────────────────────────────────────────────────── */
    .ss-option {
      display: flex;
      flex-direction: column;
      gap: 1px;
      padding: 0.55rem 0.75rem;
      cursor: pointer;
      transition: background .1s;
      overflow: hidden;
      flex-shrink: 0;
    }

    /* Zone scrollable : tout sauf la barre de recherche */
    .ss-dropdown { overflow-y: auto; }
    .ss-search-wrapper { position: sticky; top: 0; }

    .ss-option:hover, .ss-option.ss-active { background: var(--primary-bg); }
    .ss-option.ss-selected { background: var(--primary-bg); }
    .ss-option.ss-selected .ss-opt-label { color: var(--primary); font-weight: 600; }
    .ss-option-clear .ss-opt-label { color: var(--text-tertiary); font-style: italic; }

    .ss-opt-label { color: var(--text-primary); font-size: 0.875rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .ss-opt-sub   { color: var(--text-tertiary); font-size: 0.72rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

    .ss-empty {
      padding: 1.25rem 0.75rem;
      text-align: center;
      color: var(--text-tertiary);
      font-size: 0.82rem;
      font-style: italic;
    }
  `],
})
export class SearchableSelectComponent implements ControlValueAccessor, OnChanges {

  @Input({ required: true }) options: SelectOption[] = [];
  @Input() placeholder      = '— Sélectionner —';
  @Input() searchPlaceholder = 'Rechercher…';
  @Input() allowClear = true;
  @Input() clearLabel = '— Aucun —';
  @Input() disabled   = false;
  @Input() dropdownPlacement: DropdownPlacement = 'auto';

  @Output() valueChange = new EventEmitter<string | number | null>();

  // ── Signals internes ──────────────────────────────────────────
  open        = signal(false);
  highlighted = signal<number>(-1);
  dropUp      = signal(false);
  dropdownStyle = signal<DropdownPosition | null>(null);

  /** Requête de recherche (signal pour que filtered() soit réactif) */
  query = signal('');

  /** Valeur sélectionnée (signal pour que selectedLabel() soit réactif) */
  currentValue = signal<string | number | null>(null);

  /** Options sous forme de signal (mis à jour via ngOnChanges) */
  private optsSig = signal<SelectOption[]>([]);

  private static readonly DROPDOWN_MAX_HEIGHT = 300;

  // ── Computeds réactifs ────────────────────────────────────────
  filtered = computed(() => {
    const q = this.query().trim().toLowerCase();
    const opts = this.optsSig();
    if (!q) return opts;
    return opts.filter(o =>
      o.label.toLowerCase().includes(q) ||
      (o.sub ?? '').toLowerCase().includes(q)
    );
  });

  selectedLabel = computed(() => {
    const v = this.currentValue();
    if (v === null || v === undefined || v === '') return '';
    // == comparaison souple (number vs string coercé)
    return this.optsSig().find(o => o.value == v)?.label ?? '';
  });

  // ── ControlValueAccessor ──────────────────────────────────────
  private onChange: (v: string | number | null) => void = () => {};
  private onTouched: () => void = () => {};

  writeValue(v: string | number | null): void {
    this.currentValue.set(v ?? null);
  }
  registerOnChange(fn: (v: string | number | null) => void): void { this.onChange = fn; }
  registerOnTouched(fn: () => void): void { this.onTouched = fn; }
  setDisabledState(d: boolean): void { this.disabled = d; }

  // ── Fermeture au clic extérieur ───────────────────────────────
  private elRef = inject(ElementRef);

  @HostListener('document:click', ['$event'])
  onDocumentClick(e: MouseEvent): void {
    if (!this.elRef.nativeElement.contains(e.target)) {
      this.closeDropdown();
    }
  }

  @HostListener('window:scroll')
  @HostListener('window:resize')
  onViewportChange(): void {
    if (this.open()) {
      this.updateDropdownPosition();
    }
  }

  // ── Keyboard ──────────────────────────────────────────────────
  onKeydown(e: KeyboardEvent): void {
    const list = this.filtered();
    switch (e.key) {
      case 'ArrowDown':
        e.preventDefault();
        this.highlighted.update(h => Math.min(h + 1, list.length - 1));
        break;
      case 'ArrowUp':
        e.preventDefault();
        this.highlighted.update(h => Math.max(h - 1, this.allowClear ? -1 : 0));
        break;
      case 'Enter':
        e.preventDefault();
        if (this.highlighted() === -1 && this.allowClear) {
          this.select(null);
        } else if (list[this.highlighted()]) {
          this.select(list[this.highlighted()]);
        }
        break;
      case 'Escape':
        this.closeDropdown();
        break;
    }
  }

  // ── Actions ───────────────────────────────────────────────────
  toggle(): void {
    if (this.disabled) return;
    this.open() ? this.closeDropdown() : this.openDropdown();
  }

  openDropdown(): void {
    this.query.set('');
    this.highlighted.set(-1);
    this.open.set(true);
    setTimeout(() => {
      this.updateDropdownPosition();
      const el = this.elRef.nativeElement.querySelector('.ss-search') as HTMLInputElement;
      el?.focus();
    }, 0);
  }

  closeDropdown(): void {
    this.open.set(false);
    this.dropdownStyle.set(null);
    this.onTouched();
  }

  select(opt: SelectOption | null): void {
    const newVal = opt?.value ?? null;
    this.currentValue.set(newVal);
    this.onChange(newVal);
    this.valueChange.emit(newVal);
    this.closeDropdown();
  }

  setQuery(q: string): void {
    this.query.set(q);
    this.highlighted.set(0);
  }

  private updateDropdownPosition(): void {
    const trigger = this.elRef.nativeElement.querySelector('.ss-trigger') as HTMLElement | null;
    if (!trigger) return;

    const rect = trigger.getBoundingClientRect();
    const gap = 4;
    const viewportH = window.innerHeight;
    const spaceBelow = viewportH - rect.bottom - gap;
    const spaceAbove = rect.top - gap;
    const width = Math.max(rect.width, 180);

    let openUp = false;
    if (this.dropdownPlacement === 'top') {
      openUp = true;
    } else if (this.dropdownPlacement === 'bottom') {
      openUp = false;
    } else {
      openUp = spaceBelow < 180 && spaceAbove > spaceBelow;
    }

    this.dropUp.set(openUp);
    this.dropdownStyle.set(
      openUp
        ? {
            bottom: `${viewportH - rect.top + gap}px`,
            left: `${rect.left}px`,
            width: `${width}px`,
            minWidth: `${width}px`,
          }
        : {
            top: `${rect.bottom + gap}px`,
            left: `${rect.left}px`,
            width: `${width}px`,
            minWidth: `${width}px`,
          }
    );
  }

  // ── Sync options -> signal ────────────────────────────────────
  ngOnChanges(changes: SimpleChanges): void {
    if (changes['options']) {
      this.optsSig.set(this.options ?? []);
    }
  }
}
