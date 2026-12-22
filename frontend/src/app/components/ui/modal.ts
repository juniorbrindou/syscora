import { Component, Input, Output, EventEmitter } from '@angular/core';

@Component({
  selector: 'app-ui-modal',
  standalone: true,
  template: `
    @if (show) {
      <div class="modal-backdrop" (click)="onBackdropClick()">
        <div class="modal" (click)="$event.stopPropagation()">
          <div class="modal-header">
            <h2>{{ title }}</h2>
            <button class="modal-close" (click)="close.emit()" aria-label="Fermer">
              <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="18" x2="6" y1="6" y2="18"/><line x1="6" x2="18" y1="6" y2="18"/></svg>
            </button>
          </div>
          <div class="modal-content">
            <ng-content></ng-content>
          </div>
        </div>
      </div>
    }
  `,
  styles: [`
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(15, 23, 42, 0.5);
      backdrop-filter: blur(4px);
      -webkit-backdrop-filter: blur(4px);
      display: flex;
      align-items: center;
      justify-content: center;
      z-index: 100;
      padding: 16px;
      animation: fadeIn 0.18s ease-out;
    }

    .modal {
      background: var(--bg-card);
      border-radius: 4px;
      width: 100%;
      max-width: 480px;
      max-height: calc(100dvh - 32px);
      box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1), 0 10px 10px -5px rgba(0, 0, 0, 0.04);
      animation: slideDown 0.22s cubic-bezier(0.16, 1, 0.3, 1);
      border: 1px solid rgba(229, 231, 235, 0.8);
      overflow: hidden;
      display: flex;
      flex-direction: column;
    }

    .modal-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 20px 24px 16px;
      border-bottom: 1px solid var(--border-light);
    }

    .modal-header h2 {
      font-size: 16px;
      font-weight: 700;
      color: var(--text-primary);
    }

    .modal-close {
      display: flex;
      align-items: center;
      justify-content: center;
      width: 32px;
      height: 32px;
      border: none;
      background: transparent;
      border-radius: 4px;
      color: var(--text-tertiary);
      cursor: pointer;
      transition: background-color 0.12s, color 0.12s;
    }

    .modal-close:hover {
      background-color: var(--border-light);
      color: var(--text-primary);
    }

    .modal-content {
      padding: 20px 24px 24px;
      overflow-y: auto;
    }

    @keyframes fadeIn {
      from { opacity: 0; }
      to { opacity: 1; }
    }

    @keyframes slideDown {
      from { transform: translateY(-12px); opacity: 0; }
      to { transform: translateY(0); opacity: 1; }
    }

    @media (max-width: 560px) {
      .modal-backdrop {
        align-items: flex-start;
        padding: 10px;
        overflow-y: auto;
      }

      .modal {
        max-width: none;
        max-height: none;
      }

      .modal-header {
        padding: 16px 16px 12px;
      }

      .modal-content {
        padding: 16px;
      }
    }
  `]
})
export class UiModalComponent {
  @Input({ required: true }) show = false;
  @Input({ required: true }) title = '';
  @Input() closeOnBackdrop = true;
  @Output() close = new EventEmitter<void>();

  onBackdropClick(): void {
    if (this.closeOnBackdrop) {
      this.close.emit();
    }
  }
}
