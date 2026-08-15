/* ============================================================
   落地页 — 八卦动态渲染 Canvas
   支持动画阶段：idle (轮廓) / spinning (填充+高速旋转) / done (完全填充)
   ============================================================ */
import { useRef, useEffect, useCallback } from 'react';

const trigrams = ['☰', '☱', '☲', '☳', '☴', '☵', '☶', '☷'];
const trigramNames = ['乾', '兑', '离', '震', '巽', '坎', '艮', '坤'];
const solarTerms = [
  '冬至', '小寒', '大寒', '立春', '雨水', '惊蛰', '春分', '清明', '谷雨',
  '立夏', '小满', '芒种', '夏至', '小暑', '大暑', '立秋', '处暑', '白露',
  '秋分', '寒露', '霜降', '立冬', '小雪', '大雪',
];
const directions8 = ['南', '东南', '东', '东北', '北', '西北', '西', '西南'];
const diZhi = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥'];

/* 与入口页设计稿保持一致，画布按固定逻辑尺寸绘制 */
const DESIGN_W = 1920;
const DESIGN_H = 1080;

interface Particle {
  baseAng: number; baseRad: number; r: number; sp: number;
  dir: number; alpha: number; pulse: number;
}
interface Star { x: number; y: number; r: number; phase: number; speed: number; }
interface HexLine { ang: number; rad: number; r: number; phase: number; }

export type AnimationPhase = 'idle' | 'spinning' | 'done';

interface BaguaCanvasProps {
  animationPhase: AnimationPhase;
}

export default function BaguaCanvas({ animationPhase }: BaguaCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const animRef = useRef<number>(0);

  /* ---- 可变动画状态（通过 ref 传递到 requestAnimationFrame 闭包） ---- */
  const phaseRef = useRef<AnimationPhase>(animationPhase);
  const fillProgressRef = useRef(0);
  const spinStartRef = useRef(0);

  useEffect(() => {
    phaseRef.current = animationPhase;
    if (animationPhase === 'spinning') {
      spinStartRef.current = 0; // 首帧时初始化
    }
    if (animationPhase === 'idle') {
      fillProgressRef.current = 0;
    }
  }, [animationPhase]);

  const draw = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dpr = window.devicePixelRatio || 1;
    const W = canvas.width = DESIGN_W * dpr;
    const H = canvas.height = DESIGN_H * dpr;
    canvas.style.width = DESIGN_W + 'px';
    canvas.style.height = DESIGN_H + 'px';
    const cx = W / 2, cy = H / 2;
    const R = Math.min(W, H) * 0.20;

    /* ---- static data ---- */
    const stars: Star[] = Array.from({ length: 180 }, () => ({
      x: Math.random() * W, y: Math.random() * H,
      r: (0.4 + Math.random() * 1.2) * dpr,
      phase: Math.random() * Math.PI * 2,
      speed: 0.01 + Math.random() * 0.03,
    }));
    const hexLines: HexLine[] = Array.from({ length: 10 }, () => ({
      ang: Math.random() * Math.PI * 2,
      rad: R * 1.3 + Math.random() * R * 0.8,
      r: (0.6 + Math.random() * 1.5) * dpr,
      phase: Math.random() * Math.PI * 2,
    }));
    const particles: Particle[] = Array.from({ length: 72 }, () => {
      const ang = Math.random() * Math.PI * 2;
      return {
        baseAng: ang,
        baseRad: R * 0.9 + Math.random() * R * 2.5,
        r: (1 + Math.random() * 2.5) * dpr,
        sp: (0.15 + Math.random() * 0.5) * dpr,
        dir: Math.random() > 0.5 ? 1 : -1,
        alpha: 0.3 + Math.random() * 0.7,
        pulse: Math.random() * Math.PI * 2,
      };
    });

    let rotation = 0;
    let taijiRotation = 0;
    let tick = 0;

    function drawTaijiCore(tr: number, dpr: number, fillAlpha: number) {
      const ctxCur = ctx!;

      /* ---- 填充（alpha 控制透明度） ---- */
      if (fillAlpha > 0.001) {
        ctxCur.save();
        ctxCur.globalAlpha = fillAlpha;

        // 阳（白） — 左半
        ctxCur.beginPath();
        ctxCur.moveTo(0, -tr);
        ctxCur.arc(0, 0, tr, -Math.PI / 2, Math.PI / 2, true);
        ctxCur.closePath();
        ctxCur.fillStyle = '#FFFFFF';
        ctxCur.fill();

        // 阴（黑） — 右半
        ctxCur.beginPath();
        ctxCur.moveTo(0, -tr);
        ctxCur.arc(0, 0, tr, -Math.PI / 2, Math.PI / 2, false);
        ctxCur.closePath();
        ctxCur.fillStyle = '#000000';
        ctxCur.fill();

        // 上方小鱼眼（黑色区域中的白色）
        ctxCur.beginPath();
        ctxCur.arc(0, tr / 2, tr / 2, 0, Math.PI * 2, false);
        ctxCur.fillStyle = '#FFFFFF';
        ctxCur.fill();

        // 下方小鱼眼（白色区域中的黑色）
        ctxCur.beginPath();
        ctxCur.arc(0, -tr / 2, tr / 2, 0, Math.PI * 2, false);
        ctxCur.fillStyle = '#000000';
        ctxCur.fill();

        // 鱼眼中的小点
        ctxCur.beginPath();
        ctxCur.arc(0, -tr / 2, tr * 0.13, 0, Math.PI * 2, false);
        ctxCur.fillStyle = '#FFFFFF';
        ctxCur.fill();

        ctxCur.beginPath();
        ctxCur.arc(0, tr / 2, tr * 0.13, 0, Math.PI * 2, false);
        ctxCur.fillStyle = '#000000';
        ctxCur.fill();

        ctxCur.restore();
      }

      /* ---- 轮廓线（始终绘制） ---- */
      const strokeColor = fillAlpha > 0.5
        ? `rgba(255,255,255,${0.85 * (1 - (fillAlpha - 0.5) * 2)})`
        : 'rgba(255,255,255,0.85)';
      const lineW = 1.2 * dpr;

      // 外圈
      ctxCur.beginPath();
      ctxCur.arc(0, 0, tr, 0, Math.PI * 2, false);
      ctxCur.strokeStyle = strokeColor;
      ctxCur.lineWidth = lineW;
      ctxCur.stroke();

      // S 曲线：上半（顶部 → 中心，向右弯）
      ctxCur.beginPath();
      ctxCur.arc(0, -tr / 2, tr / 2, -Math.PI / 2, Math.PI / 2, false);
      ctxCur.strokeStyle = strokeColor;
      ctxCur.lineWidth = lineW;
      ctxCur.stroke();

      // S 曲线：下半（中心 → 底部，向左弯）
      ctxCur.beginPath();
      ctxCur.arc(0, tr / 2, tr / 2, -Math.PI / 2, Math.PI / 2, true);
      ctxCur.strokeStyle = strokeColor;
      ctxCur.lineWidth = lineW;
      ctxCur.stroke();

      // 小鱼眼轮廓
      ctxCur.beginPath();
      ctxCur.arc(0, -tr / 2, tr / 2, 0, Math.PI * 2, false);
      ctxCur.strokeStyle = strokeColor;
      ctxCur.lineWidth = lineW;
      ctxCur.stroke();

      ctxCur.beginPath();
      ctxCur.arc(0, tr / 2, tr / 2, 0, Math.PI * 2, false);
      ctxCur.strokeStyle = strokeColor;
      ctxCur.lineWidth = lineW;
      ctxCur.stroke();

      // 小点轮廓
      ctxCur.beginPath();
      ctxCur.arc(0, -tr / 2, tr * 0.13, 0, Math.PI * 2, false);
      ctxCur.strokeStyle = strokeColor;
      ctxCur.lineWidth = lineW * 0.7;
      ctxCur.stroke();

      ctxCur.beginPath();
      ctxCur.arc(0, tr / 2, tr * 0.13, 0, Math.PI * 2, false);
      ctxCur.strokeStyle = strokeColor;
      ctxCur.lineWidth = lineW * 0.7;
      ctxCur.stroke();
    }

    function loop() {
      tick++;

      /* ---- 更新动画状态 ---- */
      if (phaseRef.current === 'spinning') {
        if (spinStartRef.current === 0) {
          spinStartRef.current = performance.now();
        }
        const elapsed = performance.now() - spinStartRef.current;
        fillProgressRef.current = Math.min(1, elapsed / 1000);
      } else if (phaseRef.current === 'done') {
        fillProgressRef.current = 1;
      }

      ctx!.clearRect(0, 0, W, H);

      /* glow bg */
      const grad = ctx!.createRadialGradient(cx, cy, R * 0.2, cx, cy, R * 3);
      grad.addColorStop(0, 'rgba(155,111,208,0.25)');
      grad.addColorStop(0.35, 'rgba(107,63,160,0.14)');
      grad.addColorStop(0.7, 'rgba(60,30,90,0.06)');
      grad.addColorStop(1, 'rgba(0,0,0,0)');
      ctx!.fillStyle = grad;
      ctx!.fillRect(0, 0, W, H);

      /* stars */
      for (const s of stars) {
        const tw = Math.sin(tick * s.speed + s.phase) * 0.5 + 0.5;
        ctx!.beginPath();
        ctx!.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx!.fillStyle = `rgba(255,255,255,${0.06 + tw * 0.3})`;
        ctx!.fill();
      }

      /* hex dots */
      for (const h of hexLines) {
        const rad = h.rad + Math.sin(tick * 0.01 + h.phase) * R * 0.15;
        const x = cx + Math.cos(h.ang + tick * 0.002) * rad;
        const y = cy + Math.sin(h.ang + tick * 0.002) * rad;
        const a = 0.4 + Math.sin(tick * 0.04 + h.phase) * 0.4;
        ctx!.save();
        ctx!.translate(x, y);
        ctx!.rotate(h.ang + Math.PI / 2);
        ctx!.fillStyle = `rgba(232,193,112,${a})`;
        ctx!.beginPath();
        ctx!.arc(0, 0, h.r, 0, Math.PI * 2);
        ctx!.fill();
        ctx!.restore();
      }

      /* compass rings */
      ctx!.save(); ctx!.translate(cx, cy);
      /* Layer 1: 24 solar terms */
      ctx!.rotate(rotation * 0.1);
      ctx!.beginPath(); ctx!.arc(0, 0, R * 1.38, 0, Math.PI * 2);
      ctx!.strokeStyle = 'rgba(232,193,112,0.5)'; ctx!.lineWidth = 2 * dpr; ctx!.stroke();
      ctx!.beginPath(); ctx!.arc(0, 0, R * 1.31, 0, Math.PI * 2);
      ctx!.strokeStyle = 'rgba(232,193,112,0.25)'; ctx!.lineWidth = 1 * dpr; ctx!.stroke();
      ctx!.font = `${R * 0.075}px "SimSun","STSong",serif`;
      ctx!.textAlign = 'center'; ctx!.textBaseline = 'middle';
      for (let i = 0; i < 24; i++) {
        const a = ((i - 12) / 24) * Math.PI * 2;
        const tx = Math.cos(a) * R * 1.345, ty = Math.sin(a) * R * 1.345;
        ctx!.fillStyle = 'rgba(232,193,112,0.85)';
        ctx!.fillText(solarTerms[i], tx, ty);
        ctx!.beginPath();
        ctx!.moveTo(Math.cos(a) * R * 1.31, Math.sin(a) * R * 1.31);
        ctx!.lineTo(Math.cos(a) * R * 1.38, Math.sin(a) * R * 1.38);
        ctx!.strokeStyle = 'rgba(232,193,112,0.4)'; ctx!.lineWidth = 0.8 * dpr; ctx!.stroke();
      }
      ctx!.restore();

      /* Layer 2: 8 directions */
      ctx!.save(); ctx!.translate(cx, cy); ctx!.rotate(rotation * 0.2);
      ctx!.beginPath(); ctx!.arc(0, 0, R * 1.22, 0, Math.PI * 2);
      ctx!.strokeStyle = 'rgba(232,193,112,0.45)'; ctx!.lineWidth = 2 * dpr; ctx!.stroke();
      ctx!.font = `${R * 0.10}px "SimSun","STSong",serif`;
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * Math.PI * 2 - Math.PI / 2;
        ctx!.fillStyle = 'rgba(232,193,112,0.9)';
        ctx!.fillText(directions8[i], Math.cos(a) * R * 1.185, Math.sin(a) * R * 1.185);
      }
      ctx!.restore();

      /* Layer 3: 12 earthly branches */
      ctx!.save(); ctx!.translate(cx, cy); ctx!.rotate(rotation * 0.35);
      ctx!.beginPath(); ctx!.arc(0, 0, R * 1.08, 0, Math.PI * 2);
      ctx!.strokeStyle = 'rgba(232,193,112,0.38)'; ctx!.lineWidth = 1.2 * dpr; ctx!.stroke();
      ctx!.font = `${R * 0.068}px "SimSun","STSong",serif`;
      ctx!.fillStyle = 'rgba(232,193,112,0.78)';
      for (let i = 0; i < 12; i++) {
        const a = ((i * 2 - 12) / 24) * Math.PI * 2;
        ctx!.fillText(diZhi[i], Math.cos(a) * R * 1.04, Math.sin(a) * R * 1.04);
      }
      ctx!.fillStyle = 'rgba(232,193,112,0.55)'; ctx!.font = `${R * 0.06}px "SimSun","STSong",serif`;
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * Math.PI * 2 - Math.PI / 2;
        ctx!.fillText(trigramNames[i], Math.cos(a) * R * 1.02, Math.sin(a) * R * 1.02);
      }
      ctx!.restore();

      /* Layer 4: bagua symbols */
      ctx!.save(); ctx!.translate(cx, cy); ctx!.rotate(rotation * 0.4);
      const octR = R * 0.88;
      ctx!.beginPath(); ctx!.arc(0, 0, octR, 0, Math.PI * 2);
      ctx!.strokeStyle = 'rgba(232,193,112,0.35)'; ctx!.lineWidth = 1.5 * dpr; ctx!.stroke();
      ctx!.font = `${R * 0.22}px "SimSun","STSong",serif`;
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * Math.PI * 2 - Math.PI / 2;
        const x = Math.cos(a) * R * 0.80, y = Math.sin(a) * R * 0.80;
        ctx!.save(); ctx!.translate(x, y); ctx!.rotate(a + Math.PI / 2);
        ctx!.fillStyle = 'rgba(232,193,112,0.9)';
        ctx!.fillText(trigrams[i], 0, 0);
        ctx!.restore();
      }
      for (let i = 0; i < 8; i++) {
        const a = (i / 8) * Math.PI * 2 + Math.PI / 8 - Math.PI / 2;
        ctx!.beginPath();
        ctx!.moveTo(Math.cos(a) * octR, Math.sin(a) * octR);
        ctx!.lineTo(Math.cos(a) * R * 0.58, Math.sin(a) * R * 0.58);
        ctx!.strokeStyle = 'rgba(232,193,112,0.25)'; ctx!.lineWidth = 0.8 * dpr; ctx!.stroke();
      }
      ctx!.restore();

      /* inner rings */
      ctx!.save(); ctx!.translate(cx, cy); ctx!.rotate(-rotation * 0.1);
      for (const rr of [0.78, 0.70, 0.62]) {
        ctx!.beginPath(); ctx!.arc(0, 0, R * rr, 0, Math.PI * 2);
        ctx!.strokeStyle = `rgba(232,193,112,0.15)`; ctx!.lineWidth = 0.7 * dpr; ctx!.stroke();
      }
      ctx!.restore();

      /* ---- Taiji 核心（使用独立的 taijiRotation） ---- */
      const tr = R * 0.5;
      ctx!.save(); ctx!.translate(cx, cy); ctx!.rotate(taijiRotation);
      drawTaijiCore(tr, dpr, fillProgressRef.current);
      ctx!.restore();

      /* golden particles */
      for (const p of particles) {
        p.baseAng += (p.sp * 0.003) * p.dir;
        const rad = p.baseRad + Math.sin(tick * 0.006 + p.pulse) * R * 0.12;
        const x = cx + Math.cos(p.baseAng) * rad, y = cy + Math.sin(p.baseAng) * rad;
        const a = p.alpha * (0.55 + Math.sin(tick * 0.025 + p.pulse) * 0.45);
        ctx!.beginPath(); ctx!.arc(x, y, p.r, 0, Math.PI * 2);
        ctx!.fillStyle = `rgba(232,193,112,${a})`;
        ctx!.fill();
      }

      /* ---- 更新旋转速度 ---- */
      rotation += 0.003;

      // 太极核心旋转速度：spinning 时约 3 转/秒，否则正常慢速
      if (phaseRef.current === 'spinning') {
        taijiRotation += 0.314; // ≈ 3 转/秒 @60fps
      } else {
        taijiRotation += 0.003;
      }

      animRef.current = requestAnimationFrame(loop);
    }

    animRef.current = requestAnimationFrame(loop);

    return () => {
      cancelAnimationFrame(animRef.current);
    };
  }, []);

  useEffect(() => {
    const cleanup = draw();
    return () => { if (cleanup) cleanup(); };
  }, [draw]);

  return (
    <canvas
      ref={canvasRef}
      style={{
        position: 'absolute',
        inset: 0,
        width: DESIGN_W,
        height: DESIGN_H,
        zIndex: 1,
      }}
    />
  );
}
