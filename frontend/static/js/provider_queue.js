(() => {
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || '';
  const queue = document.getElementById('booking-queue');
  let refreshPending = false;
  let refreshing = false;

  const updateCountdowns = () => {
    if (!queue || refreshing) return;
    let expired = false;
    for (const timer of queue.querySelectorAll('[data-expires-at]')) {
      const seconds = Math.max(0, Math.ceil((Date.parse(timer.dataset.expiresAt) - Date.now()) / 1000));
      const output = timer.querySelector('[data-countdown]');
      if (output) output.textContent = `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
      if (seconds === 0) expired = true;
    }
    if (expired) refreshQueue();
  };

  async function refreshQueue() {
    if (!queue) return;
    if (queue.contains(document.activeElement)) {
      refreshPending = true;
      return;
    }
    refreshing = true;
    try {
      const response = await fetch(queue.dataset.refreshUrl, { headers: { Accept: 'text/html' } });
      if (!response.ok) throw new Error(`Queue refresh failed (${response.status})`);
      const html = await response.text();
      const fragment = new DOMParser().parseFromString(html, 'text/html').querySelector('.queue-view');
      if (!fragment) throw new Error('Queue update was empty');
      const scrollPosition = window.scrollY;
      queue.replaceChildren(fragment);
      window.scrollTo({ top: scrollPosition, behavior: 'auto' });
      refreshPending = false;
      updateCountdowns();
    } catch (error) {
      console.error(error);
    } finally {
      refreshing = false;
    }
  }

  queue?.addEventListener('focusout', () => {
    window.setTimeout(() => {
      if (refreshPending && !queue.contains(document.activeElement)) refreshQueue();
    }, 0);
  });

  queue?.addEventListener('click', async (event) => {
    const button = event.target.closest('button[data-action]');
    if (!button) return;
    const card = button.closest('.booking');
    if (!card) return;
    const action = button.dataset.action;
    const id = card.dataset.bookingId;
    const result = card.querySelector('.action-result');
    for (const control of card.querySelectorAll('button')) control.disabled = true;
    try {
      const response = await fetch(`/provider/api/bookings/${id}/${action}`, {
        method: 'POST', headers: { 'X-CSRF-Token': csrf, Accept: 'application/json' }
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Request failed');
      const status = action === 'claim' ? 'claimed' : action === 'complete' ? 'completed' : 'passed';
      const badge = card.querySelector('[data-status]');
      badge.textContent = status.replace('_', ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
      badge.className = `status-badge status-${status}`;
      result.textContent = action === 'claim' ? 'Booking claimed.'
        : action === 'complete' ? 'Booking marked completed.'
          : data.next_hospital ? `Passed on. Next facility: ${data.next_hospital}` : 'No further facilities in the queue.';
      if (action === 'claim') {
        card.querySelectorAll('[data-action="claim"], [data-action="pass"]').forEach((control) => control.remove());
        const complete = document.createElement('button');
        complete.type = 'button'; complete.className = 'primary'; complete.dataset.action = 'complete';
        complete.textContent = 'Mark completed';
        card.querySelector('.action-row').append(complete);
        complete.focus();
      } else if (action === 'pass' || action === 'complete') {
        card.querySelectorAll('button[data-action]').forEach((control) => control.remove());
        result.setAttribute('tabindex', '-1');
        result.focus();
      }
      refreshPending = true;
    } catch (error) {
      result.textContent = error.message;
      for (const control of card.querySelectorAll('button')) control.disabled = false;
    }
  });

  const demoForm = document.getElementById('demo-call-form');
  demoForm?.addEventListener('submit', async (event) => {
    event.preventDefault();
    const button = demoForm.querySelector('button[type="submit"]');
    const status = document.getElementById('demo-status');
    button.disabled = true;
    try {
      const response = await fetch(demoForm.action, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, Accept: 'application/json' },
        body: JSON.stringify({ language: demoForm.elements.language.value })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Could not add the sample call.');
      status.textContent = `Sample booking #${data.booking_id} added.`;
      await refreshQueue();
      button.disabled = false;
    } catch (error) {
      status.textContent = error.message;
      button.disabled = false;
    }
  });

  updateCountdowns();
  if (queue) window.setInterval(refreshQueue, 5000);
  window.setInterval(updateCountdowns, 1000);
})();
