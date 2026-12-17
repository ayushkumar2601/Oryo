"use client";

import * as React from "react";

interface TearItem {
  x: number;
  y: number;
  radius: number;
  startSec: number;
  durationSec: number;
}

interface TearShaderCanvasProps {
  mode: "hero" | "night";
  topTextureUrl: string;
  underTextureUrl: string;
  handTextureUrl?: string;
  placeholderUrl?: string;
  className?: string;
  onFirstInteract?: () => void;
  children?: React.ReactNode;
}

const MAX_TEARS = 18;

const VERT_SRC = `
attribute vec2 aPos;
varying vec2 vUv;
void main() {
  vUv = aPos * 0.5 + 0.5;
  gl_Position = vec4(aPos, 0.0, 1.0);
}
`;

const FRAG_SRC = `
precision highp float;

varying vec2 vUv;

uniform vec2 uResolution;
uniform float uTime;
uniform float uOpen;
uniform float uMode; // 0.0 = hero, 1.0 = night
uniform float uHasHand;
uniform vec2 uPointer;
uniform float uPointerActive;
uniform vec4 uTears[${MAX_TEARS}]; // x, y, radius, normLife (<=0 inactive)

uniform sampler2D uSky;
uniform sampler2D uUnder;
uniform sampler2D uHand;
uniform vec2 uSkySize;
uniform vec2 uUnderSize;

float hash(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash(i);
  float b = hash(i + vec2(1.0, 0.0));
  float c = hash(i + vec2(0.0, 1.0));
  float d = hash(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm3(vec2 p) {
  float v = 0.0;
  float a = 0.5;
  for (int i = 0; i < 3; i++) {
    v += a * (noise(p) * 2.0 - 1.0);
    p *= 2.03;
    a *= 0.5;
  }
  return v;
}

float smin(float a, float b, float k) {
  float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
  return mix(b, a, h) - k * h * (1.0 - h);
}

float smax(float a, float b, float k) {
  return -smin(-a, -b, k);
}

vec2 coverUv(vec2 uv, vec2 res, vec2 imgSize, float zoom, vec2 offset) {
  float viewAspect = res.x / max(res.y, 1.0);
  float imgAspect = imgSize.x / max(imgSize.y, 1.0);
  vec2 scale = vec2(1.0);
  if (viewAspect > imgAspect) {
    scale.y = imgAspect / viewAspect;
  } else {
    scale.x = viewAspect / imgAspect;
  }
  vec2 centered = (uv - 0.5) * scale / zoom + 0.5 + offset;
  return clamp(centered, 0.001, 0.999);
}

float computeField(vec2 p, float aspect) {
  float f = -1.0;

  if (uMode < 0.5) {
    if (uOpen > 0.001) {
      vec2 holeCenter = vec2(0.0, -0.03);
      vec2 q = (p - holeCenter) / vec2(0.86, 1.0);
      float baseR = 0.235 * max(uOpen, 0.0);
      float lowNoise = 0.08 * fbm3(p * 3.8 + vec2(1.7, -2.3));
      f = baseR - length(q) + lowNoise;
    }
  } else {
    float baseX = mix(0.58 * aspect, 0.10 * aspect, clamp(uOpen, 0.0, 1.0));
    float slanted = baseX - 0.08 * p.y;
    float splitNoise = 0.17 * fbm3(vec2(p.y * 2.4, 3.1));
    f = (p.x - slanted) + splitNoise;
  }

  for (int i = 0; i < ${MAX_TEARS}; i++) {
    vec4 t = uTears[i];
    if (t.z > 0.0 && t.w >= 0.0 && t.w < 1.0) {
      float life = t.w;
      float grow = smoothstep(0.0, 0.07, life);
      float fade = 1.0 - smoothstep(0.07, 1.0, life);
      float r = t.z * grow * fade;
      if (r > 0.001) {
        float circle = r - length(p - t.xy);
        f = smax(f, circle, 0.045);
      }
    }
  }

  if (uPointerActive > 0.5) {
    float liveCircle = 0.075 - length(p - uPointer);
    f = smax(f, liveCircle, 0.045);
  }

  float edgeNoise =
    0.05 * (noise(p * 13.0) * 2.0 - 1.0) +
    0.022 * (noise(p * 42.0 + 7.3) * 2.0 - 1.0) +
    0.006 * (noise(p * 120.0 + 19.1) * 2.0 - 1.0);

  return f + edgeNoise;
}

void main() {
  float aspect = uResolution.x / max(uResolution.y, 1.0);
  vec2 p = (vUv - 0.5) * vec2(aspect, 1.0);

  float field = computeField(p, aspect);

  // Sky cover-fit: zoomed 6%, sideways 2-minute sine +-1.2%, flow 0.6%, pointer shift 0.6%
  float slowSine = sin(uTime * (6.2831853 / 120.0)) * 0.012;
  vec2 flowWarp = vec2(
    fbm3(vUv * 3.0 + vec2(uTime * 0.03, 0.0)),
    fbm3(vUv * 3.0 + vec2(4.2, uTime * 0.025))
  ) * 0.006;
  vec2 skyOffset = vec2(slowSine, 0.0) + flowWarp + uPointer * 0.006;
  vec2 skyUv = coverUv(vUv, uResolution, uSkySize, 1.06, skyOffset);
  vec3 skyCol = texture2D(uSky, skyUv).rgb;

  // Under cover-fit: zoomed 10%, opposite pointer shift 1.6%
  vec2 underUv = coverUv(vUv, uResolution, uUnderSize, 1.10, -uPointer * 0.016);
  vec3 underCol = texture2D(uUnder, underUv).rgb;

  // Shadow inside torn hole
  float rimShadow = mix(0.42, 1.0, smoothstep(0.0, 0.075, max(field, 0.0)));
  vec3 holeCol = underCol * rimShadow;

  // Torn paper core outside hole
  float coreW = mix(0.007, 0.023, noise(p * 26.0 + 4.4));
  float fibre = (noise(p * 170.0) - 0.5) * 0.06;
  vec3 paperCoreCol = vec3(0.984, 0.980, 0.965) + fibre;
  paperCoreCol *= mix(0.84, 1.0, smoothstep(0.0, 0.003, -field));

  // Lifted lip darkening outside core (up to 13% over 0.05-wide band) + thin pre-core highlight
  float distOut = max(-field - coreW, 0.0);
  float lipDark = mix(0.87, 1.0, smoothstep(0.0, 0.05, distOut));
  float preHighlight = (1.0 - smoothstep(0.0, 0.006, distOut)) * 0.07;
  vec3 paperCol = skyCol * lipDark + preHighlight;

  // Composite paper, white torn core, and inner hole
  float coreMask = smoothstep(-coreW - 0.002, -coreW + 0.001, field) * (1.0 - smoothstep(-0.001, 0.002, field));
  float holeMask = smoothstep(-0.0015, 0.0015, field);

  vec3 color = mix(paperCol, paperCoreCol, coreMask);
  color = mix(color, holeCol, holeMask);

  // Hand overlay (hero only)
  if (uMode < 0.5 && uHasHand > 0.5) {
    float handAppear = smoothstep(0.48, 0.95, uOpen);
    if (handAppear > 0.001) {
      float dropY = (1.0 - handAppear) * 0.05;
      vec2 handCenter = vec2(0.045, -0.195 + dropY);
      float handSize = 0.5;
      vec2 handUv = (p - handCenter) / handSize + 0.5;

      // Shadow onto paper outside hole
      vec2 shadowUv = (p - (handCenter + vec2(0.012, -0.016))) / handSize + 0.5;
      if (shadowUv.x >= 0.0 && shadowUv.x <= 1.0 && shadowUv.y >= 0.0 && shadowUv.y <= 1.0) {
        float sAlpha = texture2D(uHand, vec2(shadowUv.x, 1.0 - shadowUv.y)).a;
        float outsideHole = 1.0 - holeMask;
        color *= 1.0 - 0.42 * sAlpha * handAppear * outsideHole;
      }

      if (handUv.x >= 0.0 && handUv.x <= 1.0 && handUv.y >= 0.0 && handUv.y <= 1.0) {
        vec4 handSample = texture2D(uHand, vec2(handUv.x, 1.0 - handUv.y));
        // Fade wrist corner (top-right: handUv near (1, 1)) smoothly into the inner half
        float wristDist = length(vec2(1.0 - handUv.x, 1.0 - handUv.y));
        float wristFade = smoothstep(0.12, 0.55, wristDist);
        float alpha = handSample.a * wristFade * handAppear;
        float handShade = mix(1.0, 0.62, holeMask);
        color = mix(color, handSample.rgb * handShade, alpha);
      }
    }
  }

  // Animated film grain +-0.9%
  float grain = (hash(vUv * uResolution + fract(uTime * 17.3) * 100.0) - 0.5) * 0.018;
  color = clamp(color + grain, 0.0, 1.0);

  gl_FragColor = vec4(color, 1.0);
}
`;

function compileShader(gl: WebGLRenderingContext, type: number, source: string): WebGLShader | null {
  const shader = gl.createShader(type);
  if (!shader) return null;
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
    gl.deleteShader(shader);
    return null;
  }
  return shader;
}

function quarticEaseOutWithOvershoot(t: number): number {
  const clamped = Math.max(0, Math.min(1, t));
  const base = 1 - Math.pow(1 - clamped, 4);
  const bump = Math.sin(clamped * Math.PI) * 0.045 * (1 - clamped);
  return base + bump;
}

function loadCorsImage(url: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error(`Failed to load ${url}`));
    img.src = url;
  });
}

function uploadTexture(gl: WebGLRenderingContext, img: HTMLImageElement): WebGLTexture | null {
  const tex = gl.createTexture();
  if (!tex) return null;
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
  return tex;
}

export function TearShaderCanvas({
  mode,
  topTextureUrl,
  underTextureUrl,
  handTextureUrl,
  placeholderUrl,
  className = "",
  onFirstInteract,
  children,
}: TearShaderCanvasProps) {
  const containerRef = React.useRef<HTMLDivElement | null>(null);
  const canvasRef = React.useRef<HTMLCanvasElement | null>(null);
  const tearsRef = React.useRef<TearItem[]>([]);
  const lastTearPosRef = React.useRef<{ x: number; y: number } | null>(null);
  const pointerRef = React.useRef<{ x: number; y: number; active: boolean }>({
    x: 0,
    y: 0,
    active: false,
  });
  const interactedRef = React.useRef(false);
  const [webglReady, setWebglReady] = React.useState(false);

  const tearDuration = mode === "hero" ? 2.8 : 3.6;

  const toAspectPoint = React.useCallback((clientX: number, clientY: number) => {
    const el = containerRef.current;
    if (!el) return null;
    const rect = el.getBoundingClientRect();
    if (rect.height <= 0 || rect.width <= 0) return null;
    const aspect = rect.width / rect.height;
    const nx = ((clientX - rect.left) / rect.width - 0.5) * aspect;
    const ny = 0.5 - (clientY - rect.top) / rect.height;
    return { x: nx, y: ny };
  }, []);

  const pushTear = React.useCallback((x: number, y: number, radius: number, durationSec: number) => {
    const nowSec = performance.now() * 0.001;
    const list = tearsRef.current;
    list.push({ x, y, radius, startSec: nowSec, durationSec });
    if (list.length > MAX_TEARS) {
      list.shift();
    }
  }, []);

  const handlePointerMove = React.useCallback(
    (e: React.PointerEvent<HTMLDivElement>) => {
      if (!interactedRef.current) {
        interactedRef.current = true;
        onFirstInteract?.();
      }
      const pt = toAspectPoint(e.clientX, e.clientY);
      if (!pt) return;
      pointerRef.current = { x: pt.x, y: pt.y, active: true };

      const prev = lastTearPosRef.current;
      if (!prev || Math.hypot(pt.x - prev.x, pt.y - prev.y) >= 0.055) {
        lastTearPosRef.current = pt;
        const r = 0.085 + Math.random() * 0.03;
        pushTear(pt.x, pt.y, r, tearDuration);
      }
    },
    [onFirstInteract, pushTear, tearDuration, toAspectPoint]
  );

  const handlePointerLeave = React.useCallback(() => {
    pointerRef.current.active = false;
    lastTearPosRef.current = null;
  }, []);

  const handleClick = React.useCallback(
    (e: React.MouseEvent<HTMLDivElement>) => {
      const pt = toAspectPoint(e.clientX, e.clientY);
      if (!pt) return;
      pushTear(pt.x, pt.y, 0.17, 4.2);
    },
    [pushTear, toAspectPoint]
  );

  React.useEffect(() => {
    const canvas = canvasRef.current;
    const container = containerRef.current;
    if (!canvas || !container) return;

    const gl = canvas.getContext("webgl", { alpha: false, antialias: false, preserveDrawingBuffer: false });
    if (!gl) return;

    const vs = compileShader(gl, gl.VERTEX_SHADER, VERT_SRC);
    const fs = compileShader(gl, gl.FRAGMENT_SHADER, FRAG_SRC);
    if (!vs || !fs) return;

    const prog = gl.createProgram();
    if (!prog) return;
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return;

    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);

    const aPos = gl.getAttribLocation(prog, "aPos");
    gl.enableVertexAttribArray(aPos);
    gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);

    const loc = {
      uResolution: gl.getUniformLocation(prog, "uResolution"),
      uTime: gl.getUniformLocation(prog, "uTime"),
      uOpen: gl.getUniformLocation(prog, "uOpen"),
      uMode: gl.getUniformLocation(prog, "uMode"),
      uHasHand: gl.getUniformLocation(prog, "uHasHand"),
      uPointer: gl.getUniformLocation(prog, "uPointer"),
      uPointerActive: gl.getUniformLocation(prog, "uPointerActive"),
      uTears: gl.getUniformLocation(prog, "uTears"),
      uSky: gl.getUniformLocation(prog, "uSky"),
      uUnder: gl.getUniformLocation(prog, "uUnder"),
      uHand: gl.getUniformLocation(prog, "uHand"),
      uSkySize: gl.getUniformLocation(prog, "uSkySize"),
      uUnderSize: gl.getUniformLocation(prog, "uUnderSize"),
    };

    let disposed = false;
    let isVisible = true;
    let rafId = 0;
    let texturesReadyAt: number | null = null;
    let skyTex: WebGLTexture | null = null;
    let underTex: WebGLTexture | null = null;
    let handTex: WebGLTexture | null = null;
    let skySize: [number, number] = [1920, 1080];
    let underSize: [number, number] = [1920, 1080];

    const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
    const tearArray = new Float32Array(MAX_TEARS * 4);

    const syncSize = () => {
      const rect = container.getBoundingClientRect();
      const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
      const w = Math.max(1, Math.round(rect.width * dpr));
      const h = Math.max(1, Math.round(rect.height * dpr));
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
        gl.viewport(0, 0, w, h);
      }
    };

    const drawFrame = () => {
      if (disposed || !skyTex || !underTex) return;
      syncSize();
      const nowSec = performance.now() * 0.001;
      let openFactor = 1.0;
      if (!reducedMotion && texturesReadyAt !== null) {
        const elapsed = nowSec - texturesReadyAt - 0.35;
        openFactor = elapsed <= 0 ? 0 : quarticEaseOutWithOvershoot(elapsed / 1.5);
      }

      gl.useProgram(prog);
      gl.uniform2f(loc.uResolution, canvas.width, canvas.height);
      gl.uniform1f(loc.uTime, reducedMotion ? 0 : nowSec);
      gl.uniform1f(loc.uOpen, openFactor);
      gl.uniform1f(loc.uMode, mode === "hero" ? 0.0 : 1.0);
      gl.uniform1f(loc.uHasHand, handTex ? 1.0 : 0.0);
      gl.uniform2f(loc.uPointer, pointerRef.current.x, pointerRef.current.y);
      gl.uniform1f(loc.uPointerActive, pointerRef.current.active && !reducedMotion ? 1.0 : 0.0);
      gl.uniform2f(loc.uSkySize, skySize[0], skySize[1]);
      gl.uniform2f(loc.uUnderSize, underSize[0], underSize[1]);

      tearArray.fill(0);
      if (!reducedMotion) {
        const list = tearsRef.current;
        for (let i = 0; i < list.length && i < MAX_TEARS; i++) {
          const item = list[i];
          if (!item) continue;
          const life = (nowSec - item.startSec) / item.durationSec;
          if (life >= 0 && life < 1) {
            tearArray[i * 4] = item.x;
            tearArray[i * 4 + 1] = item.y;
            tearArray[i * 4 + 2] = item.radius;
            tearArray[i * 4 + 3] = life;
          }
        }
      }
      gl.uniform4fv(loc.uTears, tearArray);

      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, skyTex);
      gl.uniform1i(loc.uSky, 0);

      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D, underTex);
      gl.uniform1i(loc.uUnder, 1);

      gl.activeTexture(gl.TEXTURE2);
      gl.bindTexture(gl.TEXTURE_2D, handTex ?? skyTex);
      gl.uniform1i(loc.uHand, 2);

      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    };

    const tick = () => {
      if (disposed || !isVisible) return;
      drawFrame();
      if (!reducedMotion) {
        rafId = requestAnimationFrame(tick);
      }
    };

    const observer = new IntersectionObserver(
      (entries) => {
        isVisible = entries[0]?.isIntersecting ?? true;
        if (isVisible && skyTex && underTex) {
          cancelAnimationFrame(rafId);
          tick();
        } else if (!isVisible) {
          cancelAnimationFrame(rafId);
        }
      },
      { threshold: 0.01 }
    );
    observer.observe(container);

    const resizeObs = new ResizeObserver(() => {
      if (isVisible && skyTex && underTex) {
        drawFrame();
      }
    });
    resizeObs.observe(container);

    Promise.all([
      loadCorsImage(topTextureUrl),
      loadCorsImage(underTextureUrl),
      handTextureUrl ? loadCorsImage(handTextureUrl) : Promise.resolve(null),
    ])
      .then(([skyImg, underImg, handImg]) => {
        if (disposed) return;
        skySize = [skyImg.naturalWidth || 1920, skyImg.naturalHeight || 1080];
        underSize = [underImg.naturalWidth || 1920, underImg.naturalHeight || 1080];
        skyTex = uploadTexture(gl, skyImg);
        underTex = uploadTexture(gl, underImg);
        handTex = handImg ? uploadTexture(gl, handImg) : null;
        texturesReadyAt = performance.now() * 0.001;
        setWebglReady(true);
        if (isVisible) tick();
      })
      .catch(() => {
        // Fallback keeps CSS sky background visible cleanly
      });

    return () => {
      disposed = true;
      cancelAnimationFrame(rafId);
      observer.disconnect();
      resizeObs.disconnect();
      if (skyTex) gl.deleteTexture(skyTex);
      if (underTex) gl.deleteTexture(underTex);
      if (handTex) gl.deleteTexture(handTex);
      gl.deleteBuffer(buf);
      gl.deleteProgram(prog);
      gl.deleteShader(vs);
      gl.deleteShader(fs);
    };
  }, [handTextureUrl, mode, topTextureUrl, underTextureUrl]);

  return (
    <div
      ref={containerRef}
      onPointerMove={handlePointerMove}
      onPointerLeave={handlePointerLeave}
      onClick={handleClick}
      className={className}
      style={
        placeholderUrl
          ? { backgroundImage: `url(${placeholderUrl})` }
          : { backgroundImage: `url(${topTextureUrl})`, backgroundSize: "cover", backgroundPosition: "center" }
      }
    >
      <canvas
        ref={canvasRef}
        className={`absolute inset-0 block h-full w-full transition-opacity duration-300 ${
          webglReady ? "opacity-100" : "opacity-0"
        }`}
      />
      {children}
    </div>
  );
}
