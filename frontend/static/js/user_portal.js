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
  const lang = form.elements.language.value;
  const voiceStatus = document.getElementById('voice-status');
  const transcript = document.getElementById('voice-transcript');
  const audioFile = document.getElementById('voice-audio');
  const processButton = document.getElementById('process-transcript');
  const startVoiceButton = document.getElementById('start-voice');
  const startAgentButton = document.getElementById('start-voice-intake') || document.getElementById('start-ai-intake');
  const sendApprovalButton = document.getElementById('send-doctor-approval');
  const questionBanner = document.getElementById('voice-question');
  const conversationLog = document.getElementById('voice-conversation');
  const playbackBadge = document.getElementById('voice-playback-badge');
  let lastQuestion = '';
  let recorder = null;
  let stream = null;
  let audioChunks = [];
  let replyAudioUrl = null;
  let intakeReady = false;

  const showFormFallback = (message) => {
    voiceStatus.textContent = message;
    processButton.disabled = false;
    transcript.focus();
  };

  async function readApiJson(response) {
    const contentType = response.headers.get('Content-Type') || '';
    if (!contentType.includes('application/json')) {
      throw new Error('Voice service did not return a valid response. You can continue by typing.');
    }
    return response.json();
  }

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
      const data = await readApiJson(response);
      if (!response.ok) throw new Error(data.error || 'Could not send the request.');
      status.textContent = data.message;
    } catch (error) { status.textContent = error.message; }
    finally { submit.disabled = false; }
  });

  function applyFields(fields) {
    if (fields.patient_name) form.elements.patient_name.value = fields.patient_name;
    if (fields.patient_phone) form.elements.patient_phone.value = fields.patient_phone;
    if (fields.city) form.elements.location_text.value = fields.city;
    if (fields.symptoms) form.elements.symptoms.value = fields.symptoms;
    if (fields.emergency_details) form.elements.urgency_level.value = /urgent|emergency|জরুরি|आपात/i.test(fields.emergency_details) ? 'emergency' : 'normal';
    if (['affordable', 'government', 'private'].includes(fields.preferred_tier)) form.elements.preferred_tier.value = fields.preferred_tier;
  }

  function renderConversation(items) {
    conversationLog.replaceChildren();
    (items || []).forEach((item) => {
      const li = document.createElement('li');
      li.className = `conversation-${item.role === 'user' ? 'user' : 'assistant'}`;
      const label = document.createElement('strong');
      label.textContent = item.role === 'user' ? 'You: ' : 'PulseLine: ';
      li.append(label, document.createTextNode(item.text || ''));
      conversationLog.append(li);
    });
    conversationLog.scrollTop = conversationLog.scrollHeight;
  }

  function markPlayback(provider, message) {
    if (playbackBadge) {
      playbackBadge.textContent = provider;
      playbackBadge.dataset.provider = provider.toLowerCase().replaceAll(' ', '-');
    }
    if (message) voiceStatus.textContent = message;
  }

  function speakInBrowser(text) {
    if (!('speechSynthesis' in window) || typeof SpeechSynthesisUtterance === 'undefined') {
      markPlayback('Error', 'Audio playback is unavailable. Read the question shown above.');
      return;
    }
    try {
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = { bn: 'bn-IN', hi: 'hi-IN', en: 'en-IN' }[lang] || 'en-IN';
      utterance.onerror = () => markPlayback('Error', 'Browser speech could not play. Read the question shown above.');
      window.speechSynthesis.cancel();
      window.speechSynthesis.speak(utterance);
      markPlayback('Browser TTS', 'Speaking the question with browser speech.');
    } catch (_) {
      markPlayback('Error', 'Audio playback is unavailable. Read the question shown above.');
    }
  }

  async function speakQuestion(text) {
    if (!text) return;
    try {
      const response = await fetch('/api/voice-agent/speak', {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, 'Accept': 'audio/mpeg, application/json' },
        body: JSON.stringify({ text, language: lang })
      });
      const contentType = response.headers.get('Content-Type') || '';
      if (response.ok && contentType.includes('audio/mpeg')) {
        const player = document.getElementById('voice-question-audio');
        if (replyAudioUrl) URL.revokeObjectURL(replyAudioUrl);
        replyAudioUrl = URL.createObjectURL(await response.blob());
        player.src = replyAudioUrl;
        player.hidden = false;
        player.onended = () => {
          if (replyAudioUrl) URL.revokeObjectURL(replyAudioUrl);
          replyAudioUrl = null;
          player.removeAttribute('src');
          player.load();
        };
        markPlayback('ElevenLabs', 'Playing the question with ElevenLabs.');
        try {
          await player.play();
          return;
        } catch (_) {
          if (replyAudioUrl) URL.revokeObjectURL(replyAudioUrl);
          replyAudioUrl = null;
          player.removeAttribute('src');
          player.hidden = true;
          speakInBrowser(text);
          return;
        }
      }
      if (contentType.includes('application/json')) {
        const data = await response.json();
        if (data.fallback === 'browser_tts') {
          speakInBrowser(data.text || text);
          return;
        }
      }
      markPlayback('Error', 'Voice playback returned an unexpected response. Read the question above or try Replay Question.');
    } catch (_) {
      speakInBrowser(text);
    }
  }

  async function startIntake() {
    startAgentButton.disabled = true;
    voiceStatus.textContent = 'Starting your intake…';
    sendApprovalButton.hidden = true;
    intakeReady = false;
    try {
      const response = await fetch('/api/voice-agent/turn', {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, 'Accept': 'application/json' },
        body: JSON.stringify({ language: lang, start: true })
      });
      const data = await readApiJson(response);
      if (!response.ok) throw new Error(data.error || 'Could not start voice intake.');
      questionBanner.textContent = data.next_question;
      lastQuestion = data.next_question;
      renderConversation(data.conversation);
      await speakQuestion(lastQuestion);
      if (playbackBadge.dataset.provider === 'elevenlabs' || playbackBadge.dataset.provider === 'browser-tts') {
        voiceStatus.textContent += ' Answer by voice, audio upload, or typing.';
      }
    } catch (error) { voiceStatus.textContent = error.message; }
    finally { startAgentButton.disabled = false; }
  }
  startAgentButton?.addEventListener('click', startIntake);

  async function processAnswer() {
    processButton.disabled = true;
    voiceStatus.textContent = 'Processing your answer…';
    try {
      let response;
      if (audioFile.files?.[0] && !transcript.value.trim()) {
        const body = new FormData();
        body.append('language', lang);
        body.append('audio', audioFile.files[0]);
        response = await fetch('/api/voice-agent/turn', { method: 'POST', headers: { 'X-CSRF-Token': csrf, 'Accept': 'application/json' }, body });
      } else {
        response = await fetch('/api/voice-agent/turn', {
          method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, 'Accept': 'application/json' },
          body: JSON.stringify({ language: lang, transcript: transcript.value.trim() })
        });
      }
      const data = await readApiJson(response);
      if (!response.ok) throw new Error(data.error || 'Please try that answer again.');
      lastQuestion = data.next_question || '';
      questionBanner.textContent = lastQuestion || 'Review your details below.';
      renderConversation(data.conversation);
      applyFields(data.fields || {});
      intakeReady = Boolean(data.ready_to_submit);
      sendApprovalButton.hidden = !intakeReady;
      transcript.value = '';
      audioFile.value = '';
      if (data.audio_notice) voiceStatus.textContent = `${data.audio_notice} You can type your answer.`;
      else {
        await speakQuestion(lastQuestion);
        if (playbackBadge?.dataset.provider === 'elevenlabs' || playbackBadge?.dataset.provider === 'browser-tts') {
          voiceStatus.textContent += intakeReady ? ' Review and edit the details below.' : ' Answer the next question by voice or text.';
        }
      }
      if (!intakeReady) transcript.focus();
    } catch (error) { showFormFallback(`${error.message} Type your answer and try again.`); }
    finally { processButton.disabled = false; }
  }
  processButton.addEventListener('click', processAnswer);

  startVoiceButton.addEventListener('click', () => {
    if (form.querySelector('[name="voice-mode"]:checked')?.value === 'llm') {
      if (!window.isSecureContext || !navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
        showFormFallback('This HTTP LAN address blocks microphone access. Use 127.0.0.1 or HTTPS, or type your answer here.');
        return;
      }
      if (recorder?.state === 'recording') {
        startVoiceButton.disabled = true;
        recorder.stop();
        return;
      }
      navigator.mediaDevices.getUserMedia({ audio: true }).then((audioStream) => {
        stream = audioStream;
        audioChunks = [];
        recorder = new MediaRecorder(stream);
        recorder.ondataavailable = (event) => { if (event.data.size) audioChunks.push(event.data); };
        recorder.onerror = () => {
          stream?.getTracks().forEach((track) => track.stop());
          stream = null;
          startVoiceButton.disabled = false;
          startVoiceButton.textContent = 'Start voice input';
          showFormFallback('Microphone recording is unavailable. Type your answer instead.');
        };
        recorder.onstop = () => {
          stream?.getTracks().forEach((track) => track.stop());
          stream = null;
          const blob = new Blob(audioChunks, { type: recorder.mimeType || 'audio/webm' });
          startVoiceButton.disabled = false;
          startVoiceButton.textContent = 'Start voice input';
          if (!blob.size) return showFormFallback('No audio was captured. Type your answer instead.');
          const file = new File([blob], 'voice-answer.webm', { type: blob.type });
          const transfer = new DataTransfer();
          transfer.items.add(file);
          audioFile.files = transfer.files;
          transcript.value = '';
          voiceStatus.textContent = 'Audio ready. Press Process transcript for Gnani STT.';
        };
        recorder.start();
        startVoiceButton.textContent = 'Stop recording';
        voiceStatus.textContent = 'Recording. Press Stop recording when you finish.';
      }).catch(() => showFormFallback('Microphone access is unavailable. Type your answer instead.'));
      return;
    }

    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition) return showFormFallback('Browser speech is unavailable. Type your answer instead.');
    const recognition = new Recognition();
    recognition.lang = { bn: 'bn-IN', hi: 'hi-IN', en: 'en-IN' }[lang] || 'en-IN';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    voiceStatus.textContent = 'Listening…';
    recognition.onresult = (event) => { transcript.value = event.results[0][0].transcript; voiceStatus.textContent = 'Answer captured. Press Process transcript.'; };
    recognition.onerror = () => showFormFallback('Browser speech is unavailable. Type your answer instead.');
    try { recognition.start(); } catch (_) { showFormFallback('Browser speech is unavailable. Type your answer instead.'); }
  });

  document.getElementById('replay-voice-question').addEventListener('click', () => speakQuestion(lastQuestion));

  sendApprovalButton.addEventListener('click', async () => {
    if (!intakeReady) return;
    sendApprovalButton.disabled = true;
    voiceStatus.textContent = 'Sending for doctor approval…';
    const fields = {
      patient_name: form.elements.patient_name.value,
      patient_phone: form.elements.patient_phone.value,
      symptoms: form.elements.symptoms.value,
      city: form.elements.location_text.value,
      emergency_details: form.elements.urgency_level.value || 'normal',
      preferred_tier: form.elements.preferred_tier.value
    };
    try {
      const response = await fetch('/api/voice-agent/submit', {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, 'Accept': 'application/json' },
        body: JSON.stringify(fields)
      });
      const data = await readApiJson(response);
      if (!response.ok) throw new Error(data.error || 'Could not send the request.');
      window.location.assign(data.redirect_url);
    } catch (error) {
      voiceStatus.textContent = error.message;
      sendApprovalButton.disabled = false;
    }
  });
})();
