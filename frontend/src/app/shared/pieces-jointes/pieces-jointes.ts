import { Component, DestroyRef, Input, OnInit, inject, signal } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { DatePipe } from '@angular/common';
import { FacturationApiService } from '../../services/api/facturation-api.service';
import { EntitePieceJointe, PieceJointe } from '../../models';
import { getApiErrorMessage } from '../../utils/api-error';

const EXTENSIONS_ACCEPTEES = '.pdf,.png,.jpg,.jpeg,.xlsx,.xls,.csv,.txt';
const TAILLE_MAX_OCTETS = 10 * 1024 * 1024;

@Component({
  selector: 'app-pieces-jointes',
  standalone: true,
  imports: [DatePipe],
  template: `
    <div class="pj-container">
      @if (!readonly) {
        <div class="pj-upload"
             [class.pj-upload--drag]="dragging()"
             (dragover)="onDragOver($event)"
             (dragleave)="dragging.set(false)"
             (drop)="onDrop($event)">
          <input #fileInput type="file" [accept]="extensions" (change)="onFileSelected($event)" hidden />
          <button class="btn btn-secondary" (click)="fileInput.click()" [disabled]="uploading()">
            {{ uploading() ? 'Envoi en cours…' : '📎 Ajouter une pièce jointe' }}
          </button>
          <span class="pj-hint">ou glissez-déposez — PDF, images, Excel, CSV (max 10 Mo)</span>
        </div>
      }

      @if (error()) { <div class="pj-error">{{ error() }}</div> }

      <ul class="pj-list">
        @for (p of pieces(); track p.id) {
          <li class="pj-item">
            <span class="pj-icon">{{ icone(p.mime_type) }}</span>
            <span class="pj-nom" [title]="p.nom_fichier">{{ p.nom_fichier }}</span>
            <span class="pj-meta">{{ tailleLisible(p.taille_octets) }} · {{ p.created_at | date:'dd/MM/yyyy' }}</span>
            <span class="pj-actions">
              <button class="pj-btn" (click)="download(p)" title="Télécharger">⬇️</button>
              @if (!readonly) {
                <button class="pj-btn pj-btn--danger" (click)="remove(p)" title="Supprimer">🗑️</button>
              }
            </span>
          </li>
        } @empty {
          <li class="pj-empty">Aucune pièce jointe</li>
        }
      </ul>
    </div>
  `,
  styles: [`
    .pj-container { display: flex; flex-direction: column; gap: 0.75rem; }
    .pj-upload { display: flex; align-items: center; gap: 0.75rem; flex-wrap: wrap;
                 padding: 0.75rem; border: 2px dashed #d1d5db; border-radius: 8px; transition: border-color .15s, background .15s; }
    .pj-upload--drag { border-color: #A67C3C; background: #F2E8D0; }
    .pj-hint { font-size: 0.75rem; color: #9ca3af; }
    .pj-error { padding: 0.5rem 0.75rem; background: #fee2e2; color: #991b1b; border-radius: 6px; font-size: 0.8rem; }
    .pj-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 0.4rem; }
    .pj-item { display: flex; align-items: center; gap: 0.6rem; padding: 0.5rem 0.75rem;
               background: #f9fafb; border-radius: 6px; font-size: 0.82rem; }
    .pj-icon { font-size: 1rem; }
    .pj-nom { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 500; }
    .pj-meta { color: #6b7280; font-size: 0.72rem; white-space: nowrap; }
    .pj-actions { display: flex; gap: 0.25rem; }
    .pj-btn { background: none; border: none; cursor: pointer; font-size: 0.9rem; padding: 0.2rem;
              border-radius: 4px; }
    .pj-btn:hover { background: #e5e7eb; }
    .pj-btn--danger:hover { background: #fee2e2; }
    .pj-empty { color: #9ca3af; font-size: 0.8rem; text-align: center; padding: 0.75rem; }
    .btn { padding: 0.45rem 0.9rem; border-radius: 6px; border: none; cursor: pointer; font-size: 0.82rem; font-weight: 500; }
    .btn-secondary { background: #f3f4f6; color: #374151; }
    .btn:disabled { opacity: 0.5; cursor: not-allowed; }
  `],
})
export class PiecesJointesComponent implements OnInit {
  @Input({ required: true }) entiteType!: EntitePieceJointe;
  @Input({ required: true }) entiteId!: number;
  @Input() readonly = false;

  private facturationApi = inject(FacturationApiService);
  private destroyRef = inject(DestroyRef);

  pieces = signal<PieceJointe[]>([]);
  uploading = signal(false);
  dragging = signal(false);
  error = signal('');

  readonly extensions = EXTENSIONS_ACCEPTEES;

  ngOnInit(): void { this.load(); }

  load(): void {
    this.facturationApi.getPiecesJointes(this.entiteType, this.entiteId)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: pieces => this.pieces.set(pieces),
        error: err => this.error.set(getApiErrorMessage(err, 'Chargement impossible.')),
      });
  }

  onFileSelected(e: Event): void {
    const input = e.target as HTMLInputElement;
    const file = input.files?.[0];
    if (file) this.upload(file);
    input.value = '';
  }

  onDragOver(e: DragEvent): void { e.preventDefault(); this.dragging.set(true); }

  onDrop(e: DragEvent): void {
    e.preventDefault();
    this.dragging.set(false);
    const file = e.dataTransfer?.files?.[0];
    if (file) this.upload(file);
  }

  upload(file: File): void {
    this.error.set('');
    if (file.size > TAILLE_MAX_OCTETS) {
      this.error.set('Le fichier dépasse la taille maximale autorisée (10 Mo).');
      return;
    }
    this.uploading.set(true);
    this.facturationApi.uploadPieceJointe(this.entiteType, this.entiteId, file)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => { this.uploading.set(false); this.load(); },
        error: err => {
          this.uploading.set(false);
          this.error.set(getApiErrorMessage(err, 'Envoi impossible.'));
        },
      });
  }

  download(p: PieceJointe): void {
    this.facturationApi.downloadPieceJointe(p.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: blob => {
          const url = URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = p.nom_fichier;
          a.click();
          URL.revokeObjectURL(url);
        },
        error: err => this.error.set(getApiErrorMessage(err, 'Téléchargement impossible.')),
      });
  }

  remove(p: PieceJointe): void {
    if (!confirm(`Supprimer « ${p.nom_fichier} » ?`)) return;
    this.facturationApi.deletePieceJointe(p.id)
      .pipe(takeUntilDestroyed(this.destroyRef))
      .subscribe({
        next: () => this.load(),
        error: err => this.error.set(getApiErrorMessage(err, 'Suppression impossible.')),
      });
  }

  icone(mime: string): string {
    if (mime.includes('pdf')) return '📄';
    if (mime.startsWith('image/')) return '🖼️';
    if (mime.includes('spreadsheet') || mime.includes('excel') || mime.includes('csv')) return '📊';
    return '📎';
  }

  tailleLisible(octets: number): string {
    if (octets >= 1024 * 1024) return `${(octets / (1024 * 1024)).toFixed(1)} Mo`;
    if (octets >= 1024) return `${Math.round(octets / 1024)} Ko`;
    return `${octets} o`;
  }
}
