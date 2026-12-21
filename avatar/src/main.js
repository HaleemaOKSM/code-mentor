import './style.css';
import {models, answer, speechChunks} from './api.js';

const $ = id => document.getElementById(id);
const log = $('messages');
const synth = window.speechSynthesis;
let setAvatar = () => {}, desiredAvatar = 'idle', desiredWalk = false;
let history = [], pending = null, selectedModel = '', connecting = false;
let speechId = 0, activeUtterance = null, primeUtterance = null;

function animateAs(state,walk=false) {
  desiredAvatar = state;desiredWalk=walk;
  setAvatar(state,walk);
}
import('./avatar.js').then(m => {
  setAvatar = m.avatarState;
  setAvatar(desiredAvatar,desiredWalk);
}).catch(error => {
  console.error(error);
  $('loading').textContent = '3D rendering unavailable. You can still use the chat.';
});

function notice(text = '') {
  $('notice').textContent = text;
  $('notice').hidden = !text;
}
function scroll() { log.scrollTop = log.scrollHeight; }
function sync() {
  $('send').disabled = !!pending || connecting || !$('question').value.trim();
}

// Use the same preferred local model as before, or the first installed model.
async function connect() {
  connecting = true;
  sync();
  try {
    const installed = await models();
    selectedModel = installed.includes('llama3.2:1b') ? 'llama3.2:1b' : installed[0] || '';
    if (!selectedModel) throw new Error('No local model is installed.');
    notice();
    return true;
  } catch (error) {
    selectedModel = '';
    notice('Ollama unavailable. Start Ollama and run ollama pull llama3.2:1b, then send again.');
    console.error(error);
    return false;
  } finally {
    connecting = false;
    sync();
  }
}

function fillBubble(bubble, text) {
  // Display model output as text, never as executable HTML.
  const parts = text.split(/```/);
  for (let i = 0; i < parts.length; i++) {
    if (i % 2 === 0) {
      const span = document.createElement('span');
      span.textContent = parts[i];
      bubble.append(span);
    } else {
      let content = parts[i], language = 'code';
      const newline = content.indexOf('\n');
      if (newline >= 0 && /^[\w#+.-]*$/.test(content.slice(0, newline).trim())) {
        language = content.slice(0, newline).trim() || 'code';
        content = content.slice(newline + 1);
      }
      const tag = document.createElement('span');
      tag.className = 'code-lang';
      tag.textContent = language;
      const pre = document.createElement('pre');
      const code = document.createElement('code');
      code.textContent = content.trimEnd();
      pre.append(code);
      bubble.append(tag, pre);
    }
  }
}
function message(role, text, thinking = false) {
  const el = document.createElement('article');
  el.className = 'message ' + role + (thinking ? ' thinking' : '');
  const label = document.createElement('div');
  label.className = 'message-label';
  label.textContent = role === 'user' ? 'You' : 'Mentor';
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  fillBubble(bubble, text);
  el.append(label, bubble);
  log.append(el);
  scroll();
  return el;
}

function stopSpeech() {
  speechId++;
  if (synth) synth.cancel();
  activeUtterance = null;
  primeUtterance = null;
  animateAs(pending ? 'thinking' : 'idle');
}

// Prime speech on the actual Send gesture, BEFORE waiting for Ollama.
// This helps browsers that restrict speech until user interaction.
// The silent utterance is never used to animate the avatar.
function primeSpeech() {
  if (!synth || !window.SpeechSynthesisUtterance) return;
  try {
    synth.resume();
    const utterance = new SpeechSynthesisUtterance('Ready');
    utterance.volume = 0;
    utterance.rate = 2;
    primeUtterance = utterance;
    const clear = () => { if (primeUtterance === utterance) primeUtterance = null; };
    utterance.onend = clear;
    utterance.onerror = clear;
    synth.speak(utterance);
  } catch (error) { console.warn('Voice preparation:', error); }
}
function langFor(text) {
  if (/[\u0600-\u06ff]/.test(text)) return 'ar';
  if (/\b(bonjour|vous|pourquoi|voici|exemple|dans|avec|est|sont|une|fonction)\b/i.test(text) &&
      /\b(les|des|une|dans|avec|est|pour|vous)\b/i.test(text)) return 'fr';
  return 'en';
}
function speak(text) {
  if (!synth || !window.SpeechSynthesisUtterance) {
    notice('Voice is not available in this browser. Try Chrome or Edge.');
    animateAs('idle');
    return;
  }
  const chunks = speechChunks(text);
  if (!chunks.length) { animateAs('idle'); return; }
  const id = speechId;
  let index = 0;
  const language = langFor(text);
  const matching = synth.getVoices().filter(v => v.lang.toLowerCase().startsWith(language));
  const canWalk = text.trim().split(/\s+/).length >= 28;
  const female = /female|zira|samantha|aria|jenny|hazel|hortense|denise|amelie|salma|hoda/i;
  const male = /\bmale\b|david|mark|james|guy|george|thomas|henri|paul|hicham|naayf|ryan/i;
  function finish() {
    if (id !== speechId) return;
    activeUtterance = null;
    animateAs(pending ? 'thinking' : 'idle');
  }
  function next() {
    if (id !== speechId) return;
    if (index >= chunks.length) { finish(); return; }
    const utterance = new SpeechSynthesisUtterance(chunks[index++]);
    activeUtterance = utterance;
    const isMale=$('mentor-male')?.getAttribute('aria-pressed')==='true';
    const voice = matching.find(v => isMale ? male.test(v.name)&&!female.test(v.name) : female.test(v.name)) || matching[0];
    utterance.lang = voice?.lang || {en:'en-US', fr:'fr-FR', ar:'ar-SA'}[language];
    if (voice) utterance.voice = voice;
    utterance.rate = .94;
    utterance.onstart = () => { if (id === speechId) animateAs('speaking',canWalk); };
    utterance.onend = next;
    utterance.onerror = e => {
      if (id !== speechId) return;
      finish();
      if (!['canceled', 'interrupted'].includes(e.error)) notice('Voice failed to play: ' + e.error + '. Check your browser audio and installed voices.');
    };
    try { synth.resume(); synth.speak(utterance); }
    catch (error) { finish(); notice('Voice could not start: ' + error.message); }
  }
  // The answer automatically enters the speech queue. No Listen button.
  next();
}

async function send() {
  const text = $('question').value.trim();
  if (!text || pending || connecting) return;
  stopSpeech();
  primeSpeech(); // stays inside the user's Send/Enter handler
  notice();
  if (!selectedModel && !(await connect())) return;

  const entry = {role: 'user', content: text};
  message('user', text);
  $('question').value = '';
  const thinking = message('assistant', 'Thinking…', true);
  const controller = new AbortController();
  pending = controller;
  animateAs('thinking');
  sync();
  try {
    const result = await answer(selectedModel, [...history.slice(-20), entry], controller.signal);
    if (pending !== controller) return;
    history.push(entry, {role:'assistant', content: result});
    thinking.remove();
    message('assistant', result);
    pending = null;
    animateAs('idle');
    speak(result); // Automatic speech as soon as the response arrives.
  } catch (error) {
    if (pending !== controller) return;
    pending = null;
    selectedModel = '';
    stopSpeech();
    if (error.name !== 'AbortError') {
      notice('Could not get an answer: ' + error.message + '. Send again to reconnect.');
      if (!$('question').value.trim()) $('question').value = text;
    }
  } finally {
    thinking.remove();
    sync();
    scroll();
  }
}

$('composer').addEventListener('submit', e => { e.preventDefault(); send(); });
$('question').addEventListener('input', sync);
$('question').addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    send();
  }
});
window.addEventListener('pagehide', () => {
  if (pending) { pending.abort(); pending = null; }
  stopSpeech();
});
if (synth) synth.getVoices();
sync();
connect();
