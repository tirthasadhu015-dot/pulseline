(() => {
  const toggle = document.querySelector('.nav-toggle');
  const navigation = document.getElementById('site-navigation');
  const languageForm = document.querySelector('.language-switcher');
  const languageSelect = languageForm?.querySelector('select');

  if (toggle && navigation) {
    toggle.addEventListener('click', () => {
      const expanded = toggle.getAttribute('aria-expanded') === 'true';
      toggle.setAttribute('aria-expanded', String(!expanded));
      toggle.setAttribute('aria-label', expanded ? 'Open navigation menu' : 'Close navigation menu');
      navigation.classList.toggle('is-open', !expanded);
    });

    navigation.addEventListener('click', (event) => {
      if (event.target.closest('a')) {
        toggle.setAttribute('aria-expanded', 'false');
        toggle.setAttribute('aria-label', 'Open navigation menu');
        navigation.classList.remove('is-open');
      }
    });

    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') {
        toggle.setAttribute('aria-expanded', 'false');
        toggle.setAttribute('aria-label', 'Open navigation menu');
        navigation.classList.remove('is-open');
        toggle.focus();
      }
    });
  }

  languageSelect?.addEventListener('change', () => {
    if (languageForm.requestSubmit) languageForm.requestSubmit();
    else languageForm.submit();
  });
})();
