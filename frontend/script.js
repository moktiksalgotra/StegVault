import { auth } from './firebase-config.js';
import {
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  signOut,
  onAuthStateChanged,
  GoogleAuthProvider,
  signInWithPopup
} from "https://www.gstatic.com/firebasejs/10.7.1/firebase-auth.js";

function $(sel) { return document.querySelector(sel); }
function $all(sel) { return document.querySelectorAll(sel); }

// ---------- LANDING PAGE FLOW ----------
const landingSection = document.getElementById('landing');
const appShell = document.getElementById('app-shell');
const btnStart = document.getElementById('btn-start');

if (landingSection && appShell && btnStart) {
  // Ensure initial state: landing visible, app hidden
  appShell.classList.add('hidden');
  landingSection.classList.remove('hidden');

  btnStart.addEventListener('click', () => {
    // Reveal main app
    appShell.classList.remove('hidden');

    // Animate landing out, then fully hide
    landingSection.classList.add('landing-exit');
    setTimeout(() => {
      landingSection.classList.add('hidden');
    }, 400);
  });
}

// ---------- STEP-BY-STEP MODE FLOW ----------
const stepModeSelect = $('#step-mode-select');
const stepModeContent = $('#step-mode-content');
const btnBack = $('#btn-back');
const mainTabs = { 'tab-text': 'panel-text', 'tab-image': 'panel-image' };

function showModeSelect() {
  stepModeSelect.classList.remove('hidden');
  stepModeContent.classList.add('hidden');
}

function showModeContent(panelId) {
  stepModeSelect.classList.add('hidden');
  stepModeContent.classList.remove('hidden');
  Object.values(mainTabs).forEach(id => {
    const el = $(`#${id}`);
    el.classList.toggle('hidden', id !== panelId);
  });
}

Object.keys(mainTabs).forEach(tabId => {
  const btn = $(`#${tabId}`);
  if (!btn) return;
  btn.addEventListener('click', () => {
    showModeContent(mainTabs[tabId]);
  });
});

btnBack.addEventListener('click', showModeSelect);

// ---------- SUB TABS ----------
function setupSubTabs(prefix) {
  const encodeBtn = $(`#subtab-${prefix}-encode`);
  const decodeBtn = $(`#subtab-${prefix}-decode`);
  const encodeForm = $(`#form-${prefix}-encode`);
  const decodeForm = $(`#form-${prefix}-decode`);

  if (!encodeBtn || !decodeBtn) return;

  encodeBtn.addEventListener('click', () => {
    encodeBtn.classList.add('active-tab');
    encodeBtn.classList.remove('inactive-tab');
    decodeBtn.classList.remove('active-tab');
    decodeBtn.classList.add('inactive-tab');
    encodeForm.classList.remove('hidden');
    decodeForm.classList.add('hidden');
  });

  decodeBtn.addEventListener('click', () => {
    decodeBtn.classList.add('active-tab');
    decodeBtn.classList.remove('inactive-tab');
    encodeBtn.classList.remove('active-tab');
    encodeBtn.classList.add('inactive-tab');
    decodeForm.classList.remove('hidden');
    encodeForm.classList.add('hidden');
  });
}

['text', 'image'].forEach(setupSubTabs);

// ---------- API HELPERS ----------

async function postTextEncode(messageInput, encryptedEl, statusEl) {
  statusEl.textContent = 'Processing...';
  if (!messageInput.value) { statusEl.textContent = 'Message required.'; return; }

  const fd = new FormData();
  fd.append('media_type', 'text');
  fd.append('message', messageInput.value);

  try {
    const res = await fetch('/api/encode', { method: 'POST', body: fd });
    const j = await res.json();
    if (j.success) {
      encryptedEl.value = j.encrypted;
      statusEl.textContent = 'Encrypted successfully!';
    } else {
      statusEl.textContent = `Error: ${j.error || 'Unknown error'}`;
    }
  } catch (err) {
    console.error(err);
    statusEl.textContent = 'Request failed.';
  }
}

async function postTextDecode(encryptedInput, resultEl, statusEl) {
  statusEl.textContent = 'Processing...';
  if (!encryptedInput.value.trim()) { statusEl.textContent = 'Encrypted text required.'; return; }

  const fd = new FormData();
  fd.append('media_type', 'text');
  fd.append('encrypted', encryptedInput.value.trim());

  try {
    const res = await fetch('/api/decode', { method: 'POST', body: fd });
    const j = await res.json();
    if (j.success) {
      resultEl.textContent = j.message;
      statusEl.textContent = 'Decrypted successfully!';
    } else {
      resultEl.textContent = '';
      statusEl.textContent = `Error: ${j.error || 'Unknown error'}`;
      if (j.error) resultEl.textContent = j.error;
    }
  } catch (err) {
    console.error(err);
    statusEl.textContent = 'Request failed.';
  }
}

async function postImageEncode(fileInput, messageInput, statusEl, btnEl) {
  statusEl.textContent = 'Processing...';
  if (btnEl) btnEl.disabled = true;

  const file = fileInput.files[0];
  if (!file) {
    statusEl.textContent = 'Please choose a file.';
    if (btnEl) btnEl.disabled = false;
    return;
  }
  if (!messageInput.value) {
    statusEl.textContent = 'Message required.';
    if (btnEl) btnEl.disabled = false;
    return;
  }

  const fd = new FormData();
  fd.append('file', file);
  fd.append('media_type', 'image');
  fd.append('message', messageInput.value);

  try {
    const res = await fetch('/api/encode', { method: 'POST', body: fd });
    const contentType = res.headers.get('content-type') || '';
    if (contentType.includes('application/json')) {
      const j = await res.json();
      statusEl.textContent = `Error: ${j.error || 'Unknown error'}`;
      if (btnEl) btnEl.disabled = false;
      return;
    }
    if (!res.ok) {
      statusEl.textContent = `Server error: ${res.statusText}`;
      if (btnEl) btnEl.disabled = false;
      return;
    }
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    // Ensure the downloaded file has .png extension as the backend converts it
    const baseName = file.name.substring(0, file.name.lastIndexOf('.')) || file.name;
    a.download = `stego_${baseName}.png`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    statusEl.textContent = 'Done — file downloaded.';
  } catch (err) {
    console.error(err);
    statusEl.textContent = 'Request failed.';
  } finally {
    if (btnEl) btnEl.disabled = false;
  }
}

async function postImageDecode(fileInput, resultEl, statusEl, btnEl) {
  statusEl.textContent = 'Processing...';
  if (btnEl) btnEl.disabled = true;

  const file = fileInput.files[0];
  if (!file) {
    statusEl.textContent = 'Please choose a file.';
    if (btnEl) btnEl.disabled = false;
    return;
  }

  const fd = new FormData();
  fd.append('file', file);
  fd.append('media_type', 'image');

  try {
    const res = await fetch('/api/decode', { method: 'POST', body: fd });
    const j = await res.json();
    if (j.success) {
      resultEl.textContent = j.message;
      statusEl.textContent = 'Success';
    } else {
      resultEl.textContent = '';
      statusEl.textContent = `Error: ${j.error || 'Unknown error'}`;
      if (j.error) resultEl.textContent = j.error;
    }
  } catch (err) {
    console.error(err);
    statusEl.textContent = 'Request failed.';
  } finally {
    if (btnEl) btnEl.disabled = false;
  }
}

// ---------- EVENT HANDLERS ----------

$('#btn-text-encode').addEventListener('click', () => {
  postTextEncode($('#text-message'), $('#text-encrypted'), $('#text-status'));
});
$('#btn-text-decode').addEventListener('click', () => {
  $('#text-result').textContent = '';
  postTextDecode($('#text-encrypted-decode'), $('#text-result'), $('#text-status-decode'));
});

$('#btn-image-encode').addEventListener('click', () => {
  postImageEncode($('#image-file'), $('#image-message'), $('#image-status'), $('#btn-image-encode'));
});
$('#btn-image-decode').addEventListener('click', () => {
  $('#image-result').textContent = '';
  postImageDecode($('#image-file-decode'), $('#image-result'), $('#image-status-decode'), $('#btn-image-decode'));
});

// ---------- AUTHENTICATION FLOW ----------

const btnLoginNav = document.getElementById('btn-login-nav');
const authSection = document.getElementById('auth-section');
const btnCloseAuth = document.getElementById('btn-close-auth');

// Auth Form Elements
const btnAuthSwitch = document.getElementById('btn-auth-switch');
const signupFields = document.getElementById('auth-signup-fields');
const btnAuthSubmit = document.getElementById('btn-auth-submit');
const textAuthToggle = document.getElementById('text-auth-toggle');
const btnGoogleAuth = document.getElementById('btn-google-auth');

const emailInput = document.getElementById('auth-email');
const passwordInput = document.getElementById('auth-password');
const confirmPasswordInput = document.getElementById('auth-confirm-password');

let isSignup = false;

// -- SHOW / HIDE MODAL --
if (btnLoginNav && authSection && btnCloseAuth) {
  btnLoginNav.addEventListener('click', async () => {
    // Check if currently logged in (implied by text content 'Log Out')
    // A better way is to check currentUser, but for UI logic:
    const navText = btnLoginNav.querySelector('span');
    if (navText && navText.textContent === 'Log Out') {
      try {
        await signOut(auth);
        alert('Logged out successfully.');
      } catch (error) {
        console.error('Logout Error:', error);
        alert(error.message);
      }
    } else {
      // Show auth modal
      authSection.classList.remove('hidden');
    }
  });

  btnCloseAuth.addEventListener('click', () => {
    authSection.classList.add('hidden');
  });

  // Close on outside click
  authSection.addEventListener('click', (e) => {
    if (e.target === authSection) {
      authSection.classList.add('hidden');
    }
  });
}

// -- TOGGLE LOGIN / SIGNUP MODE --
if (btnAuthSwitch && signupFields && btnAuthSubmit && textAuthToggle) {
  // Helper to toggle state
  const toggleAuthMode = () => {
    isSignup = !isSignup;
    if (isSignup) {
      signupFields.classList.remove('hidden');
      btnAuthSubmit.textContent = 'Sign Up';
      textAuthToggle.innerHTML = 'Already have an account? <span id="btn-auth-switch-inner" class="span">Sign In</span>';
    } else {
      signupFields.classList.add('hidden');
      btnAuthSubmit.textContent = 'Sign In';
      textAuthToggle.innerHTML = 'Don\'t have an account? <span id="btn-auth-switch-inner" class="span">Sign Up</span>';
    }
    // Re-attach listener to the new span
    const newSwitch = document.getElementById('btn-auth-switch-inner');
    if (newSwitch) {
      newSwitch.addEventListener('click', toggleAuthMode);
    }
  };

  // Initial listener
  btnAuthSwitch.addEventListener('click', toggleAuthMode);
}

// -- HANDLE AUTH SUBMIT --
if (btnAuthSubmit) {
  btnAuthSubmit.addEventListener('click', async (e) => {
    e.preventDefault();
    const email = emailInput.value;
    const password = passwordInput.value;

    if (!email || !password) {
      alert('Please enter email and password.');
      return;
    }

    try {
      if (isSignup) {
        // Sign Up Logic
        const confirmResult = confirmPasswordInput.value;
        if (password !== confirmResult) {
          alert("Passwords do not match!");
          return;
        }
        await createUserWithEmailAndPassword(auth, email, password);
        alert("Account created successfully!");
        authSection.classList.add('hidden');
      } else {
        // Login Logic
        await signInWithEmailAndPassword(auth, email, password);
        // alert("Logged in successfully!"); // Optional, maybe just close modal
        authSection.classList.add('hidden');
      }
    } catch (error) {
      console.error("Auth Error:", error);
      alert(error.message);
    }
  });
}

// -- HANDLE GOOGLE AUTH --
if (btnGoogleAuth) {
  btnGoogleAuth.addEventListener('click', async (e) => {
    e.preventDefault();
    const provider = new GoogleAuthProvider();
    try {
      await signInWithPopup(auth, provider);
      // alert("Google Sign-In successful!");
      authSection.classList.add('hidden');
    } catch (error) {
      console.error("Google Auth Error:", error);
      alert(error.message);
    }
  });
}

// -- MONITOR AUTH STATE --
onAuthStateChanged(auth, (user) => {
  const navText = btnLoginNav ? btnLoginNav.querySelector('span') : null;

  if (user) {
    console.log("User is signed in:", user.uid);
    if (navText) navText.textContent = 'Log Out';

    // Optionally unlock features or redirect
  } else {
    console.log("User is signed out");
    if (navText) navText.textContent = 'Log In';
  }
});
