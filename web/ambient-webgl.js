/* 《人间》WebGL 动态场景层：程序化远山/日轮/雾带/星尘，无外部纹理。
 * 失败、低端设备或减少动效时自动退回现有 2D Canvas 层。
 */
const VERT = `
attribute vec2 aPos;
void main(){ gl_Position = vec4(aPos, 0.0, 1.0); }
`;

const FRAG = `
precision highp float;
uniform vec2 uRes;
uniform float uTime;
uniform float uNight;
uniform vec3 uGold;
uniform vec3 uZhu;
uniform vec3 uPaper;
uniform vec3 uInk;
uniform vec2 uParallax;

float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453123); }
float noise(vec2 p){
  vec2 i = floor(p), f = fract(p);
  vec2 u = f*f*(3.0-2.0*f);
  return mix(mix(hash(i), hash(i+vec2(1.0,0.0)), u.x),
             mix(hash(i+vec2(0.0,1.0)), hash(i+vec2(1.0,1.0)), u.x), u.y);
}
float fbm(vec2 p){
  float v = 0.0, a = 0.5;
  for(int i=0;i<5;i++){ v += a*noise(p); p = p*2.03 + 17.13; a *= 0.5; }
  return v;
}
void main(){
  vec2 uv = gl_FragCoord.xy / uRes;
  vec2 p = vec2(uv.x * 1.8 + uParallax.x * 0.05, uv.y + uParallax.y * 0.02);
  float t = uTime * 0.025;
  float sunY = mix(0.78, 0.72, uNight);

  // 天空/夜色
  vec3 sky = mix(uPaper * 0.98 + uGold * 0.05, vec3(0.075, 0.09, 0.13), uNight);
  sky = mix(sky, sky * (0.86 + 0.14 * uv.y), 0.65);
  vec3 col = sky;

  // 星尘（夜间）
  float stars = 0.0;
  vec2 sp = floor(uv * vec2(220.0, 150.0));
  float h = hash(sp);
  if (uNight > 0.5 && h > 0.994) stars = smoothstep(0.0, 1.0, 0.5 + 0.5*sin(uTime*1.7 + h*20.0));
  col += vec3(0.72,0.66,0.52) * stars * 0.5;

  // 日轮/月晕
  vec2 sp2 = (uv - vec2(0.79, sunY)) * vec2(1.55, 1.05);
  float glow = exp(-dot(sp2, sp2) * 9.0);
  col += mix(uZhu, uGold, 0.45) * glow * mix(0.22, 0.16, uNight);
  float disc = smoothstep(0.055, 0.045, length((uv - vec2(0.79, sunY)) * vec2(1.55,1.05)));
  col = mix(col, mix(uZhu*0.72, uGold*0.8, 0.45), disc * mix(0.55, 0.32, uNight));

  // 三层程序化远山
  for(int i=0;i<3;i++){
    float fi = float(i);
    float base = 0.34 - fi * 0.09;
    float ridge = base + fbm(vec2(uv.x*1.4 + fi*4.7 + t*(0.6 - fi*0.12) + uParallax.x*(0.10 + fi*0.04), 3.0 + uParallax.y*0.2)) * 0.16;
    float edge = smoothstep(ridge + 0.006, ridge - 0.006, uv.y);
    vec3 mc = mix(uInk * (0.78 - fi*0.15) + uGold*0.18, uInk * (0.42 + fi*0.05), fi / 2.0);
    mc = mix(mc, mc * vec3(0.82,0.84,0.9), uNight*0.7);
    col = mix(col, mc, edge * (0.38 - fi*0.07));
  }

  // 雾带
  float mist = smoothstep(0.0, 0.10, abs(uv.y - (0.31 + 0.05*sin(uv.x*3.1 + t*2.0)))) * 0.35;
  mist += smoothstep(0.0, 0.06, abs(uv.y - (0.22 + 0.04*sin(uv.x*4.3 - t*1.4)))) * 0.22;
  col = mix(col, mix(uPaper, uGold, 0.2), mist * mix(0.20, 0.12, uNight));

  // 轻柔暗角
  float vig = smoothstep(1.15, 0.35, length((uv - 0.5) * vec2(1.1,1.0)));
  col *= mix(0.88, 1.0, vig);
  gl_FragColor = vec4(col, 1.0);
}
`;

function compile(gl, type, src) {
  const sh = gl.createShader(type);
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
    throw new Error(gl.getShaderInfoLog(sh) || "shader compile failed");
  }
  return sh;
}

function palette() {
  const root = document.documentElement;
  const era = root.dataset.era || "pre_qin";
  const night = root.dataset.theme === "night" ? 1.0 : 0.0;
  const golds = {
    pre_qin: [0.56, 0.48, 0.31], han_wei: [0.63, 0.48, 0.27],
    tang_song: [0.69, 0.55, 0.31], ming_qing: [0.60, 0.50, 0.33], modern: [0.56, 0.48, 0.36],
  };
  const g = golds[era] || golds.pre_qin;
  return { gold: g, night };
}

export function startAmbientGL(canvas) {
  if (!canvas) return false;
  const gl = canvas.getContext("webgl", { antialias: false, alpha: false, powerPreference: "low-power" });
  if (!gl) return false;
  try {
    const prog = gl.createProgram();
    gl.attachShader(prog, compile(gl, gl.VERTEX_SHADER, VERT));
    gl.attachShader(prog, compile(gl, gl.FRAGMENT_SHADER, FRAG));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return false;
    gl.useProgram(prog);
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(prog, "aPos");
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);

    const uRes = gl.getUniformLocation(prog, "uRes");
    const uTime = gl.getUniformLocation(prog, "uTime");
    const uNight = gl.getUniformLocation(prog, "uNight");
    const uGold = gl.getUniformLocation(prog, "uGold");
    const uZhu = gl.getUniformLocation(prog, "uZhu");
    const uPaper = gl.getUniformLocation(prog, "uPaper");
    const uInk = gl.getUniformLocation(prog, "uInk");
    const uParallax = gl.getUniformLocation(prog, "uParallax");

    let w = 1, h = 1;
    const resize = () => {
      const dpr = Math.min(1.6, window.devicePixelRatio || 1);
      w = Math.max(1, Math.floor(window.innerWidth * dpr));
      h = Math.max(1, Math.floor(window.innerHeight * dpr));
      canvas.width = w; canvas.height = h;
      gl.viewport(0, 0, w, h);
    };
    resize();
    window.addEventListener("resize", resize, { passive: true });

    const reduced = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    // 轻量视差：滚动/指针只造成极缓慢的山体位移，不追求眩晕式动效。
    let targetX = 0, targetY = 0, curX = 0, curY = 0;
    window.addEventListener("pointermove", (e) => {
      if (e.pointerType === "touch") return;
      targetX = Math.max(-1, Math.min(1, (e.clientX / Math.max(1, window.innerWidth)) * 2 - 1));
      targetY = Math.max(-1, Math.min(1, (e.clientY / Math.max(1, window.innerHeight)) * 2 - 1));
    }, { passive: true });
    window.addEventListener("scroll", () => {
      const max = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      targetY = Math.max(-1, Math.min(1, window.scrollY / max * 2 - 1));
    }, { passive: true });
    const old2d = document.getElementById("ambientCanvas");
    canvas.addEventListener("webglcontextlost", (e) => {
      e.preventDefault();
      canvas.style.display = "none";
      if (old2d) old2d.style.display = "";
    });
    canvas.addEventListener("webglcontextrestored", () => {
      canvas.style.display = "";
      if (old2d) old2d.style.display = "none";
    });

    let last = 0;
    const frame = (now) => {
      requestAnimationFrame(frame);
      if (document.hidden || reduced) return;
      if (now - last < 42) return;
      last = now;
      const p = palette();
      gl.uniform2f(uRes, w, h);
      gl.uniform1f(uTime, now / 1000);
      gl.uniform1f(uNight, p.night);
      gl.uniform3f(uGold, p.gold[0], p.gold[1], p.gold[2]);
      gl.uniform3f(uZhu, 0.55, 0.21, 0.16);
      gl.uniform3f(uPaper, 0.95, 0.92, 0.86);
      gl.uniform3f(uInk, 0.13, 0.11, 0.08);
      curX += (targetX - curX) * 0.025;
      curY += (targetY - curY) * 0.025;
      gl.uniform2f(uParallax, curX, curY);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    };
    requestAnimationFrame(frame);
    window.__ambientStarted = true;  // 让 app.js 的 2D 环境层让位，避免两套 ambient 竞态
    return true;
  } catch (e) {
    return false;
  }
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", () => {
    const canvas = document.getElementById("ambientGL");
    if (canvas && startAmbientGL(canvas)) {
      const old = document.getElementById("ambientCanvas");
      if (old) old.style.display = "none";
    }
  });
} else {
  const canvas = document.getElementById("ambientGL");
  if (canvas && startAmbientGL(canvas)) {
    const old = document.getElementById("ambientCanvas");
    if (old) old.style.display = "none";
  }
}
