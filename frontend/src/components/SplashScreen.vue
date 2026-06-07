<!--
  SplashScreen - Animated Landing Screen

  Full-screen intro animation with:
  - Floating particle effects
  - Logo reveal with glow
  - Typewriter-style tagline
  - Auto-dismiss after animation completes
-->

<template>
  <div class="splash" @click="ep" @mousemove="hmm" @mouseleave="rp">
    <canvas ref="particleCanvas" class="particle-canvas"></canvas>
    <svg class="tree-bg" viewBox="0 0 600 500" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="g"><stop offset="0%" stop-color="#00f0ff" stop-opacity="0.6"/><stop offset="100%" stop-color="#7c3aed" stop-opacity="0.2"/></linearGradient>
        <filter id="glow"><feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
      </defs>
      <line x1="300" y1="460" x2="300" y2="380" stroke="#0284c7" stroke-width="2.5" filter="url(#glow)" :transform="t(0)"/>
      <line x1="300" y1="380" x2="200" y2="300" stroke="#0284c7" stroke-width="2" filter="url(#glow)" :transform="t(1)"/>
      <line x1="300" y1="380" x2="400" y2="300" stroke="#7c3aed" stroke-width="2" filter="url(#glow)" :transform="t(2)"/>
      <line x1="200" y1="300" x2="120" y2="220" stroke="#0284c7" stroke-width="1.5" :transform="t(3)"/>
      <line x1="200" y1="300" x2="280" y2="220" stroke="#7c3aed" stroke-width="1.5" :transform="t(4)"/>
      <line x1="400" y1="300" x2="320" y2="220" stroke="#0891b2" stroke-width="1.5" :transform="t(5)"/>
      <line x1="400" y1="300" x2="480" y2="220" stroke="#7c3aed" stroke-width="1.5" :transform="t(6)"/>
      <circle cx="300" cy="380" r="4" fill="#0284c7" filter="url(#glow)" :transform="t(0)"/>
      <circle cx="200" cy="300" r="3" fill="#0284c7" :transform="t(1)"/>
      <circle cx="400" cy="300" r="3" fill="#7c3aed" :transform="t(2)"/>
      <text x="115" y="215" fill="#0284c7" font-size="8" opacity="0.6" :transform="t(3)">CTR</text>
      <text x="270" y="215" fill="#7c3aed" font-size="8" opacity="0.6" :transform="t(4)">CVR</text>
      <text x="310" y="215" fill="#06b6d4" font-size="8" opacity="0.6" :transform="t(5)">ARPU</text>
      <text x="470" y="215" fill="#7c3aed" font-size="8" opacity="0.6" :transform="t(6)">时长</text>
    </svg>
    <div class="splash-content" :style="cs">
      <div class="logo-glow"></div>
      <h1 class="splash-title">ABTestLab</h1>
      <p class="splash-subtitle">AB 实验模拟平台</p>
      <div class="splash-tags">
        <span>A/B 测试</span><span>AA 实验</span><span>分流引擎</span>
        <span>显著性检验</span><span>触发分析</span><span>正交分层</span>
      </div>
      <div class="enter-hint"><span class="enter-text">点击任意处进入</span><span class="enter-arrow">&#9660;</span></div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount } from "vue"
const emit = defineEmits(["enter"])
const pc = ref(null)
const mx = ref(0), my = ref(0)
const po = ref({x:0,y:0})
let af = null, pts = []
function t(i) { return "translate(" + (po.value.x * (1 + i*0.3)) + "px," + (po.value.y * (1 + i*0.2)) + "px)" }
const cs = ref({transform:"translate(0px,0px)"})
function hmm(e) {
  var r = e.currentTarget.getBoundingClientRect()
  var x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5
  mx.value = x; my.value = y; po.value = {x:x*15,y:y*10}
  cs.value.transform = "translate(" + (x*12) + "px," + (y*8) + "px)"
}
function rp() { po.value = {x:0,y:0}; cs.value.transform = "translate(0px,0px)" }
function ep() {
  document.querySelector(".splash").classList.add("fade-out")
  setTimeout(function(){emit("enter")}, 600)
}
function ip() {
  var c = pc.value; if (!c) return
  var ctx = c.getContext("2d")
  c.width = window.innerWidth; c.height = window.innerHeight
  for (var i = 0; i < 60; i++) pts.push({x:Math.random()*c.width,y:Math.random()*c.height,vx:(Math.random()-0.5)*0.4,vy:(Math.random()-0.5)*0.4,r:Math.random()*2+0.5,a:Math.random()*0.3+0.1})
  function d() {
    ctx.clearRect(0,0,c.width,c.height)
    for (var i = 0; i < pts.length; i++) {
      var p = pts[i]; ctx.beginPath(); ctx.arc(p.x,p.y,p.r,0,Math.PI*2)
      ctx.fillStyle = "rgba(2,132,199," + p.a + ")"; ctx.fill()
      p.x += p.vx + mx.value * 0.3; p.y += p.vy + my.value * 0.2
      if (p.x < 0) p.x = c.width; if (p.x > c.width) p.x = 0
      if (p.y < 0) p.y = c.height; if (p.y > c.height) p.y = 0
    }
    for (var i = 0; i < pts.length; i++) {
      for (var j = i+1; j < pts.length; j++) {
        var dx = pts[i].x - pts[j].x, dy = pts[i].y - pts[j].y, dist = Math.sqrt(dx*dx+dy*dy)
        if (dist < 100) { ctx.beginPath(); ctx.moveTo(pts[i].x,pts[i].y); ctx.lineTo(pts[j].x,pts[j].y); ctx.strokeStyle = "rgba(2,132,199," + (0.06*(1-dist/100)) + ")"; ctx.lineWidth = 0.5; ctx.stroke() }
      }
    }
    af = requestAnimationFrame(d)
  }
  d()
}
onMounted(function(){ ip(); window.addEventListener("resize",function(){if(pc.value){pc.value.width=window.innerWidth;pc.value.height=window.innerHeight}}) })
onBeforeUnmount(function(){ if (af) cancelAnimationFrame(af) })
</script>

<style scoped>
.splash { position:fixed; top:0; left:0; width:100vw; height:100vh; background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 50%, #e2e8f0 100%); display:flex; align-items:center; justify-content:center; cursor:pointer; z-index:9999; overflow:hidden; transition:opacity 0.6s ease, transform 0.6s ease; }
.splash.fade-out { opacity:0; transform:scale(1.05); pointer-events:none; }
.particle-canvas { position:absolute; top:0; left:0; width:100%; height:100%; pointer-events:none; }
.tree-bg { position:absolute; width:70%; max-width:700px; height:auto; opacity:0.35; bottom:8%; left:50%; transform:translateX(-50%); pointer-events:none; }
.splash-content { position:relative; z-index:2; text-align:center; transition:transform 0.15s ease-out; }
.logo-glow { width:100px; height:100px; background:radial-gradient(circle,rgba(2,132,199,0.08) 0%,transparent 70%); border-radius:50%; margin:0 auto 20px; animation:pulse 3s ease-in-out infinite; }
@keyframes pulse { 0%,100%{transform:scale(1);opacity:0.8} 50%{transform:scale(1.15);opacity:1} }
.splash-title { font-size:64px; font-weight:800; margin:0; background:linear-gradient(135deg,#06b6d4 0%,#7c3aed 50%,#a78bfa 100%); -webkit-background-clip:text; -webkit-text-fill-color:transparent; background-clip:text; letter-spacing:-2px; }
.splash-subtitle { font-size:16px; color: #7c3aed; letter-spacing: 4px; font-weight: 500; margin:10px 0 24px; letter-spacing:3px; font-weight:300; }
.splash-tags { display:flex; gap:6px; flex-wrap:wrap; justify-content:center; max-width:450px; margin:0 auto 40px; }
.splash-tags span { padding:4px 12px; border:1px solid rgba(6,182,212,0.3); border-radius:999px; color:#0891b2; font-size:11px; letter-spacing:1px; background:linear-gradient(135deg,rgba(6,182,212,0.06),rgba(124,58,237,0.06)); }
.enter-hint { display:flex; flex-direction:column; align-items:center; gap:4px; animation:bounce 2s ease-in-out infinite; }
.enter-text { color: #6b7280; font-size:12px; letter-spacing:2px; }
.enter-arrow { color: #7c3aed; font-size:14px; }
@keyframes bounce { 0%,100%{transform:translateY(0)} 50%{transform:translateY(6px)} }
</style>