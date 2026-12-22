import { Component, EventEmitter, Input, Output } from '@angular/core';
import { EntitePieceJointe } from '../../models';
import { PiecesJointesComponent } from './pieces-jointes';

@Component({
  selector: 'app-pieces-jointes-modal',
  standalone: true,
  imports: [PiecesJointesComponent],
  template: `
    <div class="modal-backdrop" (click)="close.emit()"></div>
    <div class="modal">
      <div class="modal-header">
        <h2>Pièces jointes — {{ titre }}</h2>
        <button class="modal-close" (click)="close.emit()">✕</button>
      </div>
      <div class="modal-body">
        <app-pieces-jointes [entiteType]="entiteType" [entiteId]="entiteId" [readonly]="readonly" />
      </div>
    </div>
  `,
  styles: [`
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0,0,0,.45); z-index: 100; }
    .modal { position: fixed; top: 50%; left: 50%; transform: translate(-50%, -50%);
             background: var(--bg-card); border-radius: 4px; box-shadow: 0 20px 60px rgba(0,0,0,.2);
             width: min(560px, 96vw); max-height: 80vh; display: flex; flex-direction: column; z-index: 101; }
    .modal-header { display: flex; justify-content: space-between; align-items: center;
                    padding: 1.25rem 1.5rem; border-bottom: 1px solid var(--neutral-bg); }
    .modal-header h2 { margin: 0; font-size: 1.05rem; font-weight: 700; }
    .modal-close { background: none; border: none; font-size: 1.2rem; cursor: pointer; color: var(--text-tertiary); }
    .modal-body { padding: 1.5rem; overflow-y: auto; flex: 1; }
    @media (max-width: 760px) {
      .modal { top: 8px; left: 8px; right: 8px; bottom: 8px; width: auto; max-height: none; transform: none; }
    }
  `],
})
export class PiecesJointesModalComponent {
  @Input({ required: true }) entiteType!: EntitePieceJointe;
  @Input({ required: true }) entiteId!: number;
  @Input() titre = '';
  @Input() readonly = false;
  @Output() close = new EventEmitter<void>();
}
