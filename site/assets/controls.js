/* ==========================================================================
   Nabdh bespoke control runtime.
   The markup keeps real <select>, <input type=checkbox> and <input type=radio>
   elements: their semantics, labels, keyboard handling and form values are
   untouched. This module only wraps each one in a drawn frame, so the visible
   surface is Nabdh's and the behaviour stays native. Nothing is re-implemented
   and no listener is moved, which is why existing code that listens for
   `change`/`input` on these ids keeps working exactly as before.
   ========================================================================== */
(() => {
  'use strict';
  if (window.__nabdhControls) return;
  window.__nabdhControls = true;

  const SELECT = '.nabdh-select';
  const CHIP = '.nabdh-control';

  function wrapSelect(select) {
    if (select.dataset.controlReady === 'true') return;
    if (select.closest(SELECT)) return;
    const frame = document.createElement('span');
    frame.className = 'nabdh-select';
    // Keep the label's own text node beside the frame rather than inside it,
    // otherwise the label text would inherit the control's cursor and padding.
    select.parentNode.insertBefore(frame, select);
    frame.appendChild(select);
    select.dataset.controlReady = 'true';
  }

  function wrapToggle(input) {
    if (input.dataset.controlReady === 'true') return;
    const kind = input.type;
    if (kind !== 'checkbox' && kind !== 'radio') return;
    const control = document.createElement('span');
    control.className = 'nabdh-control';
    input.parentNode.insertBefore(control, input);
    // The native input stays in the document (so label/parent lookups still
    // find it) but is visually hidden; the drawn mark follows it as a sibling
    // and is styled with the :checked + selector.
    input.classList.add('nabdh-control-native');
    control.appendChild(input);
    const mark = document.createElement('span');
    mark.className = kind === 'radio' ? 'nabdh-switch' : 'nabdh-check-chip';
    mark.setAttribute('aria-hidden', 'true');
    control.appendChild(mark);
    input.dataset.controlReady = 'true';
  }

  function upgrade(root) {
    for (const select of (root || document).querySelectorAll('select')) wrapSelect(select);
    for (const input of (root || document).querySelectorAll('input[type="checkbox"], input[type="radio"]')) wrapToggle(input);
  }

  function start() {
    upgrade(document);
    // Controls can arrive with fetched content, so later insertions are
    // upgraded too: the observer only inspects added nodes.
    const observer = new MutationObserver(records => {
      for (const record of records) {
        for (const node of record.addedNodes) {
          if (node.nodeType !== 1) continue;
          if (node.matches?.('select, input[type="checkbox"], input[type="radio"]')) upgrade(node.parentNode || document);
          else if (node.querySelector?.('select, input[type="checkbox"], input[type="radio"]')) upgrade(node);
        }
      }
    });
    observer.observe(document.body, { childList: true, subtree: true });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start, { once: true });
  else start();
})();
