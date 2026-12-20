(() => {
  const tracker = document.querySelector('.request-tracker');
  if (!tracker) return;

  const language = tracker.dataset.language || 'en';
  const translations = {
    en: { pending: 'Under Review', pendingDetail: 'Waiting for a nearby hospital or clinic.', claimed: 'Approved', passed: 'Rejected / Escalating', passedDetail: 'Your request moved to the next facility in the queue.', expired: 'Expired', expiredDetail: 'This request timed out. You can send a new request.' },
    bn: { pending: 'পর্যালোচনাধীন', pendingDetail: 'কাছের হাসপাতাল বা ক্লিনিকের উত্তরের অপেক্ষায়।', claimed: 'অনুমোদিত', passed: 'অন্য কেন্দ্রে পাঠানো হয়েছে', passedDetail: 'আপনার অনুরোধ সারির পরের কেন্দ্রে পাঠানো হয়েছে।', expired: 'মেয়াদ শেষ', expiredDetail: 'এই অনুরোধের সময় শেষ হয়েছে। নতুন অনুরোধ পাঠাতে পারেন।' },
    hi: { pending: 'समीक्षा जारी', pendingDetail: 'नज़दीकी अस्पताल या क्लिनिक के जवाब की प्रतीक्षा है।', claimed: 'स्वीकृत', passed: 'अस्वीकृत / आगे भेजा गया', passedDetail: 'आपका अनुरोध कतार में अगली सुविधा को भेज दिया गया है।', expired: 'समय समाप्त', expiredDetail: 'इस अनुरोध का समय समाप्त हो गया। आप नया अनुरोध भेज सकते हैं।' }
  };
  const copy = translations[language] || translations.en;

  const timer = document.getElementById('request-countdown');
  const state = document.getElementById('request-state');
  const detail = document.getElementById('request-state-detail');
  const approvedFacility = document.getElementById('approved-facility');
  const retry = document.getElementById('new-request-link');
  let terminal = false;
  let expiryPollSent = false;
  let serverClockOffset = Date.parse(tracker.dataset.serverNow) - Date.now();

  function drawCountdown() {
    const expires = Date.parse(tracker.dataset.expiresAt);
    const remaining = Math.max(0, Math.ceil((expires - (Date.now() + serverClockOffset)) / 1000));
    timer.textContent = `${String(Math.floor(remaining / 60)).padStart(2, '0')}:${String(remaining % 60).padStart(2, '0')}`;
    if (remaining === 0 && !expiryPollSent) {
      expiryPollSent = true;
      pollStatus();
    }
  }

  function showStatus(data) {
    const status = data.status;
    const labels = { pending_claim: copy.pending, claimed: copy.claimed, passed: copy.passed, expired: copy.expired };
    state.textContent = labels[status] || copy.pending;
    state.className = `status-badge status-${status}`;
    detail.textContent = status === 'passed' ? copy.passedDetail
      : status === 'expired' ? copy.expiredDetail
        : status === 'pending_claim' ? copy.pendingDetail : '';
    if (status === 'claimed') {
      approvedFacility.hidden = false;
      document.getElementById('facility-name').textContent = data.hospital_name || '';
      const tier = document.getElementById('facility-tier');
      tier.textContent = data.hospital_tier || '';
      tier.className = `tier-badge tier-${data.hospital_tier || ''}`;
      document.getElementById('facility-address').textContent = data.hospital_address || 'Address details will be shared by the facility.';
    }
    terminal = status === 'expired';
    retry.hidden = !terminal;
    if (terminal) timer.textContent = '00:00';
  }

  async function pollStatus() {
    if (terminal) return;
    try {
      const response = await fetch(tracker.dataset.statusUrl, { headers: { Accept: 'application/json' } });
      if (!response.ok) throw new Error(`Status check failed (${response.status})`);
      const data = await response.json();
      serverClockOffset = Date.parse(data.server_now) - Date.now();
      showStatus(data);
      drawCountdown();
    } catch (error) {
      detail.textContent = error.message;
    }
  }

  drawCountdown();
  pollStatus();
  window.setInterval(drawCountdown, 1000);
  window.setInterval(pollStatus, 4000);
})();
