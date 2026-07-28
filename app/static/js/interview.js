/**
 * interview.js — AJAX interview flow
 * Matches the professional redesigned template IDs/classes.
 */

let currentQuestion = null;
let timerInterval   = null;
let timeLeft        = 0;
let timeTaken       = 0;
let currentIndex    = 0;
let totalQuestions  = 0;
let sessionId       = 0;

document.addEventListener('DOMContentLoaded', () => {
  sessionId      = window.INTERVIEW_SESSION_ID;
  totalQuestions = window.INTERVIEW_TOTAL;
  currentIndex   = window.INTERVIEW_START_INDEX;

  loadQuestion(currentIndex);

  document.getElementById('submitBtn').addEventListener('click', submitAnswer);
  document.getElementById('skipBtn').addEventListener('click', skipQuestion);
  document.getElementById('nextBtn').addEventListener('click', handleNext);
  document.getElementById('answerInput').addEventListener('input', updateWordCount);
});

// ── Load question ─────────────────────────────────────────────
async function loadQuestion(index) {
  resetUI();
  try {
    const res  = await fetch(`/interview/api/question/${sessionId}/${index}`);
    const data = await res.json();
    if (data.done) { finishInterview(); return; }
    currentQuestion = data;
    renderQuestion(data);
    startTimer(data.time_limit);
    updateProgress(index, data.total);
  } catch (err) {
    console.error('Failed to load question:', err);
  }
}

function renderQuestion(data) {
  document.getElementById('questionText').textContent = data.text;
  document.getElementById('qNum').textContent = data.index + 1;

  const catTag  = document.getElementById('categoryTag');
  catTag.textContent = data.category;

  const diffTag = document.getElementById('difficultyTag');
  diffTag.textContent = data.difficulty;
  diffTag.className   = `tag tag-${data.difficulty.toLowerCase()}`;

  document.getElementById('answerInput').value = '';
  document.getElementById('wordCount').textContent = '0 words';
  document.getElementById('submitBtn').disabled = true;
}

// ── Timer ─────────────────────────────────────────────────────
function startTimer(seconds) {
  clearInterval(timerInterval);
  timeLeft  = seconds;
  timeTaken = 0;

  const pill = document.getElementById('timerPill');
  const text = document.getElementById('timerText');

  renderTimer(text, pill);

  timerInterval = setInterval(() => {
    timeLeft--;
    timeTaken++;
    renderTimer(text, pill);

    if (timeLeft <= 0) {
      clearInterval(timerInterval);
      pill.classList.add('expired');
      text.textContent = "Time's up";
      const ans = document.getElementById('answerInput').value.trim();
      if (ans.length > 0) submitAnswer(); else skipQuestion();
    }
  }, 1000);
}

function renderTimer(el, pill) {
  const m = Math.floor(timeLeft / 60).toString().padStart(2, '0');
  const s = (timeLeft % 60).toString().padStart(2, '0');
  el.textContent = `${m}:${s}`;
  pill.classList.toggle('warning', timeLeft <= 20 && timeLeft > 0);
}

// ── Submit ────────────────────────────────────────────────────
async function submitAnswer() {
  const answerText = document.getElementById('answerInput').value.trim();
  if (!answerText) return;
  clearInterval(timerInterval);
  setLoading(true);
  try {
    const res  = await fetch(`/interview/api/submit/${sessionId}`, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify({
        question_id: currentQuestion.id,
        answer:      answerText,
        time_taken:  timeTaken,
        q_index:     currentIndex,
      }),
    });
    const data = await res.json();
    if (data.success) {
      showFeedback(data);
      currentIndex = data.next_index;
      if (data.is_last) {
        document.getElementById('nextBtnText').textContent = 'View results';
      }
    }
  } catch (err) {
    console.error('Submit failed:', err);
  } finally {
    setLoading(false);
  }
}

function skipQuestion() {
  clearInterval(timerInterval);
  document.getElementById('answerInput').value = '[No answer provided]';
  submitAnswer();
}

// ── Feedback ──────────────────────────────────────────────────
function showFeedback(data) {
  document.getElementById('questionSection').classList.add('d-none');
  document.getElementById('feedbackSection').classList.remove('d-none');

  const score  = parseFloat(data.score) || 0;
  const numEl  = document.getElementById('scoreNum');
  numEl.textContent = score.toFixed(1);
  numEl.className   = 'score-num';
  if (score >= 7)      numEl.classList.add('good');
  else if (score >= 4) numEl.classList.add('mid');
  else                 numEl.classList.add('low');

  document.getElementById('feedbackText').textContent = data.feedback || '';

  const kwDiv = document.getElementById('keywordsMatched');
  kwDiv.innerHTML = '';
  if (data.matched_keywords && data.matched_keywords.length) {
    const lbl = document.createElement('div');
    lbl.className   = 'kw-label';
    lbl.textContent = 'Keywords matched:';
    kwDiv.appendChild(lbl);

    const wrap = document.createElement('div');
    data.matched_keywords.forEach(kw => {
      const chip = document.createElement('span');
      chip.className   = 'kw-chip';
      chip.textContent = kw;
      wrap.appendChild(chip);
    });
    kwDiv.appendChild(wrap);
  }
}

// ── Next / finish ─────────────────────────────────────────────
function handleNext() {
  if (currentIndex >= totalQuestions) { finishInterview(); return; }
  loadQuestion(currentIndex);
}

function finishInterview() {
  document.getElementById('questionSection').classList.add('d-none');
  document.getElementById('feedbackSection').classList.add('d-none');
  document.getElementById('completionSection').classList.remove('d-none');
  setTimeout(() => {
    window.location.href = `/interview/finish/${sessionId}`;
  }, 2000);
}

// ── Helpers ───────────────────────────────────────────────────
function updateProgress(index, total) {
  const pct = Math.round((index / total) * 100);
  document.getElementById('progressBar').style.width  = pct + '%';
  document.getElementById('progressPct').textContent   = pct + '% complete';
}

function updateWordCount() {
  const words = document.getElementById('answerInput').value.trim().split(/\s+/).filter(w => w).length;
  document.getElementById('wordCount').textContent  = words + (words === 1 ? ' word' : ' words');
  document.getElementById('submitBtn').disabled     = words < 3;
}

function setLoading(on) {
  document.getElementById('submitBtnText').classList.toggle('d-none', on);
  document.getElementById('submitBtnSpinner').classList.toggle('d-none', !on);
  document.getElementById('submitBtn').disabled = on;
  document.getElementById('skipBtn').disabled   = on;
}

function resetUI() {
  document.getElementById('questionSection').classList.remove('d-none');
  document.getElementById('feedbackSection').classList.add('d-none');
  document.getElementById('completionSection').classList.add('d-none');
  const pill = document.getElementById('timerPill');
  pill.classList.remove('warning', 'expired');
}
