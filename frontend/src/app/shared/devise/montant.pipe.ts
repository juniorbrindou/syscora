import { Pipe, PipeTransform, inject } from '@angular/core';
import { DeviseService } from './devise.service';

/** `{{ x | montant }}` → « 202 500 F CFA » ; `{{ x | montant:false }}` → « 202 500 ». */
@Pipe({ name: 'montant', standalone: true, pure: false })
export class MontantPipe implements PipeTransform {
  private devise = inject(DeviseService);

  transform(value: number | string | null | undefined, avecSymbole = true): string {
    return avecSymbole ? this.devise.montant(value) : this.devise.nombre(value);
  }
}
