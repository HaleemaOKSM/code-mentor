import './style.css';
import {createMentorClient, isVerifiedPass} from './backend.js';

const $ = id => document.getElementById(id);
const log = $('messages');
const synth = window.speechSynthesis;
const LANG = 'fr';
let setAvatar = () => {}, gesture = () => {}, desiredAvatar = 'idle', desiredWalk = false;
let thinking = null, sentCode = '', speechId = 0, queued = 0, online = false, chatting = false;
const busy = () => chatting || client.busy;

function animateAs(state, walk = false) {
  desiredAvatar = state; desiredWalk = walk;
  setAvatar(state, walk);
}
import('./avatar.js').then(m => {
  setAvatar = m.avatarState;
  gesture = m.playGesture || gesture;
  setAvatar(desiredAvatar, desiredWalk);
}).catch(error => {
  console.error(error);
  $('loading').textContent = 'Affichage 3D indisponible. Le chat reste utilisable.';
});

document.documentElement.lang = 'fr';
$('question').placeholder = 'Pose ta question au mentor…';
const codeBox = document.createElement('textarea');
codeBox.id = 'code';
codeBox.placeholder = 'Colle ton code Python ici (facultatif)';
codeBox.spellcheck = false;
codeBox.style.cssText = 'flex:0 0 100%;grid-column:1/-1;width:100%;height:120px;box-sizing:border-box;padding:10px;border:1px solid #c5cbe0;border-radius:10px;background:#1e2430;color:#f1f3f8;font:13px/1.5 monospace';
$('composer').style.flexWrap = 'wrap';
$('composer').prepend(codeBox);
$('notice').hidden = true;

function scroll() { log.scrollTop = log.scrollHeight; }
// Everything is inserted as plain text, never as HTML.
function add(parent, tag, text = '') {
  const node = document.createElement(tag);
  node.textContent = text;
  parent.append(node);
  return node;
}
function bubble(role) {
  const article = add(log, 'article');
  article.className = 'message ' + role;
  add(article, 'div', role === 'user' ? 'Toi' : 'Mentor').className = 'message-label';
  const box = add(article, 'div');
  box.className = 'bubble';
  return box;
}
function block(parent) {
  const pre = add(parent, 'pre');
  pre.style.overflow = 'auto';
  pre.style.maxHeight = '220px';
  return pre;
}
function sync() {
  $('send').disabled = busy() || !$('question').value.trim();
}
function endThinking() {
  thinking?.parentElement.remove();
  thinking = null;
}

function renderMarkdown(parent, markdown) {
  let line = null, list = null;
  const tokens = (markdown || '').split(/(```[\s\S]*?```|`[^`]+`)/g);
  tokens.forEach((token, i) => {
    if (i % 2) { // code
      const fenced = token.startsWith('```');
      if (fenced || token.includes('\n')) {
        const code = fenced ? token.slice(3, -3).replace(/^[\w+-]*\n/, '') : token.slice(1, -1);
        block(parent).textContent = code.trim();
        line = list = null;
      } else {
        line = line || add(parent, 'div');
        add(line, 'code', token.slice(1, -1));
      }
      return;
    }
    token.split('\n').forEach((text, j) => {
      if (j > 0) line = null;
      if (!text.trim()) return;
      if (!line) {
        const title = text.match(/^\s*#{1,6}\s+(.*)/);
        const item = text.match(/^\s*(?:[-*]|(\d+)\.)\s+(.*)/);
        if (item) {
          const tag = item[1] ? 'OL' : 'UL';
          if (list?.tagName !== tag) list = add(parent, tag.toLowerCase());
          line = add(list, 'li');
          if (item[1]) line.value = Number(item[1]);
          text = item[2];
        } else {
          list = null;
          line = add(parent, title ? 'h4' : 'div');
          if (title) text = title[1];
        }
      }
      text.split(/\*\*(.+?)\*\*/g).forEach((part, k) => {
        if (part) add(line, k % 2 ? 'strong' : 'span', part);
      });
    });
  });
}

// Voice
function stopSpeech() {
  speechId++;
  queued = 0;
  synth?.cancel();
}
function speak(markdown, move) {
  const text = (markdown || '')
    .replace(/```[\s\S]*?```/g, ' Le code est affiché à l’écran. ')
    .replace(/`[^`]*\n[^`]*`/g, ' Le code est affiché à l’écran. ')
    .replace(/[`*#]/g, '')
    .replace(/\s+/g, ' ')
    .trim();
  if (!text || !synth) { if (!busy()) animateAs('idle'); return; }
  const id = speechId;
  const female = /female|hortense|denise|amelie|julie|salma/i;
  const male = /\bmale\b|paul|henri|claude|thomas/i;
  const isMale = $('mentor-male')?.getAttribute('aria-pressed') === 'true';
  const matching = synth.getVoices().filter(v => v.lang.toLowerCase().startsWith(LANG));
  const voice = matching.find(v => isMale
    ? male.test(v.name) && !female.test(v.name)
    : female.test(v.name)) || matching[0];
  const walk = text.split(' ').length >= 10;
  // Short pieces: some browsers cut off long utterances.
  const chunks = text.match(/.{1,180}(?:[.!?](?=\s|$)|\s|$)/g) || [text];
  chunks.forEach((chunk, i) => {
    const utterance = new SpeechSynthesisUtterance(chunk.trim());
    utterance.lang = voice?.lang || 'fr-FR';
    if (voice) utterance.voice = voice;
    utterance.rate = .94;
    queued++;
    utterance.onstart = () => {
      if (id !== speechId) return;
      animateAs('speaking', walk);
      if (i === 0 && move === 'point') gesture('Mentor_Pointing');
    };
    utterance.onend = utterance.onerror = () => {
      if (id !== speechId) return;
      if (--queued === 0) animateAs(busy() ? 'thinking' : 'idle');
    };
    synth.speak(utterance);
  });
}
// Backend events
function onEvent(e) {
  if (e.type === 'status') {
    if (e.state === 'thinking') {
      if (!queued) animateAs('thinking');
    } else if (e.state === 'idle') {
      endThinking();
      if (!queued) animateAs('idle');
      sync();
    }
    return;
  }
  if (e.type === 'tool_result' && (e.tool !== 'classify_defect' || !e.data?.label || e.data.label === 'unavailable')) return;
  endThinking();
  const box = bubble('assistant');
  if (e.type === 'tool_result') {
    add(box, 'small', `Défaut prédit : ${e.data.label} (confiance ${e.data.confidence})`);
  } else if (e.type === 'message') {
      renderMarkdown(box, e.display_md);
    if (e.highlight_lines?.length && sentCode) {
      const pre = block(box);
      sentCode.split('\n').forEach((line, i) => {
        const row = add(pre, 'div', `${i + 1}  ${line}`);
        if (e.highlight_lines.includes(i + 1)) row.style.background = 'rgba(255,200,0,.35)';
      });
    }
    if (e.sources?.length) add(box, 'small', 'Sources : ' + e.sources.map(s => s.id || s).join(', '));
    speak(e.display_md || e.speech, e.gesture);
  } else if (e.type === 'test_report') {
    const details = add(box, 'details');
    add(details, 'summary', !e.executed ? 'Tests non exécutés'
      : `${isVerifiedPass(e) ? 'Tests réussis' : 'Résultat des tests'} : ${e.passed} réussis, ${e.failed} échoués`);
    block(details).textContent = e.log || '';
    if (e.sha256) add(details, 'small', 'sha256 ' + e.sha256).style.wordBreak = 'break-all';
  } else if (e.type === 'fix') {
    if (e.skipped) add(box, 'div', 'Pas de correction : ' + e.reason);
    else {
      add(box, 'div', 'Correction proposée (voir le résultat des tests) :');
      const pre = block(box);
      for (const line of (e.diff || '').split('\n')) {
        const row = add(pre, 'div', line);
        if (line.startsWith('+')) row.style.color = 'green';
        if (line.startsWith('-')) row.style.color = 'crimson';
      }
    }
  }
  scroll();
}

const client = createMentorClient({
  onEvent,
  onConnection(state) {
    online = state === 'open';
    if (!online) {
      console.warn('Backend connection:', state);
      if (!chatting) { endThinking(); if (!queued) animateAs('idle'); }
    }
    queueMicrotask(sync);
  }
});

// Question without code
async function chat(question) {
  chatting = true;
  sync();
  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({question, code: '', lang: LANG})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(JSON.stringify(data));
    console.log('Chat reply:', data);
    const events = Array.isArray(data) ? data : data.events || [data];
    chatting = false;
    let shown = false;
    for (const item of events) {
      const text = item.display_md || item.answer || item.speech;
      if (!text) continue;
      shown = true;
      onEvent({...item, type: 'message', display_md: text, speech: item.speech || text});
    }
    if (!shown) throw new Error('Unknown reply format');
  } catch (error) {
    console.error('Chat error:', error);
    endThinking();
    add(bubble('assistant'), 'span', 'Je n’ai pas pu répondre. Réessaie.');
    animateAs('idle');
  } finally {
    chatting = false;
    endThinking();
    sync();
    scroll();
  }
}

function send() {
  const question = $('question').value.trim();
  if (!question || busy()) return;
  const code = codeBox.value.trim() ? codeBox.value : '';
  stopSpeech();
  sentCode = code;
  if (code && (!online || !client.submit(code, question, LANG))) return;
  const mine = bubble('user');
  if (code) block(mine).textContent = code;
  add(mine, 'span', question);
  thinking = bubble('assistant');
  thinking.textContent = 'Réflexion…';
  $('question').value = '';
  codeBox.value = '';
  animateAs('thinking');
  if (!code) chat(question);
  sync();
  scroll();
}

$('composer').addEventListener('submit', e => { e.preventDefault(); send(); });
$('question').addEventListener('input', sync);
$('question').addEventListener('keydown', e => {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    send();
  }
});
window.addEventListener('pagehide', stopSpeech);
synth?.getVoices();
sync();