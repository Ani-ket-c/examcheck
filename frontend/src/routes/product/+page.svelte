<script lang="ts">
  import { ArrowDown, ArrowUpRight, Check, ClipboardCheck, FileText, ScanLine, ShieldCheck, Users } from 'lucide-svelte';
  function moveSpotlight(event: PointerEvent) {
    const stage = event.currentTarget as HTMLElement;
    const bounds = stage.getBoundingClientRect();
    stage.style.setProperty('--spot-x', `${event.clientX - bounds.left}px`);
    stage.style.setProperty('--spot-y', `${event.clientY - bounds.top}px`);
  }

  function resetSpotlight(event: PointerEvent) {
    const stage = event.currentTarget as HTMLElement;
    stage.style.setProperty('--spot-x', '50%');
    stage.style.setProperty('--spot-y', '50%');
  }
</script>

<svelte:head>
  <title>ExamCheck — thoughtful grading, at scale</title>
  <meta name="description" content="Review scanned answer booklets with clear OCR regions, a structured rubric, and the evaluator always in control." />
  <meta name="theme-color" content="#080c0d" />
</svelte:head>

<main class="product-page">
  <section class="hero section-wrap" aria-labelledby="hero-title">
    <div class="hero-copy">
      <p class="eyebrow"><span class="live-dot"></span> A clearer way to review long answers</p>
      <h1 id="hero-title">The answer is<br /><span>in the details.</span></h1>
      <p class="hero-lede">Bring scanned booklets, question papers, and marking criteria into one calm review workspace. See the evidence. Make the call.</p>
      <div class="hero-actions">
        <a class="button-primary" href="/login">Open your workspace <ArrowUpRight size={16} aria-hidden="true" /></a>
        <a class="button-quiet" href="#how-it-works">See how it works <ArrowDown size={15} aria-hidden="true" /></a>
      </div>
      <div class="hero-note"><span class="note-rule"></span><span>Designed for the judgement that long answers deserve.</span></div>
    </div>

    <div class="hero-art" aria-label="Illustration of a scanned answer being organized for review">
      <div class="orbit orbit-one"></div><div class="orbit orbit-two"></div>
      <div class="hero-glow"></div>
      <div class="answer-paper">
        <div class="paper-top"><span>EXAMCHECK / SCRIPT 046</span><span>PAGE 01 — 04</span></div>
        <div class="paper-body">
          <p class="paper-question">Q1. Explain how a decision boundary changes when bias is adjusted.</p>
          <p class="handwriting">Bias is an extra value added to the weighted sum. It shifts the boundary without changing the weights.</p>
          <p class="handwriting small-ink">z = w · x + b &nbsp; / &nbsp; output = step(z)</p>
          <p class="handwriting">The result depends on whether the net input crosses the threshold.</p>
          <div class="answer-box box-a"><i></i><span>ACTIVE ANSWER</span></div>
          <div class="answer-box box-b"><i></i><span>OCR REGION</span></div>
        </div>
        <div class="paper-foot"><span>Handwritten response</span><span>01 / 04</span></div>
      </div>
      <div class="data-chip chip-ocr"><span class="chip-icon"><ScanLine size={16} aria-hidden="true" /></span><span><small>TEXT REGION</small><strong>Readable evidence</strong></span><b>01</b></div>
      <div class="data-chip chip-rubric"><span class="chip-icon check"><Check size={16} strokeWidth={2.4} aria-hidden="true" /></span><span><small>RUBRIC MATCH</small><strong>Criteria aligned</strong></span><b>04</b></div>
      <div class="beam"></div>
      <div class="hero-caption"><span class="caption-line"></span><span>SCAN <i></i> STRUCTURE <i></i> REVIEW</span></div>
    </div>
    <a class="scroll-cue" href="#how-it-works"><span></span> Scroll to explore</a>
  </section>

  <section class="intro-band section-wrap" id="how-it-works">
    <div class="section-index">01 <span> / THE WORKFLOW</span></div>
    <div class="intro-content">
      <h2>One clear view<br /><em>from scan to score.</em></h2>
      <p>Long answers rarely fit into neat boxes. ExamCheck keeps the original page, extracted text, and rubric close together, so review stays grounded in what the student actually wrote.</p>
    </div>
    <div class="workflow-list">
      <article class="workflow-row"><span class="step-number">01</span><div><h3>Bring in the paper</h3><p>Upload a question paper and scanned answer booklets to the right exam.</p></div><span class="step-symbol"><FileText size={18} strokeWidth={1.7} aria-hidden="true" /></span></article>
      <article class="workflow-row"><span class="step-number">02</span><div><h3>Review organized evidence</h3><p>OCR regions and page context make answers easier to navigate and correct.</p></div><span class="step-symbol"><ScanLine size={18} strokeWidth={1.7} aria-hidden="true" /></span></article>
      <article class="workflow-row"><span class="step-number">03</span><div><h3>Grade with the rubric</h3><p>Evaluators enter marks and comments; professors can review and moderate.</p></div><span class="step-symbol"><ClipboardCheck size={18} strokeWidth={1.7} aria-hidden="true" /></span></article>
    </div>
  </section>

  <section class="flashlight-section section-wrap" id="evidence" aria-labelledby="flashlight-title">
    <div class="section-index">02 <span> / SEE THE EVIDENCE</span></div>
    <div class="flashlight-heading">
      <p class="eyebrow">A closer look</p>
      <h2 id="flashlight-title">The scan stays<br /><span>in the room.</span></h2>
      <p>Move across the page to reveal how handwriting becomes reviewable text—while the source remains one glance away.</p>
    </div>
    <div class="scan-frame" onpointermove={moveSpotlight} onpointerleave={resetSpotlight} role="img" aria-label="Move pointer over the scan to reveal extracted, readable answer text">
      <div class="scan-toolbar"><span><i></i> ORIGINAL SCAN</span><span>BOOKLET / BK-46C607</span><span>PAGE 01 OF 04</span></div>
      <div class="scan-content">
        <div class="scan-paper">
          <p class="scan-label">Q1 (a) &nbsp; / &nbsp; ACTIVE ANSWER</p>
          <h3>Role of bias in a perceptron</h3>
          <p>Bias is an extra value added to the weighted sum. It lets a perceptron shift its decision boundary without changing the weights.</p>
          <p class="formula">z = w · x + b &nbsp;&nbsp; / &nbsp;&nbsp; output = step(z)</p>
          <p>The boundary shifts parallel to itself. The output is 1 when z ≥ 0, otherwise 0.</p>
          <div class="scan-lines"></div>
          <span class="region-mark mark-one"></span><span class="region-mark mark-two"></span>
        </div>
        <div class="extraction-panel">
          <span class="panel-label">EXTRACTED ANSWER</span>
          <h3>Q1 (a) · Role of bias in a perceptron</h3>
          <p>Bias is an extra value added to the weighted sum. It lets a perceptron shift its decision boundary without changing the weights.</p>
          <p class="formula">z = w · x + b; output = step(z)</p>
          <p>The boundary shifts parallel to itself. Output is 1 when z ≥ 0; otherwise, it is 0.</p>
          <div class="panel-foot"><span><i></i> OCR text · page 1</span><span>Review source ↗</span></div>
        </div>
      </div>
      <div class="scan-spotlight" aria-hidden="true"></div>
      <div class="spotlight-hint"><ScanLine size={14} aria-hidden="true" /> Move your cursor across the scan</div>
    </div>
    <p class="interaction-caption"><span>01</span> Source page <b>·</b> <span>02</span> Extracted text <b>·</b> <span>03</span> Human review</p>
  </section>

  <section class="control-section section-wrap" id="human-review">
    <div class="section-index">03 <span> / HUMAN + AI</span></div>
    <div class="control-grid">
      <div class="control-copy">
        <p class="eyebrow">Built for human judgement</p>
        <h2>Evidence can assist.<br /><em>The evaluator decides.</em></h2>
        <p>When configured, an AI evaluation can assess rubric evidence in the background. Its scores are stored separately for research. They do not change the evaluator’s marks or appear in the grading flow.</p>
        <a class="text-link" href="/login">Explore the grading workspace <ArrowUpRight size={15} aria-hidden="true" /></a>
      </div>
      <div class="comparison-card">
        <div class="comparison-top"><span>QUESTION Q1 (A)</span><span class="status-live"><i></i> EVALUATION RECORD</span></div>
        <div class="comparison-question">Explain the role of bias and compute the output using the step function.</div>
        <div class="comparison-divider"></div>
        <div class="score-row"><span class="score-icon human">H</span><span><small>HUMAN EVALUATOR</small><strong>Final mark</strong></span><b>— <small>/ 5</small></b></div>
        <div class="score-row"><span class="score-icon model">E</span><span><small>AI EVALUATION</small><strong>Evidence record</strong></span><b class="evidence-mark">Separate <small>record</small></b></div>
        <div class="comparison-foot"><span>Stored independently for future analysis</span><span class="lock-icon"><ShieldCheck size={17} strokeWidth={1.7} aria-hidden="true" /></span></div>
      </div>
    </div>
  </section>

  <section class="feature-section section-wrap">
    <div class="section-index">04 <span> / MADE FOR THE WHOLE TEAM</span></div>
    <div class="feature-heading"><h2>Serious tools.<br /><em>Quietly clear.</em></h2><p>The details of a long-answer workflow, brought into one considered workspace.</p></div>
    <div class="feature-grid">
      <article class="feature-card feature-wide">
        <div class="feature-top"><span class="feature-tag">01 / THE PAPER</span><span class="feature-mark"><FileText size={17} strokeWidth={1.7} aria-hidden="true" /></span></div>
        <div class="mini-document"><div class="mini-page"><span></span><span></span><span class="short"></span><span></span><span class="long"></span><span class="short"></span></div><div class="mini-annotation">ACTIVE REGION <b><Check size={12} aria-hidden="true" /></b></div></div>
        <h3>Scan and source, together</h3><p>Move from question to page with OCR regions that point back to the original script.</p>
      </article>
      <article class="feature-card">
        <div class="feature-top"><span class="feature-tag">02 / THE RUBRIC</span><span class="feature-mark"><ClipboardCheck size={17} strokeWidth={1.7} aria-hidden="true" /></span></div>
        <div class="rubric-mini"><div><span>Core concept</span><b>2 pts</b></div><div><span>Working shown</span><b>2 pts</b></div><div><span>Conclusion</span><b>1 pt</b></div></div>
        <h3>Criteria with context</h3><p>Set question-wise marks and scoring criteria before evaluation begins.</p>
      </article>
      <article class="feature-card">
        <div class="feature-top"><span class="feature-tag">03 / THE TEAM</span><span class="feature-mark"><Users size={17} strokeWidth={1.7} aria-hidden="true" /></span></div>
        <div class="role-pills"><span>PROFESSOR <i>Full control</i></span><span>EVALUATOR <i>Assigned scripts</i></span><span>STUDENT <i>Read-only results</i></span></div>
        <h3>Clear roles, clear review</h3><p>Professors configure exams and moderate; evaluators grade; students view released results.</p>
      </article>
    </div>
  </section>

  <section class="closing section-wrap">
    <div class="closing-glow"></div>
    <p class="eyebrow">A thoughtful way to assess</p>
    <h2>Keep the human<br /><span>in every answer.</span></h2>
    <p>Bring your grading process into focus.</p>
    <a class="button-primary" href="/login">Enter ExamCheck <ArrowUpRight size={16} aria-hidden="true" /></a>
    <div class="closing-orbit orbit-a"></div><div class="closing-orbit orbit-b"></div>
  </section>

  <footer class="site-footer section-wrap"><a href="/product" class="footer-brand"><span><FileText size={13} aria-hidden="true" /></span> ExamCheck</a><span>Answer-booklet grading workspace</span><a href="/login">Sign in <ArrowUpRight size={13} aria-hidden="true" /></a><span class="footer-copy">© ExamCheck</span></footer>
</main>

<style>
  :global(html) { scroll-behavior:smooth; }
  .product-page { --ink:#edf5f1; --sub:#a1b4ac; --line:#263735; --mint:#7de1bb; --deep:#121714; --panel:#101a18; --panel-soft:#14211e; --panel-border:#2c4840; color:var(--ink); background-color:var(--background); background-image:var(--paper-texture); background-attachment:fixed; overflow:hidden; }
  :global(:root[data-theme="light"]) .product-page { --ink:#17271f; --sub:#4c6258; --line:#d4e0d9; --mint:#257b5d; --deep:#f4f1e8; --panel:#f8fbf8; --panel-soft:#eef5f0; --panel-border:#ccddd3; background-color:var(--background); background-image:var(--paper-texture); }
  .section-wrap { width:min(1200px,calc(100% - 72px)); margin-inline:auto; }
  .hero { position:relative; display:grid; min-height:min(850px,calc(100svh - 68px)); grid-template-columns:1fr 1.06fr; align-items:center; gap:4vw; padding-block:84px 108px; }
  .hero-copy { position:relative; z-index:2; padding-bottom:34px; animation:rise-in .9s cubic-bezier(.2,.8,.2,1) both; }
  .eyebrow,.section-index,.feature-tag { color:var(--mint); font:600 11px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace; letter-spacing:.13em; text-transform:uppercase; }
  .eyebrow { display:flex; align-items:center; gap:10px; margin:0 0 28px; }
  .live-dot,.status-live i,.panel-foot i { display:inline-block; width:7px; height:7px; border-radius:50%; background:var(--mint); box-shadow:0 0 13px rgb(125 225 187 / 60%); }
  .hero h1,.flashlight-heading h2,.control-copy h2,.feature-heading h2,.closing h2 { margin:0; font-size:clamp(52px,7.1vw,104px); font-weight:620; letter-spacing:-.078em; line-height:.93; }
  .hero h1 span,.flashlight-heading h2 span,.closing h2 span { color:transparent; background:linear-gradient(100deg,#e9fff3 2%,#8ce6c2 54%,#8abdc7 100%); background-clip:text; -webkit-background-clip:text; }
  .hero-lede { max-width:480px; margin:30px 0 0; color:var(--sub); font-size:17px; line-height:1.75; }
  .hero-actions { display:flex; flex-wrap:wrap; align-items:center; gap:18px; margin-top:34px; }
  .button-primary { display:inline-flex; align-items:center; gap:22px; min-height:52px; border:1px solid rgb(196 255 225 / 30%); border-radius:7px; padding:0 20px; color:#07110e; background:linear-gradient(120deg,#a6f4d0,#62c9a3); box-shadow:0 9px 32px rgb(73 201 156 / 18%),inset 0 1px rgb(255 255 255 / 55%); font-size:14px; font-weight:720; text-decoration:none; transition:transform .25s ease,box-shadow .25s ease; }
  .button-primary:hover { transform:translateY(-3px); box-shadow:0 12px 42px rgb(73 201 156 / 32%),inset 0 1px rgb(255 255 255 / 55%); }
  .button-quiet,.text-link { display:inline-flex; align-items:center; gap:10px; color:var(--ink); font-size:13px; font-weight:600; text-decoration:none; }
  .button-quiet:hover,.text-link:hover { color:var(--mint); }
  .hero-note { display:flex; align-items:center; gap:12px; margin-top:57px; color:#71877d; font:11px/1.5 ui-monospace,SFMono-Regular,monospace; }
  .note-rule { width:32px; height:1px; background:#477a69; }
  .hero-art { position:relative; display:grid; min-height:580px; place-items:center; perspective:1300px; isolation:isolate; }
  .hero-glow { position:absolute; width:82%; aspect-ratio:1; border-radius:50%; background:radial-gradient(circle,rgb(42 166 130 / 25%),rgb(26 110 102 / 10%) 38%,transparent 70%); filter:blur(36px); animation:glow-breathe 7s ease-in-out infinite alternate; }
  .orbit { position:absolute; width:86%; aspect-ratio:1; border:1px solid rgb(117 207 177 / 12%); border-radius:50%; transform:rotateX(64deg) rotate(-24deg); }
  .orbit-two { width:105%; transform:rotateX(70deg) rotate(34deg); border-color:rgb(119 153 224 / 10%); }
  .answer-paper { position:relative; z-index:1; width:min(450px,77%); min-height:470px; padding:25px 30px 21px; color:#1a3a31; background:linear-gradient(145deg,#f5fbf6,#dcebe2); border:1px solid rgb(255 255 255 / 80%); border-radius:5px; box-shadow:0 45px 110px rgb(0 0 0 / 50%),0 0 70px rgb(72 190 149 / 12%); transform:rotateY(-13deg) rotateZ(-4deg); animation:paper-float 7s ease-in-out infinite; }
  .paper-top,.paper-foot { display:flex; justify-content:space-between; color:#6d8b7d; font:9px ui-monospace,SFMono-Regular,monospace; letter-spacing:.08em; }
  .paper-body { position:relative; display:grid; align-content:start; gap:21px; min-height:360px; margin-top:36px; padding:24px 16px; border-left:1px solid #e2a7a0; background:repeating-linear-gradient(transparent 0 37px,#dce9e3 38px,#dce9e3 39px); }
  .paper-question { margin:0; color:#214b40; font-size:15px; font-weight:750; line-height:1.5; }
  .handwriting { max-width:315px; margin:0; color:#2f6659; font:italic 15px/1.8 Georgia,serif; transform:rotate(-.7deg); }
  .small-ink { color:#4e7180; font-size:12px; }
  .answer-box { position:absolute; left:4px; right:15px; display:flex; align-items:center; height:40px; border:1px solid rgb(30 172 129 / 70%); border-radius:4px; }
  .answer-box i { position:absolute; inset:-1px auto -1px -1px; width:3px; background:#25b88a; box-shadow:0 0 12px #25b88a; }
  .answer-box span { position:absolute; top:-9px; right:4px; padding:1px 5px; color:#166d54; background:#dff8ed; font:8px ui-monospace,monospace; letter-spacing:.08em; }
  .box-a { top:88px; }.box-b { top:194px; right:42px; border-color:rgb(87 144 190 / 75%); }.box-b i { background:#67aacd; box-shadow:0 0 10px #67aacd; }.box-b span { color:#2c6880; background:#e1f3fa; }
  .paper-foot { margin-top:14px; }
  .data-chip { position:absolute; z-index:2; display:flex; align-items:center; gap:11px; min-width:206px; padding:12px 14px; border:1px solid rgb(151 203 181 / 25%); border-radius:7px; color:var(--ink); background:linear-gradient(140deg,rgb(21 34 32 / 94%),rgb(13 22 23 / 88%)); box-shadow:0 17px 45px rgb(0 0 0 / 34%),inset 0 1px rgb(255 255 255 / 3%); backdrop-filter:blur(14px); }
  .chip-ocr { top:18%; right:0; animation:chip-float 6s ease-in-out infinite; }.chip-rubric { bottom:17%; left:-2%; animation:chip-float 7s ease-in-out -2s infinite; }
  .data-chip { color:#f0f7f3; }
  .data-chip small { color:#a2beb0; }
  .data-chip strong { color:#f0f7f3; }
  .chip-icon { display:grid; width:30px; height:30px; place-items:center; border:1px solid #357e68; border-radius:6px; color:#8ce8c0; font-size:17px; }
  .chip-icon.check { color:#09120e; background:#8ce8c0; }.data-chip small,.data-chip strong { display:block; }.data-chip small { color:#79958a; font:8px ui-monospace,monospace; letter-spacing:.1em; }.data-chip strong { margin-top:4px; font-size:11px; }.data-chip>b { margin-left:auto; color:#7ce2ba; font:11px ui-monospace,monospace; }
  .beam { position:absolute; z-index:0; width:120%; height:1px; background:linear-gradient(90deg,transparent,rgb(130 224 190 / 34%),transparent); transform:rotate(-28deg); }
  .hero-caption { position:absolute; right:0; bottom:4%; display:flex; align-items:center; gap:9px; color:#668378; font:9px ui-monospace,monospace; letter-spacing:.1em; }.caption-line { width:30px; height:1px; background:#43886d; }
  .scroll-cue { position:absolute; bottom:25px; left:0; display:flex; align-items:center; gap:10px; color:#81968d; font-size:11px; text-decoration:none; }.scroll-cue span { width:25px; height:25px; border:1px solid #36584b; border-radius:50%; background:radial-gradient(circle,#87e4bd 0 2px,transparent 3px); }
  .intro-band,.flashlight-section,.control-section,.feature-section { border-top:1px solid var(--line); padding-block:33px 120px; }
  .section-index { color:#739489; }.section-index span { color:#6e8078; }
  .intro-content { display:grid; grid-template-columns:1fr minmax(260px,.6fr); gap:8vw; align-items:end; margin:81px 0 70px; }
  .intro-content h2,.feature-heading h2 { margin:0; font-size:clamp(46px,6.3vw,80px); font-weight:560; letter-spacing:-.075em; line-height:.98; }.intro-content h2 em,.control-copy h2 em,.feature-heading h2 em { color:#85cdb0; font-style:normal; }
  .intro-content>p,.feature-heading>p { max-width:360px; margin:0 0 5px; color:var(--sub); font-size:15px; line-height:1.8; }
  .workflow-list { border-top:1px solid var(--line); }.workflow-row { display:grid; grid-template-columns:80px 1fr 50px; align-items:center; gap:18px; min-height:111px; border-bottom:1px solid var(--line); }.step-number { color:#7fddba; font:12px ui-monospace,monospace; }.workflow-row h3 { margin:0; font-size:18px; font-weight:580; letter-spacing:-.03em; }.workflow-row p { margin:5px 0 0; color:#8fa39a; font-size:13px; }.step-symbol { color:#77cba9; font-size:20px; text-align:right; }
  .flashlight-section { padding-bottom:132px; }.flashlight-heading { display:grid; grid-template-columns:minmax(0,1fr) minmax(240px,.7fr); grid-template-rows:auto auto; align-items:end; column-gap:40px; margin:76px 0 40px; }.flashlight-heading .eyebrow { grid-column:1; grid-row:1; position:static; margin:0 0 14px; }.flashlight-heading h2 { grid-column:1; grid-row:2; font-size:clamp(49px,6.3vw,82px); }.flashlight-heading>p:last-child { grid-column:2; grid-row:2; max-width:300px; margin:0 0 6px; color:var(--sub); font-size:14px; line-height:1.75; }
  .scan-frame { --spot-x:50%; --spot-y:50%; position:relative; overflow:hidden; border:1px solid #375249; border-radius:12px; background:#0e1515; box-shadow:0 38px 100px rgb(0 0 0 / 34%),0 0 55px rgb(41 146 110 / 8%); }
  .scan-toolbar { display:flex; justify-content:space-between; gap:18px; padding:15px 20px; border-bottom:1px solid #263b36; color:#77978b; font:9px ui-monospace,monospace; letter-spacing:.09em; }.scan-toolbar>span:first-child { color:#a9c8b9; }.scan-toolbar i { display:inline-block; width:6px; height:6px; margin-right:7px; border-radius:50%; background:#8ee7be; }
  .scan-content { display:grid; grid-template-columns:1fr .92fr; gap:30px; padding:36px; }.scan-paper { position:relative; overflow:hidden; min-height:360px; padding:28px 30px; color:#224238; background:repeating-linear-gradient(transparent 0 35px,#dce8e0 36px),#f0f6f0; border:1px solid #d4e1d8; border-radius:4px; box-shadow:0 15px 32px rgb(0 0 0 / 18%); }.scan-paper:before { position:absolute; top:0; bottom:0; left:24px; width:1px; content:""; background:#e3aaa1; }.scan-label { margin:0 0 16px; color:#36896a; font:9px ui-monospace,monospace; letter-spacing:.09em; }.scan-paper h3 { margin:0 0 16px; color:#1f5744; font-size:18px; font-weight:720; }.scan-paper p:not(.scan-label) { position:relative; max-width:430px; margin:0 0 15px; color:#356b59; font:italic 14px/1.8 Georgia,serif; }.scan-paper .formula { color:#4d7186!important; font:italic 12px/1.8 Georgia,serif!important; }.region-mark { position:absolute; left:16px; right:23px; height:34px; border:1px solid #2aac7b; border-radius:3px; box-shadow:0 0 0 1px rgb(42 172 123 / 9%); }.mark-one { top:76px; }.mark-two { top:165px; right:70px; border-color:#69a9c9; }
  .extraction-panel { align-self:center; padding:22px 23px; border:1px solid #2e4b41; border-radius:8px; background:linear-gradient(150deg,#15221f,#111a1a); }.panel-label { color:#86d6b1; font:9px ui-monospace,monospace; letter-spacing:.12em; }.extraction-panel h3 { margin:16px 0 10px; color:#e4eee9; font-size:15px; font-weight:650; }.extraction-panel p { margin:0 0 13px; color:#a7bbb1; font-size:12px; line-height:1.8; }.extraction-panel .formula { border-left:2px solid #63c79c; padding-left:11px; color:#b4e4ca; font-family:ui-monospace,monospace; }.panel-foot { display:flex; justify-content:space-between; gap:10px; margin-top:22px; padding-top:13px; border-top:1px solid #293e37; color:#83a195; font:9px ui-monospace,monospace; }.panel-foot i { width:6px; height:6px; margin-right:5px; }.scan-spotlight { position:absolute; inset:0; pointer-events:none; background:radial-gradient(circle 200px at var(--spot-x) var(--spot-y),transparent 0 40%,rgb(5 10 10 / 67%) 100%); mix-blend-mode:multiply; transition:background-position .08s linear; }.spotlight-hint { position:absolute; right:20px; bottom:15px; display:flex; align-items:center; gap:8px; color:#d9eee4; font-size:10px; text-shadow:0 1px 8px #000; }.spotlight-hint :global(svg) { color:#9ff1c8; }.interaction-caption { display:flex; justify-content:center; align-items:center; gap:10px; margin:18px 0 0; color:#79948a; font:9px ui-monospace,monospace; letter-spacing:.06em; }.interaction-caption span { color:#b0eacb; }.interaction-caption b { color:#4d665b; }
  .control-section { padding-bottom:130px; }.control-grid { display:grid; grid-template-columns:.9fr 1fr; gap:10vw; align-items:center; padding-top:85px; }.control-copy .eyebrow { margin-bottom:20px; }.control-copy h2 { font-size:clamp(40px,5.2vw,67px); line-height:1.03; }.control-copy>p:not(.eyebrow) { max-width:475px; margin:24px 0 25px; color:var(--sub); font-size:14px; line-height:1.8; }.text-link { color:#8fe3bd; }
  .comparison-card { padding:23px 26px 16px; border:1px solid #2c4840; border-radius:10px; background:linear-gradient(145deg,rgb(19 31 29 / 97%),rgb(13 21 22 / 94%)); box-shadow:0 24px 70px rgb(0 0 0 / 25%); }.comparison-top,.score-row,.comparison-foot { display:flex; align-items:center; }.comparison-top { justify-content:space-between; gap:14px; padding-bottom:18px; border-bottom:1px solid #2a3d37; color:#769388; font:9px ui-monospace,monospace; letter-spacing:.08em; }.status-live { display:flex; align-items:center; gap:7px; color:#82d6b0; }.status-live i { width:5px; height:5px; }.comparison-question { padding:23px 0; color:#dbe9e2; font-size:15px; line-height:1.65; }.comparison-divider { height:1px; background:#293e37; }.score-row { gap:12px; padding:17px 0; border-bottom:1px solid #293e37; }.score-icon { display:grid; width:32px; height:32px; place-items:center; border:1px solid #426653; border-radius:8px; color:#bbf3d1; font:12px ui-monospace,monospace; }.score-icon.model { border-color:#50627a; color:#c5d7ee; }.score-row>span:nth-child(2) { display:grid; gap:4px; }.score-row small { color:#789087; font:8px ui-monospace,monospace; letter-spacing:.09em; }.score-row strong { color:#dce9e2; font-size:12px; font-weight:550; }.score-row>b { margin-left:auto; color:#dfede6; font-size:17px; font-variant-numeric:tabular-nums; }.score-row>b small { font-size:10px; }.score-row .evidence-mark { color:#9ddfc0; font-size:12px; }.evidence-mark small { font-size:9px; }.comparison-foot { justify-content:space-between; padding-top:13px; color:#72897f; font-size:10px; }.lock-icon { color:#a5c8b3; font-size:19px; }
  .feature-section { padding-bottom:126px; }.feature-heading { display:flex; align-items:end; justify-content:space-between; gap:30px; margin:73px 0 43px; }.feature-heading h2 { font-size:clamp(48px,6vw,78px); }.feature-grid { display:grid; grid-template-columns:1.15fr 1fr 1fr; gap:14px; }.feature-card { min-height:385px; padding:23px; border:1px solid #263d36; border-radius:8px; background:linear-gradient(150deg,rgb(19 30 28 / 91%),rgb(13 20 21 / 94%)); transition:transform .3s cubic-bezier(.2,.7,.2,1),border-color .3s,box-shadow .3s; }.feature-card:hover { transform:translateY(-5px); border-color:#4e806d; box-shadow:0 22px 60px rgb(0 0 0 / 21%); }.feature-top { display:flex; justify-content:space-between; color:#8cb29f; }.feature-mark { color:#7fd9b1; font-size:16px; }.feature-card h3 { margin:26px 0 8px; font-size:17px; font-weight:600; letter-spacing:-.03em; }.feature-card>p { max-width:290px; margin:0; color:#91a69c; font-size:12px; line-height:1.75; }.mini-document { position:relative; display:flex; align-items:center; justify-content:center; height:180px; margin-top:14px; border:1px solid #284239; border-radius:5px; background:radial-gradient(ellipse,#213b32,transparent 75%); }.mini-page { display:flex; width:145px; height:145px; flex-direction:column; justify-content:center; gap:10px; padding:17px; background:#e6f0e9; box-shadow:0 14px 30px rgb(0 0 0 / 30%); transform:rotate(-5deg); }.mini-page span { height:3px; background:#78a38e; }.mini-page .short { width:58%; }.mini-page .long { width:85%; }.mini-annotation { position:absolute; right:12%; bottom:27px; border:1px solid #60c89b; padding:7px 9px; color:#b7f0d1; background:#12221e; font:8px ui-monospace,monospace; letter-spacing:.06em; }.mini-annotation b { margin-left:9px; color:#83e9bb; }.rubric-mini { display:grid; gap:8px; margin-top:31px; padding:15px; border:1px solid #2a423a; border-radius:6px; background:#121c1b; }.rubric-mini div { display:flex; justify-content:space-between; padding:8px 9px; border-radius:4px; color:#b9c9c1; background:#182522; font-size:10px; }.rubric-mini b { color:#8adab4; font:9px ui-monospace,monospace; }.role-pills { display:grid; gap:7px; margin-top:25px; }.role-pills span { display:flex; justify-content:space-between; gap:8px; padding:10px 11px; border:1px solid #2b423a; border-radius:4px; color:#91c7a9; background:#14201e; font:8px ui-monospace,monospace; letter-spacing:.07em; }.role-pills i { color:#81998d; font:9px Inter,system-ui,sans-serif; letter-spacing:0; font-style:normal; }
  .closing { position:relative; display:flex; min-height:550px; overflow:hidden; flex-direction:column; align-items:center; justify-content:center; border:1px solid #29473d; border-radius:10px; padding:80px 30px; text-align:center; background:radial-gradient(ellipse at 50% 110%,rgb(39 156 118 / 23%),transparent 52%),linear-gradient(145deg,#101a18,#0b1112 66%); isolation:isolate; }.closing-glow { position:absolute; z-index:-1; width:500px; height:330px; border-radius:50%; background:#2d9c76; opacity:.13; filter:blur(110px); }.closing .eyebrow { margin:0 0 24px; }.closing h2 { font-size:clamp(51px,7vw,91px); }.closing>p:not(.eyebrow) { margin:22px 0 26px; color:#9fb2a9; font-size:14px; }.closing-orbit { position:absolute; width:640px; height:250px; border:1px solid rgb(120 209 171 / 14%); border-radius:50%; transform:rotate(-18deg); pointer-events:none; }.orbit-b { width:810px; transform:rotate(27deg); border-color:rgb(117 157 201 / 10%); }
  .site-footer { display:grid; grid-template-columns:1fr 1fr auto auto; align-items:center; gap:18px; padding-block:29px 34px; color:#7d9188; font-size:10px; }.footer-brand { display:flex; align-items:center; gap:8px; color:#d4e5dc; font-size:12px; font-weight:700; text-decoration:none; }.footer-brand span { display:grid; width:24px; height:24px; place-items:center; border-radius:7px; color:#07110e; background:#84dfb8; font-size:9px; }.site-footer>a:last-of-type { color:#b3c9bd; text-decoration:none; }.footer-copy { text-align:right; }
  .hero-caption i { display:inline-block; width:4px; height:4px; margin:0 5px 2px; border-radius:50%; background:currentColor; }
  :global(:root[data-theme="light"]) .product-page .hero h1 { color:var(--ink); }
  :global(:root[data-theme="light"]) .product-page .hero h1 span,
  :global(:root[data-theme="light"]) .product-page .flashlight-heading h2 span,
  :global(:root[data-theme="light"]) .product-page .closing h2 span { background-image:linear-gradient(100deg,#1e6048,#278767 60%,#317a80); }
  :global(:root[data-theme="light"]) .product-page .hero-lede,
  :global(:root[data-theme="light"]) .product-page .intro-content>p,
  :global(:root[data-theme="light"]) .product-page .flashlight-heading>p:last-child,
  :global(:root[data-theme="light"]) .product-page .control-copy>p:not(.eyebrow),
  :global(:root[data-theme="light"]) .product-page .feature-heading>p { color:var(--sub); }
  :global(:root[data-theme="light"]) .product-page .eyebrow,
  :global(:root[data-theme="light"]) .product-page .section-index,
  :global(:root[data-theme="light"]) .product-page .feature-tag { color:#267656; }
  :global(:root[data-theme="light"]) .product-page .section-index span { color:#647a70; }
  :global(:root[data-theme="light"]) .product-page .intro-content h2 em,
  :global(:root[data-theme="light"]) .product-page .control-copy h2 em,
  :global(:root[data-theme="light"]) .product-page .feature-heading h2 em { color:#2b795a; }
  :global(:root[data-theme="light"]) .product-page .hero-note { color:#52695e; }
  :global(:root[data-theme="light"]) .product-page .note-rule,
  :global(:root[data-theme="light"]) .product-page .caption-line { background:#52866d; }
  :global(:root[data-theme="light"]) .product-page .button-quiet,
  :global(:root[data-theme="light"]) .product-page .text-link { color:#1e523f; }
  :global(:root[data-theme="light"]) .product-page .button-quiet:hover,
  :global(:root[data-theme="light"]) .product-page .text-link:hover { color:#176d4a; }
  :global(:root[data-theme="light"]) .product-page .scroll-cue { color:#425c50; }
  :global(:root[data-theme="light"]) .product-page .scroll-cue span { border-color:#94b5a3; }
  :global(:root[data-theme="light"]) .product-page .workflow-row h3 { color:#183329; }
  :global(:root[data-theme="light"]) .product-page .workflow-row p { color:#51685d; }
  :global(:root[data-theme="light"]) .product-page .step-number,
  :global(:root[data-theme="light"]) .product-page .step-symbol { color:#267656; }
  :global(:root[data-theme="light"]) .product-page .workflow-row,
  :global(:root[data-theme="light"]) .product-page .workflow-list { border-color:var(--line); }
  :global(:root[data-theme="light"]) .product-page .scan-frame { border-color:#c6d9cd; background:#edf4ef; box-shadow:0 28px 75px rgb(29 72 51 / 12%); }
  :global(:root[data-theme="light"]) .product-page .scan-toolbar { border-color:#d4e2d9; color:#536e60; background:#f8fbf8; }
  :global(:root[data-theme="light"]) .product-page .scan-toolbar>span:first-child { color:#315d48; }
  :global(:root[data-theme="light"]) .product-page .scan-toolbar i { background:#31835d; }
  :global(:root[data-theme="light"]) .product-page .extraction-panel { border-color:#d1e0d6; background:linear-gradient(150deg,#fbfdfb,#edf5ef); box-shadow:0 12px 35px rgb(26 61 43 / 7%); }
  :global(:root[data-theme="light"]) .product-page .panel-label { color:#246c4d; }
  :global(:root[data-theme="light"]) .product-page .extraction-panel h3 { color:#182e24; }
  :global(:root[data-theme="light"]) .product-page .extraction-panel p { color:#455f52; }
  :global(:root[data-theme="light"]) .product-page .extraction-panel .formula { color:#245d48!important; border-color:#40956f; }
  :global(:root[data-theme="light"]) .product-page .panel-foot { color:#496458; border-color:#d5e2d9; }
  :global(:root[data-theme="light"]) .product-page .panel-foot i { background:#31835d; }
  :global(:root[data-theme="light"]) .product-page .scan-spotlight { background:radial-gradient(circle 190px at var(--spot-x) var(--spot-y),rgb(255 255 255 / 0%) 0 35%,rgb(229 240 233 / 30%) 100%); mix-blend-mode:normal; }
  :global(:root[data-theme="light"]) .product-page .spotlight-hint { color:#254e3c; text-shadow:none; }
  :global(:root[data-theme="light"]) .product-page .spotlight-hint :global(svg) { color:#287d58; }
  :global(:root[data-theme="light"]) .product-page .interaction-caption { color:#536d60; }
  :global(:root[data-theme="light"]) .product-page .interaction-caption span { color:#236f4d; }
  :global(:root[data-theme="light"]) .product-page .comparison-card,
  :global(:root[data-theme="light"]) .product-page .feature-card { border-color:var(--panel-border); background:linear-gradient(150deg,#fbfdfb,#f0f6f2); box-shadow:0 16px 44px rgb(25 61 42 / 7%); }
  :global(:root[data-theme="light"]) .product-page .comparison-top { color:#506c5e; border-color:#d7e3db; }
  :global(:root[data-theme="light"]) .product-page .status-live { color:#246d4d; }
  :global(:root[data-theme="light"]) .product-page .status-live i { background:#328458; }
  :global(:root[data-theme="light"]) .product-page .comparison-question { color:#263f33; }
  :global(:root[data-theme="light"]) .product-page .comparison-divider,
  :global(:root[data-theme="light"]) .product-page .score-row { border-color:#d7e3db; }
  :global(:root[data-theme="light"]) .product-page .score-icon { border-color:#a9c9b5; color:#28664b; background:#eef7f1; }
  :global(:root[data-theme="light"]) .product-page .score-icon.model { border-color:#b5c4d2; color:#42627b; background:#eff4f7; }
  :global(:root[data-theme="light"]) .product-page .score-row small { color:#5c7467; }
  :global(:root[data-theme="light"]) .product-page .score-row strong { color:#233d31; }
  :global(:root[data-theme="light"]) .product-page .score-row>b { color:#193e2e; }
  :global(:root[data-theme="light"]) .product-page .score-row .evidence-mark { color:#246b4b; }
  :global(:root[data-theme="light"]) .product-page .comparison-foot { color:#526d5f; }
  :global(:root[data-theme="light"]) .product-page .lock-icon { color:#2d7955; }
  :global(:root[data-theme="light"]) .product-page .feature-mark { color:#267656; }
  :global(:root[data-theme="light"]) .product-page .feature-card h3 { color:#193329; }
  :global(:root[data-theme="light"]) .product-page .feature-card>p { color:#52685c; }
  :global(:root[data-theme="light"]) .product-page .mini-document { border-color:#d1e1d7; background:radial-gradient(ellipse,#e2f2e8,transparent 75%); }
  :global(:root[data-theme="light"]) .product-page .mini-annotation { color:#205d45; border-color:#58aa7e; background:#f2faf4; }
  :global(:root[data-theme="light"]) .product-page .rubric-mini { border-color:#d2e0d7; background:#f3f8f4; }
  :global(:root[data-theme="light"]) .product-page .rubric-mini div { color:#3a5948; background:#e7f1ea; }
  :global(:root[data-theme="light"]) .product-page .rubric-mini b { color:#26704d; }
  :global(:root[data-theme="light"]) .product-page .role-pills span { color:#246b4c; border-color:#d1e2d7; background:#eef6f0; }
  :global(:root[data-theme="light"]) .product-page .role-pills i { color:#50695b; }
  :global(:root[data-theme="light"]) .product-page .closing { border-color:#c8dfd0; background:radial-gradient(ellipse at 50% 108%,rgb(84 183 132 / 17%),transparent 55%),linear-gradient(145deg,#edf7f0,#f8fbf8 70%); }
  :global(:root[data-theme="light"]) .product-page .closing-glow { background:#67bd8f; opacity:.11; }
  :global(:root[data-theme="light"]) .product-page .closing h2 { color:#18342a; }
  :global(:root[data-theme="light"]) .product-page .closing>p:not(.eyebrow) { color:#4d6759; }
  :global(:root[data-theme="light"]) .product-page .closing-orbit { border-color:rgb(44 122 82 / 15%); }
  :global(:root[data-theme="light"]) .product-page .site-footer { color:#536b5e; }
  :global(:root[data-theme="light"]) .product-page .footer-brand { color:#1e4031; }
  :global(:root[data-theme="light"]) .product-page .footer-brand span { color:#fff; background:#2c8061; }
  :global(:root[data-theme="light"]) .product-page .site-footer>a:last-of-type { color:#285e45; }
  @keyframes rise-in { from { opacity:0; transform:translateY(22px); } to { opacity:1; transform:translateY(0); } }
  @keyframes paper-float { 0%,100% { transform:rotateY(-13deg) rotateZ(-4deg) translateY(0); } 50% { transform:rotateY(-9deg) rotateZ(-2deg) translateY(-12px); } }
  @keyframes chip-float { 0%,100% { translate:0 0; } 50% { translate:0 -8px; } }
  @keyframes glow-breathe { from { scale:.92; opacity:.65; } to { scale:1.08; opacity:1; } }
  @media (max-width:900px) { .section-wrap { width:min(100% - 44px,700px); }.hero { grid-template-columns:1fr; padding-top:76px; }.hero-copy { max-width:620px; }.hero-art { min-height:520px; }.hero-note { margin-top:38px; }.intro-content { grid-template-columns:1fr; gap:24px; }.flashlight-heading { display:block; }.flashlight-heading>p:last-child { margin-top:22px; }.scan-content { grid-template-columns:1fr; gap:15px; }.scan-paper { min-height:320px; }.feature-grid { grid-template-columns:1fr 1fr; }.feature-card:first-child { grid-column:1/-1; }.feature-card { min-height:350px; }.control-grid { grid-template-columns:1fr; gap:42px; }.site-footer { grid-template-columns:1fr 1fr; }.footer-copy { text-align:left; } }
  @media (max-width:560px) { .section-wrap { width:calc(100% - 36px); }.hero { min-height:auto; padding:63px 0 89px; }.hero h1 { font-size:clamp(51px,14vw,75px); }.hero-lede { margin-top:22px; font-size:15px; }.hero-actions { gap:16px; }.button-primary { min-height:49px; }.hero-note { margin-top:32px; font-size:9px; }.hero-art { min-height:420px; margin-top:8px; }.answer-paper { width:75%; min-height:355px; padding:18px 18px 15px; }.paper-body { min-height:264px; margin-top:22px; gap:13px; padding:18px 12px; }.paper-question { font-size:12px; }.handwriting { font-size:12px; }.small-ink { font-size:10px; }.box-a { top:70px; }.box-b { top:148px; }.data-chip { min-width:167px; padding:9px; gap:8px; }.chip-ocr { top:8%; right:-5px; }.chip-rubric { bottom:12%; left:-6px; }.chip-icon { width:25px; height:25px; }.data-chip strong { font-size:9px; }.hero-caption { bottom:1%; font-size:7px; }.scroll-cue { bottom:20px; }.intro-band,.flashlight-section,.control-section,.feature-section { padding-block:27px 83px; }.intro-content { margin:54px 0 42px; }.intro-content h2,.feature-heading h2 { font-size:clamp(43px,12vw,62px); }.intro-content>p,.feature-heading>p { font-size:13px; }.workflow-row { grid-template-columns:39px 1fr 24px; gap:10px; min-height:104px; }.workflow-row h3 { font-size:15px; }.workflow-row p { font-size:11px; }.flashlight-heading { margin:60px 0 28px; }.flashlight-heading h2 { font-size:clamp(47px,12vw,66px); }.flashlight-heading .eyebrow { margin:0 0 14px; }.scan-toolbar { flex-wrap:wrap; padding:12px; font-size:7px; }.scan-content { padding:13px; }.scan-paper { min-height:300px; padding:22px 19px 20px 28px; }.scan-paper h3 { font-size:15px; }.scan-paper p:not(.scan-label) { font-size:12px; }.extraction-panel { padding:17px; }.extraction-panel p { font-size:11px; }.scan-spotlight { background:radial-gradient(circle 145px at var(--spot-x) var(--spot-y),transparent 0 40%,rgb(5 10 10 / 58%) 100%); }.spotlight-hint { right:10px; bottom:10px; font-size:8px; }.interaction-caption { flex-wrap:wrap; font-size:7px; }.control-grid { padding-top:57px; }.control-copy h2 { font-size:clamp(39px,10vw,54px); }.comparison-card { padding:17px 15px 12px; }.comparison-top { font-size:7px; }.comparison-question { font-size:13px; }.score-row>b { font-size:14px; }.feature-heading { display:block; margin:54px 0 29px; }.feature-heading>p { margin-top:17px; }.feature-grid { grid-template-columns:1fr; gap:11px; }.feature-card:first-child { grid-column:auto; }.feature-card { min-height:326px; }.feature-card:first-child { min-height:365px; }.closing { min-height:430px; padding-inline:16px; }.closing h2 { font-size:clamp(47px,12vw,67px); }.closing-orbit { width:450px; height:190px; }.site-footer { grid-template-columns:1fr auto; gap:14px 8px; }.site-footer>span:nth-child(2) { grid-row:2; }.footer-copy { grid-column:2; grid-row:2; text-align:right; } }
  @media (prefers-reduced-motion:reduce) { :global(html) { scroll-behavior:auto; }.hero-copy,.answer-paper,.data-chip,.hero-glow { animation:none; }.feature-card,.button-primary { transition:none; } }
</style>
