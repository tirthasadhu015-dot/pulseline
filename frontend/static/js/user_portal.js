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
  const transcript = document.getElementById('voice-transcript');
  const voiceStatus = document.getElementById('voice-status');
  const processButton = document.getElementById('process-transcript');
  const startButton = document.getElementById('start-voice');
  const voiceMode = () => form.querySelector('[name="voice-mode"]:checked')?.value || 'browser';
  const lang = form.elements.language.value;
  let collected = {};
  let recorder = null;
  let recorderStream = null;
  let chunks = [];
  let activeReplyAudio = null;

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const status = document.getElementById('request-status');
    const submit = form.querySelector('[type="submit"]');
    submit.disabled = true;
    try {
      const response = await fetch('/user/api/call-request', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, 'Accept': 'application/json' },
        body: JSON.stringify(Object.fromEntries(new FormData(form).entries()))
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

  async function uploadRecordedAudio(blob) {
    const body = new FormData();
    const extension = blob.type.includes('ogg') ? 'ogg' : blob.type.includes('mp4') ? 'm4a' : 'webm';
    body.append('audio', blob, `stage-voice.${extension}`);
    body.append('language', lang);
    const response = await fetch('/user/api/voice-stt', {
      method: 'POST', headers: { 'X-CSRF-Token': csrf, 'Accept': 'application/json' }, body
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || 'Audio transcription is unavailable. You can type instead.');
    transcript.value = data.transcript;
    transcript.focus();
    voiceStatus.textContent = 'Transcript ready. Review it and press Process transcript.';
  }

  function startRecordedVoice() {
    if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      voiceStatus.textContent = 'Microphone recording is unavailable on this connection. Type in Voice transcript, then press Process transcript.';
      transcript.focus();
      processButton.disabled = false;
      return;
    }
    navigator.mediaDevices.getUserMedia({ audio: true }).then((stream) => {
      recorderStream = stream;
      chunks = [];
      recorder = new MediaRecorder(stream);
      recorder.ondataavailable = (event) => { if (event.data.size) chunks.push(event.data); };
      recorder.onerror = () => {
        stream.getTracks().forEach((track) => track.stop());
        voiceStatus.textContent = 'Microphone recording failed. Type in Voice transcript, then press Process transcript.';
        transcript.focus();
        startButton.disabled = false;
      };
      recorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        recorderStream = null;
        startButton.disabled = false;
        const blob = new Blob(chunks, { type: recorder.mimeType || 'audio/webm' });
        if (!blob.size) {
          voiceStatus.textContent = 'No audio was recorded. Type in Voice transcript and press Process transcript.';
          transcript.focus();
          return;
        }
        voiceStatus.textContent = 'Transcribing with Gnani…';
        try { await uploadRecordedAudio(blob); }
        catch (error) {
          voiceStatus.textContent = `${error.message} Type in Voice transcript and press Process transcript.`;
          transcript.focus();
        }
      };
      recorder.start();
      startButton.textContent = 'Stop recording';
      voiceStatus.textContent = 'Recording. Press Stop recording when you finish.';
    }).catch(() => {
      voiceStatus.textContent = 'Microphone access is unavailable. Type in Voice transcript, then press Process transcript.';
      transcript.focus();
      processButton.disabled = false;
    });
  }

  startButton.addEventListener('click', () => {
    if (voiceMode() === 'llm') {
      if (recorder?.state === 'recording') {
        startButton.disabled = true;
        recorder.stop();
        startButton.textContent = 'Start voice input';
      } else {
        startRecordedVoice();
      }
      return;
    }
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition) {
      voiceStatus.textContent = 'Browser speech is unavailable. Type in Voice transcript, then press Process transcript.';
      transcript.focus();
      processButton.disabled = false;
      return;
    }
    const recognition = new Recognition();
    recognition.lang = { bn: 'bn-IN', hi: 'hi-IN', en: 'en-IN' }[lang] || 'en-IN';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    voiceStatus.textContent = 'Listening…';
    recognition.onresult = (event) => {
      transcript.value = event.results[0][0].transcript;
      voiceStatus.textContent = 'Transcript ready. Press Process transcript.';
    };
    recognition.onerror = () => {
      voiceStatus.textContent = 'Browser speech is unavailable. Type in Voice transcript, then press Process transcript.';
      processButton.disabled = false;
      transcript.focus();
    };
    try { recognition.start(); }
    catch (_) {
      voiceStatus.textContent = 'Browser speech is unavailable. Type in Voice transcript, then press Process transcript.';
      processButton.disabled = false;
      transcript.focus();
    }
  });

  processButton.addEventListener('click', async () => {
    processButton.disabled = true;
    const incoming = transcript.value.trim();
    const formValues = {
      patient_name: form.elements.patient_name.value,
      patient_phone: form.elements.patient_phone.value,
      location_text: form.elements.location_text.value,
      symptoms: form.elements.symptoms.value,
      preferred_tier: form.elements.preferred_tier.value,
      urgency_level: form.elements.urgency_level.value
    };
    try {
      voiceStatus.textContent = 'Checking the details…';
      const response = await fetch('/user/api/voice-assist', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, 'Accept': 'application/json' },
        body: JSON.stringify({ transcript: incoming, language: lang, collected, form_values: formValues })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Could not process those details. Please try again.');
      collected = data.collected || collected;
      if (collected.patient_name) form.elements.patient_name.value = collected.patient_name;
      if (collected.contact_number) form.elements.patient_phone.value = collected.contact_number;
      if (collected.location) form.elements.location_text.value = collected.location;
      if (collected.symptoms) form.elements.symptoms.value = collected.symptoms;
      if (collected.urgency_level) form.elements.urgency_level.value = collected.urgency_level;
      if (['affordable', 'government', 'private'].includes(collected.hospital_preference)) form.elements.preferred_tier.value = collected.hospital_preference;
      if (!data.ready) {
        voiceStatus.textContent = data.question || 'Please share the remaining details.';
        transcript.value = '';
        transcript.focus();
        return;
      }
      voiceStatus.textContent = `Request #${data.booking_id} sent for provider review. ${data.question || ''}`;
      if (data.audio_base64) {
        if (activeReplyAudio) URL.revokeObjectURL(activeReplyAudio);
        activeReplyAudio = URL.createObjectURL(new Blob([Uint8Array.from(atob(data.audio_base64), (char) => char.charCodeAt(0))], { type: 'audio/mpeg' }));
        let player = document.getElementById('voice-reply-audio');
        if (!player) {
          player = document.createElement('audio');
          player.id = 'voice-reply-audio';
          player.controls = true;
          voiceStatus.insertAdjacentElement('afterend', player);
        }
        player.src = activeReplyAudio;
      }
    } catch (error) {
      voiceStatus.textContent = `${error.message} You can edit the transcript and try again.`;
      transcript.focus();
    } finally {
      processButton.disabled = false;
    }
  });
})();
