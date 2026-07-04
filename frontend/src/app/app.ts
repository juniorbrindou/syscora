import { Component, OnInit, inject } from '@angular/core';
import { DOCUMENT } from '@angular/common';
import { RouterOutlet } from '@angular/router';

const FAVICON_URL = '/api/parametres-societe/favicon';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet],
  template: '<router-outlet />',
})
export class App implements OnInit {
  private document = inject(DOCUMENT);

  ngOnInit(): void {
    fetch(FAVICON_URL)
      .then((res) => {
        if (!res.ok) return;
        const href = `${FAVICON_URL}?v=${Date.now()}`;
        this.document.querySelectorAll<HTMLLinkElement>('link[rel="icon"]').forEach((link) => {
          link.href = href;
        });
      })
      .catch(() => {});
  }
}
