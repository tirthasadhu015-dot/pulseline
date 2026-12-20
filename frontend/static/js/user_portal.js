(() => {
  const languageSelect = document.getElementById('language-select');
  languageSelect?.addEventListener('change', () => {
    const url = new URL(window.location.href);
    url.searchParams.set('lang', languageSelect.value);
    window.location.assign(url.toString());
  });

  const futureTab = document.getElementById('future-tab');
  const futurePanel = document.getElementById('future-panel');
  futureTab?.addEventListener('click', () => {
    const isOpen = futureTab.getAttribute('aria-selected') === 'true';
    futureTab.setAttribute('aria-selected', String(!isOpen));
    futurePanel.hidden = isOpen;
  });

  const form = document.getElementById('call-request-form');
  if (!form) return;
  const csrf = document.querySelector('meta[name="csrf-token"]')?.content || '';
  const callId = document.getElementById('call-id');
  callId.value = window.crypto?.randomUUID ? window.crypto.randomUUID() : `${Date.now()}-${Math.random()}`;

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const status = document.getElementById('request-status');
    const submit = form.querySelector('[type="submit"]');
    const values = Object.fromEntries(new FormData(form).entries());
    submit.disabled = true;
    try {
      const response = await fetch('/user/api/call-request', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, 'Accept': 'application/json' },
        body: JSON.stringify(values)
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Could not send the request.');
      status.textContent = data.message;
    } catch (error) {
      status.textContent = error.message;
    } finally {
      submit.disabled = false;
    }
  });

  const voiceButton = document.getElementById('start-voice');
  const processButton = document.getElementById('process-transcript');
  const transcript = document.getElementById('voice-transcript');
  const audioInput = document.getElementById('voice-audio');
  const voiceStatus = document.getElementById('voice-status');
  const recognitionType = window.SpeechRecognition || window.webkitSpeechRecognition;
  const languageCode = { bn: 'bn-IN', hi: 'hi-IN', en: 'en-IN' };
  const selectedLanguage = form.elements.language.value;

  async function transcribeAudio(file) {
    const body = new FormData();
    body.append('audio', file);
    body.append('language', selectedLanguage);
    const response = await fetch('/user/api/voice-stt', {
      method: 'POST', headers: { 'X-CSRF-Token': csrf, 'Accept': 'application/json' }, body
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Audio transcription is unavailable.');
    return data.transcript;
  }

  async function extractFields(text) {
    try {
      const response = await fetch('/user/api/voice-assist', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, 'Accept': 'application/json' },
        body: JSON.stringify({ transcript: text, language: selectedLanguage })
      });
      if (!response.ok) return false;
      const data = await response.json();
      form.elements.symptoms.value = data.symptoms || text;
      if (data.location_text) form.elements.location_text.value = data.location_text;
      if (data.preferred_tier) form.elements.preferred_tier.value = data.preferred_tier;
      return true;
    } catch (_) {
      return false;
    }
  }

  processButton.addEventListener('click', async () => {
    processButton.disabled = true;
    try {
      if (!transcript.value.trim() && audioInput.files?.[0]) {
        voiceStatus.textContent = 'Transcribing audio…';
        transcript.value = await transcribeAudio(audioInput.files[0]);
      }
      const text = transcript.value.trim();
      if (!text) {
        voiceStatus.textContent = 'Enter a transcript or choose an audio file to continue.';
        transcript.focus();
        return;
      }
      const llmMode = form.querySelector('[name="voice-mode"]:checked')?.value === 'llm';
      if (!llmMode || !(await extractFields(text))) form.elements.symptoms.value = text;
      voiceStatus.textContent = 'Sending your request…';
      form.requestSubmit();
    } catch (error) {
      voiceStatus.textContent = `${error.message} You can type or paste the transcript instead.`;
      transcript.focus();
    } finally {
      processButton.disabled = false;
    }
  });

  voiceButton.addEventListener('click', () => {
    if (!recognitionType) {
      voiceStatus.textContent = 'Speech recognition is unavailable. Type a transcript or choose an audio file.';
      transcript.focus();
      processButton.disabled = false;
      return;
    }
    const recognition = new recognitionType();
    recognition.lang = languageCode[selectedLanguage] || 'en-IN';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    voiceStatus.textContent = 'Listening…';
    recognition.onresult = (event) => {
      transcript.value = event.results[0][0].transcript;
      form.elements.symptoms.value = transcript.value;
      voiceStatus.textContent = 'Transcript ready. Press Process transcript to send your request.';
    };
    recognition.onerror = (event) => {
      const messages = {
        'not-allowed': 'Microphone permission was blocked.',
        network: 'Speech service could not connect.',
        'audio-capture': 'No microphone was found.',
        'service-not-allowed': 'Speech service is unavailable.'
      };
      voiceStatus.textContent = `${messages[event.error] || 'Speech recognition could not start.'} Type a transcript or choose an audio file.`;
      processButton.disabled = false;
      transcript.focus();
    };
    try {
      recognition.start();
    } catch (_) {
      voiceStatus.textContent = 'Speech recognition could not start. Type a transcript or choose an audio file.';
      processButton.disabled = false;
      transcript.focus();
    }
  });
})();
