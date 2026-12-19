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
  const csrf = document.querySelector('meta[name="csrf-token"]').content;
  const callId = document.getElementById('call-id');
  callId.value = window.crypto?.randomUUID ? window.crypto.randomUUID() : `${Date.now()}-${Math.random()}`;

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const status = document.getElementById('request-status');
    const values = Object.fromEntries(new FormData(form).entries());
    try {
      const response = await fetch('/user/api/call-request', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, 'Accept': 'application/json' },
        body: JSON.stringify(values)
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Could not send the request.');
      status.textContent = data.message;
      form.querySelector('[type="submit"]').disabled = true;
    } catch (error) {
      status.textContent = error.message;
    }
  });

  const voiceButton = document.getElementById('start-voice');
  const processButton = document.getElementById('process-transcript');
  const transcript = document.getElementById('voice-transcript');
  const voiceStatus = document.getElementById('voice-status');
  const recognitionType = window.SpeechRecognition || window.webkitSpeechRecognition;
  const languageCode = { bn: 'bn-IN', hi: 'hi-IN', en: 'en-IN' };
  const selectedLanguage = form.elements.language.value;
  const voiceMessages = {
    en: { processing: 'Processing voice text…', unavailable: 'Speech recognition is unavailable here. Type into the transcript box.', listening: 'Listening…', failed: 'Speech recognition failed. You can type the transcript instead.', review: 'Details filled in. Review them before sending.', added: 'Transcript added to symptoms. Review it before sending.' },
    bn: { processing: 'ভয়েসের লেখা প্রক্রিয়া হচ্ছে…', unavailable: 'এখানে স্পিচ রিকগনিশন নেই। ট্রান্সক্রিপ্ট লিখুন।', listening: 'শোনা হচ্ছে…', failed: 'স্পিচ রিকগনিশন ব্যর্থ হয়েছে। ট্রান্সক্রিপ্ট লিখে দিন।', review: 'তথ্য পূরণ হয়েছে। পাঠানোর আগে দেখে নিন।', added: 'উপসর্গে ট্রান্সক্রিপ্ট যোগ হয়েছে। পাঠানোর আগে দেখে নিন।' },
    hi: { processing: 'आवाज़ का पाठ संसाधित हो रहा है…', unavailable: 'यहां स्पीच रिकग्निशन उपलब्ध नहीं है। ट्रांसक्रिप्ट लिखें।', listening: 'सुन रहा है…', failed: 'स्पीच रिकग्निशन विफल हुआ। ट्रांसक्रिप्ट लिख सकते हैं।', review: 'जानकारी भर दी गई है। भेजने से पहले जांचें।', added: 'लक्षणों में ट्रांसक्रिप्ट जोड़ दिया गया है। भेजने से पहले जांचें।' }
  }[selectedLanguage] || { processing: 'Processing…', unavailable: 'Speech recognition unavailable.', listening: 'Listening…', failed: 'Speech recognition failed.', review: 'Review details before sending.', added: 'Review the transcript before sending.' };

  async function sendToLlm() {
    voiceStatus.textContent = voiceMessages.processing;
    try {
      const response = await fetch('/user/api/voice-assist', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf, 'Accept': 'application/json' },
        body: JSON.stringify({ transcript: transcript.value, language: selectedLanguage })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'Voice fallback is unavailable.');
      form.elements.symptoms.value = data.symptoms || transcript.value;
      if (data.location_text) form.elements.location_text.value = data.location_text;
      if (data.preferred_tier) form.elements.preferred_tier.value = data.preferred_tier;
      voiceStatus.textContent = voiceMessages.review;
    } catch (error) {
      voiceStatus.textContent = error.message;
    }
  }

  processButton.addEventListener('click', sendToLlm);
  voiceButton.addEventListener('click', () => {
    if (!recognitionType) {
      voiceStatus.textContent = voiceMessages.unavailable;
      return;
    }
    const recognition = new recognitionType();
    recognition.lang = languageCode[selectedLanguage] || 'en-IN';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;
    voiceStatus.textContent = voiceMessages.listening;
    recognition.onresult = async (event) => {
      transcript.value = event.results[0][0].transcript;
      const mode = form.querySelector('[name="voice-mode"]:checked').value;
      if (mode === 'llm') await sendToLlm();
      else {
        form.elements.symptoms.value = transcript.value;
        voiceStatus.textContent = voiceMessages.added;
      }
    };
    recognition.onerror = () => { voiceStatus.textContent = voiceMessages.failed; };
    recognition.start();
  });
})();
