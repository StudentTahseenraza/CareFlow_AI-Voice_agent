/** Ring and end-call tones synthesised with Web Audio, so there are no audio assets to ship. */
let ctx: AudioContext | null = null;
const audio = () => (ctx ??= new AudioContext());

function tone(freq: number, start: number, dur: number, gain = 0.05) {
  const c = audio();
  const o = c.createOscillator();
  const g = c.createGain();
  o.frequency.value = freq;
  g.gain.setValueAtTime(0, c.currentTime + start);
  g.gain.linearRampToValueAtTime(gain, c.currentTime + start + 0.02);
  g.gain.linearRampToValueAtTime(0, c.currentTime + start + dur);
  o.connect(g).connect(c.destination);
  o.start(c.currentTime + start);
  o.stop(c.currentTime + start + dur + 0.05);
}

/** Starts a repeating ring; returns a function that stops it. */
export function startRing(): () => void {
  const burst = () => {
    tone(440, 0, 0.4);
    tone(480, 0, 0.4);
    tone(440, 0.5, 0.4);
    tone(480, 0.5, 0.4);
  };
  try { audio().resume(); burst(); } catch { /* audio blocked */ }
  const id = window.setInterval(() => { try { burst(); } catch { /* */ } }, 3000);
  return () => window.clearInterval(id);
}

export function playConnected() {
  try { tone(660, 0, 0.12); tone(880, 0.12, 0.18); } catch { /* */ }
}

export function playEnded() {
  try { tone(480, 0, 0.18); tone(360, 0.2, 0.3); } catch { /* */ }
}
