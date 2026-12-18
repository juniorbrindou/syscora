const SELECTOR = 'table.data-table:not(.data-table--compact), table.table:not(.table--compact):not(.table--nested):not(.table--small)';

function label(table: HTMLTableElement): void {
  const heads = Array.from(table.querySelectorAll<HTMLTableCellElement>('thead th')).map((th) =>
    (th.textContent ?? '').trim(),
  );
  if (!heads.length) return;
  table.querySelectorAll<HTMLTableRowElement>('tbody tr').forEach((tr) => {
    let col = 0;
    Array.from(tr.children).forEach((cell) => {
      const td = cell as HTMLTableCellElement;
      if (td.colSpan > 1) {
        td.classList.add('td-full');
      } else if (!td.hasAttribute('data-label')) {
        td.setAttribute('data-label', heads[col] ?? '');
      }
      col += td.colSpan || 1;
    });
  });
}

export function initMobileTables(): () => void {
  let queued = false;
  const run = () => {
    queued = false;
    document.querySelectorAll<HTMLTableElement>(SELECTOR).forEach(label);
  };
  const defer = (cb: () => void) =>
    typeof requestAnimationFrame === 'function' ? requestAnimationFrame(cb) : setTimeout(cb, 16);
  const observer = new MutationObserver(() => {
    if (queued) return;
    queued = true;
    defer(run);
  });
  observer.observe(document.body, { childList: true, subtree: true });
  run();
  return () => observer.disconnect();
}
