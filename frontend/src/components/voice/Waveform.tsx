import { useEffect, useRef } from "react";
import type { Speaker } from "@/hooks/useVoiceCall";

const BARS = 40;
const COLORS: Record<Speaker, string> = { bot: "#46d6b8", user: "#f1ede4", none: "#243145" };

/** Draws live frequency data from the real microphone / bot audio analyser. */
export function Waveform({ getData, className }: { getData: () => { data: Uint8Array; who: Speaker }; className?: string }) {
  const ref = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = ref.current!;
    const ctx = canvas.getContext("2d")!;
    let raf = 0;
    const smooth = new Float32Array(BARS);

    const resize = () => {
      const dpr = window.devicePixelRatio || 1;
      canvas.width = canvas.clientWidth * dpr;
      canvas.height = canvas.clientHeight * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();
    window.addEventListener("resize", resize);

    const draw = () => {
      const { data, who } = getData();
      const w = canvas.clientWidth;
      const h = canvas.clientHeight;
      ctx.clearRect(0, 0, w, h);
      const gap = 4;
      const bw = (w - gap * (BARS - 1)) / BARS;
      ctx.fillStyle = COLORS[who];
      for (let i = 0; i < BARS; i++) {
        // speech energy sits in the lower bins; mirror so the shape peaks in the middle
        const idx = 2 + Math.floor((Math.abs(i - BARS / 2) / (BARS / 2)) * 48);
        const target = (data[idx] ?? 0) / 255;
        smooth[i] += (target - smooth[i]) * 0.35;
        const bh = Math.max(3, smooth[i] * h);
        const x = i * (bw + gap);
        ctx.beginPath();
        ctx.roundRect(x, (h - bh) / 2, bw, bh, bw / 2);
        ctx.fill();
      }
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", resize);
    };
  }, [getData]);

  return <canvas ref={ref} className={className} style={{ width: "100%", height: 64 }} aria-hidden />;
}
