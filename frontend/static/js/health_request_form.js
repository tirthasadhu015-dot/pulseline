(() => {
  const form = document.getElementById('health-request-form');
  if (!form) return;
  const feedback = document.getElementById('health-request-feedback');
  const submit = form.querySelector('button[type="submit"]');

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (!form.reportValidity()) return;
    const data = Object.fromEntries(new FormData(form).entries());
    submit.disabled = true;
    feedback.textContent = '';
    try {
      const response = await fetch(form.action, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRF-Token': data.csrf_token,
          Accept: 'application/json'
        },
        body: JSON.stringify(data)
      });
      const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'Could not send the health request.');
      window.location.assign(result.redirect_url);
    } catch (error) {
      feedback.textContent = error.message;
      submit.disabled = false;
    }
  });
})();
