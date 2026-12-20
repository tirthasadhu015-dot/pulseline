(() => {
  const button = document.getElementById('booking-listen');
  const player = document.getElementById('booking-readout-audio');
  const status = document.getElementById('booking-listen-status');
  if (!button || !player || !status) return;

  const language = document.documentElement.lang || 'en';
  const messages = {
    en: {
      listen: 'Listen to update', loading: 'Preparing spoken update…',
      fallback: 'Using your device speech service.', unavailable: 'Spoken update is unavailable. Please read the status above.'
    },
    bn: {
      listen: 'আপডেট শুনুন', loading: 'কথার আপডেট প্রস্তুত হচ্ছে…',
      fallback: 'আপনার ডিভাইসের কথন ব্যবহার করা হচ্ছে।', unavailable: 'কথার আপডেট পাওয়া যাচ্ছে না। উপরের অবস্থা পড়ুন।'
    },
    hi: {
      listen: 'अपडेट सुनें', loading: 'बोला गया अपडेट तैयार हो रहा है…',
      fallback: 'आपके डिवाइस की आवाज़ का उपयोग हो रहा है।', unavailable: 'बोला गया अपडेट उपलब्ध नहीं है। ऊपर दी गई स्थिति पढ़ें।'
    }
  };
  const copy = messages[language] || messages.en;
  let objectUrl = null;
  button.textContent = copy.listen;

  const speakText = (spokenText, explanation) => {
    const prefix = explanation || copy.fallback;
    if (!spokenText || !('speechSynthesis' in window) || typeof SpeechSynthesisUtterance === 'undefined') {
      status.textContent = spokenText ? `${prefix} ${spokenText}` : copy.unavailable;
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(spokenText);
    utterance.lang = language === 'bn' ? 'bn-IN' : language === 'hi' ? 'hi-IN' : 'en-IN';
    utterance.onerror = () => { status.textContent = copy.unavailable; };
    status.textContent = prefix;
    window.speechSynthesis.speak(utterance);
  };

  button.addEventListener('click', async () => {
    button.disabled = true;
    status.textContent = copy.loading;
    try {
      const response = await fetch(button.dataset.ttsUrl, {
        headers: { Accept: 'audio/mpeg, application/json' },
        credentials: 'same-origin'
      });
      const contentType = response.headers.get('content-type') || '';
      if (response.ok && contentType.includes('audio/mpeg')) {
        const blob = await response.blob();
        if (objectUrl) URL.revokeObjectURL(objectUrl);
        objectUrl = URL.createObjectURL(blob);
        player.src = objectUrl;
        player.hidden = false;
        try {
          await player.play();
          status.textContent = '';
        } catch (_playError) {
          const spokenText = decodeURIComponent(response.headers.get('X-Readout-Text') || '');
          speakText(spokenText, copy.fallback);
        }
        return;
      }

      const result = await response.json();
      const explanation = result.message || copy.fallback;
      if (result.text) {
        speakText(result.text, explanation);
      } else {
        status.textContent = response.status === 403 ? copy.unavailable : explanation;
      }
    } catch (_error) {
      status.textContent = copy.unavailable;
    } finally {
      button.disabled = false;
    }
  });

  window.addEventListener('pagehide', () => {
    if (objectUrl) URL.revokeObjectURL(objectUrl);
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
  }, { once: true });
})();
