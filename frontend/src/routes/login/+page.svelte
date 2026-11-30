<script lang="ts">
  import { goto } from '$app/navigation';
  import { api } from '$lib/api';
  import { ArrowRight, ArrowUpRight, BookOpen, Check, ScanLine, ShieldCheck } from 'lucide-svelte';
  let username = $state('');
  let password = $state('');
  let submitting = $state(false);
  let error = $state('');

  async function signIn(event: SubmitEvent) {
    event.preventDefault();
    error = '';
    submitting = true;
    try {
      const { user } = await api.login(username.trim(), password);
      await goto(user.role === 'professor' ? '/professor' : user.role === 'student' ? '/student' : '/');
    } catch (e) {
      error = e instanceof Error ? e.message : 'We could not sign you in. Check your details and try again.';
    } finally { submitting = false; }
  }

  function useDemo(role: 'professor' | 'evaluator' | 'student') {
    const accounts = {
      professor: ['prof_demo', 'prof123'],
      evaluator: ['ta_demo', 'ta123'],
      student: ['student_demo', 'student123']
    };
    [username, password] = accounts[role];
  }
</script>

<svelte:head><title>Sign in · ExamCheck</title><meta name="description" content="Sign in to your ExamCheck workspace." /></svelte:head>

<main class="login-screen">
  <section class="login-story" aria-label="ExamCheck answer review workspace">
    <div class="story-glow"></div>
    <div class="story-content">
      <p class="story-kicker"><span></span> A calmer way to evaluate</p>
      <h1>Every answer<br />deserves a <em>closer look.</em></h1>
      <p class="story-description">Keep the scanned page, extracted text, and marking criteria together—so the work stays grounded in the student’s answer.</p>
      <div class="story-visual">
        <div class="story-page">
          <div class="story-page-meta"><span>ANSWER SCRIPT</span><span>PAGE 01</span></div>
          <p class="ink-heading">Q1 (a) — Role of bias</p>
          <p class="ink-line">Bias is an extra value added to the weighted sum.</p>
          <p class="ink-line">It shifts the decision boundary without changing its weights.</p>
          <p class="ink-formula">z = w · x + b &nbsp; / &nbsp; step(z)</p>
          <div class="story-box"><span>ACTIVE REGION</span></div>
          <div class="story-page-rule"></div>
        </div>
        <div class="story-evidence"><span class="evidence-symbol"><ScanLine size={15} aria-hidden="true" /></span><span><small>TEXT REGION</small><b>Ready to review</b></span><i><Check size={14} aria-hidden="true" /></i></div>
      </div>
      <div class="story-foot"><span>01 — SCAN</span><i></i><span>02 — REVIEW</span><i></i><span>03 — RECORD</span></div>
    </div>
    <div class="story-orbit orbit-one"></div><div class="story-orbit orbit-two"></div>
  </section>

  <section class="login-side" aria-labelledby="login-title">
    <div class="login-card">
      <div class="login-mark"><BookOpen size={20} strokeWidth={2} aria-hidden="true" /></div>
      <p class="login-eyebrow">YOUR WORKSPACE</p>
      <h2 id="login-title">Welcome back.</h2>
      <p class="login-description">Sign in with the account provided by your institution.</p>

      {#if error}<div role="alert" class="login-error">{error}</div>{/if}
      <form onsubmit={signIn}>
        <div class="field"><label for="username">Username</label><input id="username" autocomplete="username" required bind:value={username} placeholder="Enter your username" /></div>
        <div class="field"><label for="password">Password</label><input id="password" type="password" autocomplete="current-password" required bind:value={password} placeholder="Enter your password" /></div>
        <button disabled={submitting} class="submit-button" type="submit">{submitting ? 'Signing in…' : 'Sign in'} <ArrowUpRight size={16} aria-hidden="true" /></button>
      </form>
      <a href="/forgot-password" class="help-link">Need help signing in? <ArrowRight size={14} aria-hidden="true" /></a>

      {#if import.meta.env.DEV}
        <div class="demo-access">
          <div class="demo-heading"><span>LOCAL DEMO</span><span>Quick-fill test accounts</span></div>
          <div class="demo-chips">
            <button type="button" onclick={() => useDemo('professor')}>Professor</button>
            <button type="button" onclick={() => useDemo('evaluator')}>Evaluator</button>
            <button type="button" onclick={() => useDemo('student')}>Student</button>
          </div>
        </div>
      {/if}
      <div class="login-security"><ShieldCheck size={15} class="security-icon" aria-hidden="true" /><span>Protected access for your institution</span></div>
    </div>
    <p class="login-bottom"><a href="/product">← Back to ExamCheck</a><span>Help your team review with clarity.</span></p>
  </section>
</main>

<style>
  .login-screen { display:grid; width:min(1450px,100%); min-height:calc(100svh - 68px); grid-template-columns:1.05fr .95fr; margin-inline:auto; padding:26px clamp(18px,4vw,56px); }
  .login-story { position:relative; display:grid; min-height:690px; overflow:hidden; align-items:center; padding:50px clamp(15px,4vw,62px) 50px 20px; isolation:isolate; }
  .story-content { position:relative; z-index:2; max-width:620px; }
  .story-kicker,.login-eyebrow { color:#7eddb7; font:600 10px ui-monospace,SFMono-Regular,monospace; letter-spacing:.13em; text-transform:uppercase; }.story-kicker { display:flex; align-items:center; gap:9px; margin:0 0 27px; }.story-kicker span { width:7px; height:7px; border-radius:50%; background:#85e5bd; box-shadow:0 0 13px #76dcb0; }
  .login-story h1 { margin:0; color:#eff7f2; font-size:clamp(48px,6vw,80px); font-weight:610; letter-spacing:-.078em; line-height:.99; }.login-story h1 em { color:transparent; background:linear-gradient(100deg,#e7fff1,#8be4bd 55%,#90c8c8); background-clip:text; -webkit-background-clip:text; font-style:normal; }
  .story-description { max-width:480px; margin:24px 0 0; color:#a1b4aa; font-size:14px; line-height:1.8; }
  .story-visual { position:relative; width:min(500px,90%); height:275px; margin:48px 0 0 12px; perspective:900px; }
  .story-page { position:absolute; inset:0 60px 0 0; overflow:hidden; padding:20px 25px; border:1px solid rgb(255 255 255 / 70%); border-radius:4px; color:#21493d; background:linear-gradient(145deg,#f3faf4,#dae9df); box-shadow:0 25px 70px rgb(0 0 0 / 34%),0 0 50px rgb(58 170 124 / 12%); transform:rotateY(-10deg) rotateZ(-3deg); animation:page-drift 8s ease-in-out infinite; }
  .story-page-meta { display:flex; justify-content:space-between; color:#7b9688; font:8px ui-monospace,monospace; letter-spacing:.1em; }.ink-heading { margin:26px 0 13px; color:#27644c; font-size:13px; font-weight:750; }.ink-line { max-width:370px; margin:0 0 11px; color:#3e725d; font:italic 12px/1.6 Georgia,serif; }.ink-formula { color:#527588; font:italic 10px Georgia,serif; }.story-box { position:absolute; top:85px; left:17px; right:20px; height:41px; border:1px solid #39b486; border-radius:3px; }.story-box span { position:absolute; top:-8px; right:6px; padding:1px 5px; color:#26765b; background:#e2f5ea; font:7px ui-monospace,monospace; letter-spacing:.08em; }.story-page-rule { position:absolute; top:0; bottom:0; left:16px; width:1px; background:#e6aaa3; }
  .story-evidence { position:absolute; right:0; bottom:25px; z-index:2; display:flex; align-items:center; gap:11px; min-width:190px; padding:11px 13px; border:1px solid #3a6252; border-radius:7px; background:rgb(17 30 27 / 93%); box-shadow:0 18px 40px rgb(0 0 0 / 30%); backdrop-filter:blur(10px); }.evidence-symbol { display:grid; width:29px; height:29px; place-items:center; border:1px solid #39836a; border-radius:6px; color:#95e4ba; }.story-evidence span:nth-child(2) { display:grid; gap:3px; }.story-evidence small { color:#799589; font:8px ui-monospace,monospace; }.story-evidence b { color:#e2eee7; font-size:10px; font-weight:600; }.story-evidence i { margin-left:auto; color:#96e3b9; font-style:normal; }.story-foot { display:flex; align-items:center; gap:11px; margin:31px 0 0; color:#70887d; font:8px ui-monospace,monospace; letter-spacing:.1em; }.story-foot i { width:25px; height:1px; background:#38584a; }
  .story-glow { position:absolute; z-index:-1; top:22%; left:-3%; width:90%; height:67%; border-radius:50%; background:radial-gradient(ellipse,rgb(42 153 118 / 19%),transparent 66%); filter:blur(35px); }.story-orbit { position:absolute; z-index:-1; right:4%; bottom:15%; width:550px; height:230px; border:1px solid rgb(131 208 175 / 10%); border-radius:50%; transform:rotate(-26deg); }.orbit-two { right:-13%; bottom:23%; width:660px; transform:rotate(19deg); border-color:rgb(125 164 201 / 9%); }
  .login-side { display:flex; flex-direction:column; align-items:center; justify-content:center; padding:48px 12px 25px 5vw; }.login-card { width:min(420px,100%); padding:36px; border:1px solid #2b423a; border-radius:10px; background:linear-gradient(150deg,rgb(18 29 27 / 95%),rgb(12 19 20 / 96%)); box-shadow:0 30px 90px rgb(0 0 0 / 25%),inset 0 1px rgb(255 255 255 / 3%); }
  .login-mark { display:grid; width:39px; height:39px; place-items:center; margin-bottom:26px; border-radius:11px; color:#06110e; background:linear-gradient(145deg,#b6f6d6,#5ac59e); box-shadow:0 0 24px rgb(104 211 169 / 20%); font-size:13px; font-weight:850; }.login-eyebrow { margin:0 0 8px; }.login-card h2 { margin:0; color:#f0f7f3; font-size:30px; font-weight:630; letter-spacing:-.06em; }.login-description { margin:9px 0 26px; color:#9bafa5; font-size:12px; line-height:1.7; }.login-error { margin-bottom:17px; border:1px solid rgb(235 130 118 / 38%); border-radius:5px; padding:11px 13px; color:#ffaaa0; background:rgb(150 53 47 / 13%); font-size:12px; line-height:1.5; }
  form { display:grid; gap:17px; }.field { display:grid; gap:7px; }.field label { color:#d3e2da; font-size:11px; font-weight:600; }.field input { width:100%; min-height:47px; box-sizing:border-box; border:1px solid #344941; border-radius:5px; padding:0 13px; outline:none; color:#ebf5ef; background:#101a18; font-size:12px; transition:border-color .18s,box-shadow .18s; }.field input::placeholder { color:#70857b; }.field input:focus { border-color:#75d6ad; box-shadow:0 0 0 3px rgb(117 214 173 / 13%); }.submit-button { display:flex; width:100%; min-height:49px; align-items:center; justify-content:space-between; margin-top:5px; border:1px solid rgb(193 255 224 / 32%); border-radius:5px; padding:0 15px; color:#07120e; background:linear-gradient(110deg,#9decc6,#58c49b); box-shadow:0 8px 24px rgb(61 175 132 / 15%); font-size:12px; font-weight:730; cursor:pointer; transition:filter .2s,transform .2s; }.submit-button:hover { filter:brightness(1.07); transform:translateY(-1px); }.submit-button:disabled { opacity:.65; cursor:wait; }.help-link { display:flex; justify-content:space-between; margin-top:16px; color:#8bd6b1; font-size:10px; text-decoration:none; }.help-link:hover { color:#c4f2d8; }
  .demo-access { margin-top:26px; border-top:1px solid #293c35; padding-top:17px; }.demo-heading { display:flex; justify-content:space-between; gap:8px; color:#a8bbb1; font-size:9px; }.demo-heading span:first-child { color:#8ed8b5; font:9px ui-monospace,monospace; letter-spacing:.08em; }.demo-chips { display:grid; grid-template-columns:repeat(3,1fr); gap:7px; margin-top:11px; }.demo-chips button { min-height:34px; border:1px solid #344941; border-radius:4px; color:#bed0c6; background:#14201d; font-size:9px; cursor:pointer; transition:border-color .18s,color .18s,background .18s; }.demo-chips button:hover { border-color:#67bf97; color:#a9edc9; background:#192a24; }.login-security { display:flex; align-items:center; gap:8px; margin-top:24px; padding-top:15px; border-top:1px solid #293c35; color:#80948a; font-size:9px; }:global(svg.security-icon) { color:inherit; }.login-bottom { display:flex; width:min(420px,100%); justify-content:space-between; gap:15px; margin:18px 0 0; color:#6e847a; font-size:9px; }.login-bottom a { color:#9bcab1; text-decoration:none; }.login-bottom a:hover { color:#d0efdc; }
  :global(:root[data-theme="light"]) .login-screen { color:#183229; }
  :global(:root[data-theme="light"]) .login-story h1 { color:#183229; }
  :global(:root[data-theme="light"]) .login-story h1 em { background-image:linear-gradient(100deg,#245c45,#2b8865 58%,#347e81); }
  :global(:root[data-theme="light"]) .story-description { color:#4c6558; }
  :global(:root[data-theme="light"]) .story-kicker { color:#267652; }
  :global(:root[data-theme="light"]) .story-kicker span { background:#2f9469; box-shadow:0 0 12px rgb(47 148 105 / 35%); }
  :global(:root[data-theme="light"]) .story-glow { background:radial-gradient(ellipse,rgb(73 171 119 / 14%),transparent 68%); }
  :global(:root[data-theme="light"]) .story-orbit { border-color:rgb(48 127 87 / 13%); }
  :global(:root[data-theme="light"]) .story-orbit.orbit-two { border-color:rgb(79 125 158 / 11%); }
  :global(:root[data-theme="light"]) .story-foot { color:#4f6a5b; }
  :global(:root[data-theme="light"]) .story-foot i { background:#b8d2c1; }
  :global(:root[data-theme="light"]) .login-card { border-color:#d1e0d6; background:linear-gradient(150deg,rgb(255 255 255 / 97%),rgb(245 250 246 / 98%)); box-shadow:0 25px 75px rgb(30 70 48 / 10%); }
  :global(:root[data-theme="light"]) .login-card h2 { color:#173128; }
  :global(:root[data-theme="light"]) .login-description { color:#52695d; }
  :global(:root[data-theme="light"]) .login-eyebrow { color:#267653; }
  :global(:root[data-theme="light"]) .field label { color:#2e4b3d; }
  :global(:root[data-theme="light"]) .field input { border-color:#c9d9cf; color:#19352a; background:#fff; }
  :global(:root[data-theme="light"]) .field input::placeholder { color:#71867a; }
  :global(:root[data-theme="light"]) .field input:focus { border-color:#338765; box-shadow:0 0 0 3px rgb(51 135 101 / 14%); }
  :global(:root[data-theme="light"]) .submit-button { color:#fff; background:linear-gradient(110deg,#2b8966,#21775a); box-shadow:0 8px 22px rgb(38 121 87 / 20%); }
  :global(:root[data-theme="light"]) .help-link { color:#276e50; }
  :global(:root[data-theme="light"]) .demo-access,
  :global(:root[data-theme="light"]) .login-security { border-color:#d7e3da; }
  :global(:root[data-theme="light"]) .demo-heading { color:#52675c; }
  :global(:root[data-theme="light"]) .demo-heading span:first-child { color:#287752; }
  :global(:root[data-theme="light"]) .demo-chips button { border-color:#d2e0d6; color:#345747; background:#eff6f1; }
  :global(:root[data-theme="light"]) .demo-chips button:hover { border-color:#7eae91; color:#1e6745; background:#e4f2e9; }
  :global(:root[data-theme="light"]) .login-security { color:#536b5d; }
  
  :global(:root[data-theme="light"]) .login-bottom { color:#52685b; }
  :global(:root[data-theme="light"]) .login-bottom a { color:#276e50; }
  @keyframes page-drift { 0%,100% { transform:rotateY(-10deg) rotateZ(-3deg) translateY(0); } 50% { transform:rotateY(-7deg) rotateZ(-1deg) translateY(-8px); } }
  @media(max-width:900px) { .login-screen { grid-template-columns:.9fr 1.1fr; padding-inline:22px; }.login-story { padding-right:25px; }.login-story h1 { font-size:clamp(43px,6vw,65px); }.story-visual { width:100%; }.login-side { padding-left:22px; }.login-card { padding:29px; } }
  @media(max-width:680px) { .login-screen { display:block; min-height:auto; padding:18px 16px 28px; }.login-story { min-height:0; padding:32px 7px 14px; }.login-story h1 { font-size:clamp(43px,12vw,61px); }.story-kicker { margin-bottom:19px; }.story-description { margin-top:17px; font-size:12px; }.story-visual { width:min(430px,96%); height:200px; margin:26px auto 0; }.story-page { inset:0 40px 0 0; padding:15px 17px; }.ink-heading { margin:19px 0 8px; font-size:11px; }.ink-line { margin-bottom:7px; font-size:10px; }.ink-formula { font-size:9px; }.story-box { top:68px; height:33px; }.story-evidence { right:-2px; bottom:12px; min-width:151px; padding:8px; }.story-foot { justify-content:center; margin-top:19px; font-size:7px; }.story-foot i { width:15px; }.story-orbit { right:-38%; bottom:6%; }.login-side { padding:20px 0 0; }.login-card { width:100%; padding:26px 22px; }.login-mark { margin-bottom:19px; }.login-card h2 { font-size:27px; }.login-bottom { padding-inline:2px; } }
  @media(prefers-reduced-motion:reduce) { .story-page { animation:none; }.submit-button,.field input,.demo-chips button { transition:none; } }
</style>
