<script lang="ts">
  import '../app.css';
  import { onMount } from 'svelte';
  import { afterNavigate, goto } from '$app/navigation';
  import { page } from '$app/stores';
  import { api, type User } from '$lib/api';
  import { ArrowUpRight, BookOpenCheck, Moon, Sun } from 'lucide-svelte';

  let currentUser = $state<User | null>(null);
  let authReady = $state(false);
  let theme = $state<'light' | 'dark'>('light');
  let themeMode = $state<'system' | 'light' | 'dark'>('system');
  let mobileNavOpen = $state(false);
  let { children } = $props();

  const routeTitles: Record<string, string> = {
    '/': 'Grading queue', '/professor': 'Overview', '/professor/exams': 'Exam setup',
    '/professor/booklets': 'Assignments', '/professor/results': 'Results',
    '/professor/moderation': 'Moderation', '/professor/revaluation': 'Revaluation',
    '/professor/users': 'People', '/professor/audit': 'Activity log',
    '/professor/research': 'Collection activity', '/ta/review': 'Needs review',
    '/ta/history': 'Grading history', '/ta/exams': 'Exam reference',
    '/ta/revaluation': 'Revaluation', '/student': 'My results', '/profile': 'Your profile',
    '/settings': 'Preferences', '/notifications': 'Updates', '/help': 'Help center',
    '/403': 'Access restricted'
  };

  function homeForRole(role: User['role']) {
    return role === 'professor' ? '/professor' : role === 'student' ? '/student' : '/';
  }

  function isPublicPath(path: string) {
    return ['/product', '/login', '/welcome', '/forgot-password'].includes(path)
      || path.startsWith('/invite/') || path.startsWith('/reset-password/');
  }

  function allowedPath(path: string, role: User['role']) {
    if (path === '/login') return true;
    if (path === '/professor' || path.startsWith('/professor/')) return role === 'professor';
    if (path === '/ta' || path.startsWith('/ta/')) return role === 'ta';
    if (path === '/student' || path.startsWith('/student/')) return role === 'student';
    if (path.startsWith('/grade/')) return role === 'ta' || role === 'professor';
    return true;
  }

  async function enforceRoute() {
    if (!authReady) return;
    const path = $page.url.pathname;
    const token = localStorage.getItem('examcheck_token');
    if (!token) {
      currentUser = null;
      if (!isPublicPath(path)) await goto('/login', { replaceState: true });
      return;
    }

    if (!currentUser) {
      try {
        currentUser = await api.getMe();
        localStorage.setItem('examcheck_user', JSON.stringify(currentUser));
      } catch {
        api.logout();
        currentUser = null;
        await goto('/login', { replaceState: true });
        return;
      }
    }
    if (path === '/login') {
      await goto(homeForRole(currentUser.role), { replaceState: true });
    } else if (path === '/') {
      // The root page is the evaluator queue. Keep it for evaluators only.
      if (currentUser.role === 'professor' || currentUser.role === 'student') {
        await goto(homeForRole(currentUser.role), { replaceState: true });
      }
    } else if (!isPublicPath(path) && !allowedPath(path, currentUser.role)) {
      await goto('/403', { replaceState: true });
    }
  }

  afterNavigate(() => {
    mobileNavOpen = false;
    void enforceRoute();
  });

  onMount(async () => {
    const savedTheme = localStorage.getItem('examcheck_theme');
    themeMode = savedTheme === 'dark' || savedTheme === 'light' ? savedTheme : 'dark';
    syncTheme();
    const media = window.matchMedia('(prefers-color-scheme: dark)');
    media.addEventListener('change', syncTheme);
    const token = localStorage.getItem('examcheck_token');
    if (token) {
      try {
        currentUser = await api.getMe();
        localStorage.setItem('examcheck_user', JSON.stringify(currentUser));
      } catch {
        api.logout();
      }
    }
    authReady = true;
    await enforceRoute();
    return () => media.removeEventListener('change', syncTheme);
  });

  function primaryLinks(role: User['role']) {
    if (role === 'professor') return [
      { href: '/professor', label: 'Overview' }, { href: '/professor/exams', label: 'Exams' },
      { href: '/professor/booklets', label: 'Assignments' }, { href: '/professor/results', label: 'Results' }
    ];
    if (role === 'ta') return [
      { href: '/', label: 'My queue' }, { href: '/ta/review', label: 'Needs review' },
      { href: '/ta/history', label: 'History' }, { href: '/ta/exams', label: 'Exam reference' }
    ];
    return [{ href: '/student', label: 'My results' }];
  }

  function secondaryLinks(role: User['role']) {
    if (role === 'professor') return [
      ...primaryLinks(role), { href: '/professor/moderation', label: 'Moderation' },
      { href: '/professor/revaluation', label: 'Revaluation' }, { href: '/professor/users', label: 'People' },
      { href: '/professor/audit', label: 'Activity log' }, { href: '/professor/research', label: 'Collection activity' }
    ];
    if (role === 'ta') return [
      ...primaryLinks(role), { href: '/ta/revaluation', label: 'Revaluation' }, { href: '/help', label: 'Help center' }
    ];
    return primaryLinks(role);
  }

  function activeLink(href: string) {
    const path = $page.url.pathname;
    return href === '/' ? path === '/' : path === href || path.startsWith(`${href}/`);
  }

  function titleForPath(path: string) {
    if (path.startsWith('/grade/')) return 'Grading workspace';
    if (path.startsWith('/student/results/')) return 'Exam result';
    if (path.startsWith('/student/revaluation/')) return 'Revaluation request';
    return routeTitles[path] || 'Workspace';
  }

  function toggleTheme() {
    // Toggle from the visible theme, not the stored "system" mode. Otherwise
    // a dark system preference makes the first click appear to do nothing.
    themeMode = theme === 'dark' ? 'light' : 'dark';
    localStorage.setItem('examcheck_theme', themeMode);
    syncTheme();
  }

  function syncTheme() {
    theme = themeMode === 'system'
      ? (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light')
      : themeMode;
    document.documentElement.dataset.theme = theme;
  }

  async function signOut() {
    api.logout();
    currentUser = null;
    mobileNavOpen = false;
    await goto('/login', { replaceState: true });
  }
</script>

<svelte:head>
  <link rel="icon" type="image/svg+xml" href="/favicon.svg" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin="anonymous" />
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap" rel="stylesheet" />
</svelte:head>

<div class="app-shell min-h-screen flex flex-col font-sans">
  <header class="app-header sticky top-0 z-50">
    <div class="header-main mx-auto flex h-[68px] w-full items-center gap-5 px-4 sm:px-6">
      <a href={currentUser ? homeForRole(currentUser.role) : '/product'} class="brand flex shrink-0 items-center gap-3" aria-label="ExamCheck home">
        <span class="brand-mark"><BookOpenCheck size={20} strokeWidth={2.1} aria-hidden="true" /></span>
        <span class="brand-copy"><strong>ExamCheck</strong><small>Answer-booklet grading</small></span>
      </a>

      {#if currentUser}
        <nav class="primary-nav hidden lg:flex" aria-label="Primary navigation">
          {#each primaryLinks(currentUser.role) as item}
            <a href={item.href} class:active={activeLink(item.href)} aria-current={activeLink(item.href) ? 'page' : undefined}>{item.label}</a>
          {/each}
        </nav>
      {:else if $page.url.pathname === '/product'}
        <nav class="public-nav hidden md:flex" aria-label="Product navigation">
          <a href="/product#how-it-works">Workflow</a>
          <a href="/product#evidence">Evidence view</a>
          <a href="/product#human-review">Human review</a>
        </nav>
      {/if}

      <div class="header-actions ml-auto flex items-center gap-2 sm:gap-3">
        {#if currentUser}
          <button class="mobile-menu lg:hidden" type="button" aria-expanded={mobileNavOpen} aria-controls="mobile-navigation" onclick={() => mobileNavOpen = !mobileNavOpen}>{mobileNavOpen ? 'Close' : 'Menu'}</button>
          <button class="theme-toggle" type="button" onclick={toggleTheme} aria-label="Switch to {theme === 'dark' ? 'light' : 'dark'} mode" title="Switch to {theme === 'dark' ? 'light' : 'dark'} mode">{#if theme === 'dark'}<Sun size={16} strokeWidth={1.9} aria-hidden="true" /><span>Light mode</span>{:else}<Moon size={16} strokeWidth={1.9} aria-hidden="true" /><span>Dark mode</span>{/if}</button>
          <details class="account-menu">
            <summary aria-label="Open account menu">
              <span class="avatar">{(currentUser.full_name || currentUser.username).slice(0, 1).toUpperCase()}</span>
              <span class="account-copy"><strong>{currentUser.full_name || currentUser.username}</strong><small>{currentUser.role === 'ta' ? 'Evaluator' : currentUser.role}</small></span>
              <span class="chevron" aria-hidden="true">⌄</span>
            </summary>
            <div class="account-popover">
              <p>{currentUser.full_name || currentUser.username}<small>{currentUser.username} · {currentUser.role}</small></p>
              <a href="/profile">Your profile</a><a href="/settings">Preferences</a><a href="/notifications">Updates</a>
              <button type="button" onclick={signOut}>Sign out</button>
            </div>
          </details>
        {:else if authReady}
          <button class="theme-toggle" type="button" onclick={toggleTheme} aria-label="Switch to {theme === 'dark' ? 'light' : 'dark'} mode" title="Switch to {theme === 'dark' ? 'light' : 'dark'} mode">{#if theme === 'dark'}<Sun size={16} strokeWidth={1.9} aria-hidden="true" /><span>Light mode</span>{:else}<Moon size={16} strokeWidth={1.9} aria-hidden="true" /><span>Dark mode</span>{/if}</button>
          {#if $page.url.pathname !== '/product'}<a class="product-link" href="/product">Product</a>{/if}
          <a class="sign-in-link" href="/login">Sign in <ArrowUpRight size={15} strokeWidth={2} aria-hidden="true" /></a>
        {:else}
          <span class="header-loading" aria-label="Loading account"></span>
        {/if}
      </div>
    </div>

    {#if currentUser && mobileNavOpen}
      <nav id="mobile-navigation" class="mobile-nav lg:hidden" aria-label="Workspace navigation">
        <p>{currentUser.role === 'professor' ? 'Professor workspace' : currentUser.role === 'ta' ? 'Evaluator workspace' : 'Student workspace'}</p>
        {#each secondaryLinks(currentUser.role) as item}
          <a href={item.href} class:active={activeLink(item.href)} aria-current={activeLink(item.href) ? 'page' : undefined}>{item.label}<span aria-hidden="true">›</span></a>
        {/each}
        <a href="/profile">Your profile</a><a href="/settings">Preferences</a><a href="/notifications">Updates</a>
        <button class="mobile-signout" type="button" onclick={signOut}>Sign out</button>
      </nav>
    {/if}
  </header>

  <div class="workspace-frame">
    {#if currentUser && !$page.url.pathname.startsWith('/grade/')}
      <aside class="desktop-sidebar hidden lg:flex" aria-label="Workspace navigation">
        <p class="sidebar-caption">{currentUser.role === 'professor' ? 'PROFESSOR WORKSPACE' : currentUser.role === 'ta' ? 'EVALUATOR WORKSPACE' : 'STUDENT WORKSPACE'}</p>
        <nav class="sidebar-links" aria-label="Workspace pages">
          {#each secondaryLinks(currentUser.role) as item}
            <a href={item.href} aria-current={activeLink(item.href) ? 'page' : undefined} class:active={activeLink(item.href)}>{item.label}</a>
          {/each}
        </nav>
        <div class="sidebar-footer"><a href="/help">Help center</a><span>Signed in as {currentUser.full_name || currentUser.username}</span></div>
      </aside>
    {/if}
    <main class="page-content">
      {#if currentUser && !$page.url.pathname.startsWith('/grade/')}
        <div class="page-context" aria-label="You are here">
          <a href={homeForRole(currentUser.role)}>Workspace</a><span aria-hidden="true">/</span><strong>{titleForPath($page.url.pathname)}</strong>
        </div>
      {/if}
      {#if !authReady && !isPublicPath($page.url.pathname)}
        <div class="auth-loading" role="status"><span></span><p>Opening your workspace…</p></div>
      {:else}
        {@render children()}
      {/if}
    </main>
  </div>
</div>

<style>
  .app-shell { color: var(--text); background-color: var(--background); background-image: var(--paper-texture); background-attachment:fixed; width:100%; min-width:0; overflow-x:clip; }
  .app-header { background-color:color-mix(in srgb,var(--surface) 86%,transparent); background-image:var(--paper-texture); background-attachment:fixed; border-bottom:1px solid color-mix(in srgb,var(--primary) 17%,var(--border)); box-shadow:0 10px 34px rgb(0 0 0 / 10%),inset 0 1px rgb(255 255 255 / 3%); backdrop-filter:blur(22px) saturate(140%); }
  :global(:root[data-theme="light"]) .app-header { box-shadow:0 10px 34px rgb(31 73 52 / 6%),inset 0 1px #fff; }
  .header-main { max-width:1480px; }
  .brand { color:var(--text); text-decoration:none; }
  .brand-mark { display:grid; width:40px; height:40px; place-items:center; border-radius:12px; background:linear-gradient(145deg,#b3ffe2,#56b998 62%,#2c756d); color:#06110e; box-shadow:0 0 28px rgb(111 211 179 / 22%); }
  :global(:root[data-theme="light"]) .brand-mark { background:linear-gradient(145deg,#bff3dc,#4ea88a); color:#12372d; box-shadow:0 4px 16px rgb(41 111 83 / 18%); }
  .brand-copy { display:flex; flex-direction:column; line-height:1.2; }
  .brand-copy strong { color:var(--text); font-family:var(--font-display); font-size:16px; font-weight:760; letter-spacing:-.045em; }
  .brand-copy small { margin-top:4px; color:var(--muted); font-size:9px; font-weight:600; letter-spacing:.055em; }
  .primary-nav { height:100%; align-items:center; gap:4px; margin-left:14px; }
  .primary-nav a { display:flex; height:38px; align-items:center; border-radius:9px; padding:0 12px; color:var(--muted); font-size:13px; font-weight:550; text-decoration:none; white-space:nowrap; }
  .primary-nav a:hover,.primary-nav a.active { color:var(--primary); background:var(--primary-soft); }
  .public-nav { height:40px; align-items:center; gap:3px; margin-left:auto; border:1px solid color-mix(in srgb,var(--primary) 13%,var(--border)); border-radius:999px; padding:3px; background:color-mix(in srgb,var(--surface-raised) 76%,transparent); }
  .public-nav a { display:inline-flex; height:32px; align-items:center; border-radius:999px; padding:0 13px; color:var(--muted); font-size:11px; font-weight:650; text-decoration:none; transition:color .18s ease,background .18s ease; }
  .public-nav a:hover { color:var(--text); background:color-mix(in srgb,var(--primary-soft) 72%,transparent); }
  .theme-toggle { display:inline-flex; min-width:96px; height:39px; align-items:center; justify-content:center; gap:8px; border:1px solid color-mix(in srgb,var(--primary) 20%,var(--border)); border-radius:999px; padding:0 12px; color:var(--text); background:color-mix(in srgb,var(--surface-raised) 84%,transparent); font-size:10px; font-weight:700; letter-spacing:.01em; cursor:pointer; transition:border-color .18s ease,background .18s ease,transform .18s ease; }
  .theme-toggle:hover { transform:translateY(-1px); border-color:color-mix(in srgb,var(--primary) 55%,var(--border)); background:var(--primary-soft); }
  .theme-toggle :global(svg) { color:var(--primary); }
  .mobile-menu { border:1px solid var(--border); background:var(--surface); color:var(--text); border-radius:9px; padding:7px 10px; font-size:12px; font-weight:600; }
  .account-menu { position:relative; }
  .account-menu summary { display:flex; align-items:center; gap:9px; min-height:42px; cursor:pointer; list-style:none; border:1px solid var(--border); border-radius:11px; padding:4px 10px 4px 5px; }
  .account-menu summary::-webkit-details-marker { display:none; }
  .avatar { display:grid; width:31px; height:31px; place-items:center; flex:none; border-radius:50%; background:var(--primary-soft); color:var(--primary); font-size:13px; font-weight:750; }
  .account-copy { display:flex; min-width:0; flex-direction:column; line-height:1.2; }
  .account-copy strong { max-width:140px; overflow:hidden; color:var(--text); font-size:12px; text-overflow:ellipsis; white-space:nowrap; }
  .account-copy small { margin-top:3px; color:var(--muted); font-size:10px; text-transform:capitalize; }
  .chevron { color:var(--muted); font-size:15px; }
  .account-popover { position:absolute; top:calc(100% + 10px); right:0; z-index:60; width:230px; padding:8px; border:1px solid var(--border); border-radius:13px; background:var(--surface); box-shadow:0 14px 38px rgb(15 23 42 / 13%); }
  .account-popover p { margin:2px 4px 7px; padding:7px 5px 11px; border-bottom:1px solid var(--border); color:var(--text); font-size:13px; font-weight:650; }
  .account-popover p small { display:block; margin-top:3px; color:var(--muted); font-size:11px; font-weight:400; }
  .account-popover a,.account-popover button { display:block; width:100%; border:0; border-radius:8px; padding:9px 10px; background:transparent; color:var(--text); text-align:left; text-decoration:none; font-size:13px; cursor:pointer; }
  .account-popover a:hover { background:var(--surface-raised); }
  .account-popover button { margin-top:5px; border-top:1px solid var(--border); border-radius:0 0 8px 8px; color:var(--danger); }
  .account-popover button:hover { background:color-mix(in srgb,var(--danger) 8%,var(--surface)); }
  .sign-in-link { display:inline-flex; align-items:center; gap:8px; border:1px solid color-mix(in srgb,var(--primary) 48%,transparent); border-radius:999px; padding:9px 16px; background:linear-gradient(120deg,color-mix(in srgb,var(--primary) 93%,white),var(--primary)); color:#082018; text-decoration:none; font-size:11px; font-weight:750; letter-spacing:.01em; box-shadow:0 5px 18px color-mix(in srgb,var(--primary) 15%,transparent),inset 0 1px rgb(255 255 255 / 32%); transition:transform .18s ease,filter .18s ease; }
  :global(:root[data-theme="light"]) .sign-in-link { color:#fff; }
  .sign-in-link:hover { transform:translateY(-1px); filter:brightness(1.04); }
  .product-link { display:inline-flex; min-height:36px; align-items:center; border:1px solid transparent; border-radius:999px; padding:0 14px; color:var(--muted); text-decoration:none; font-size:11px; font-weight:650; transition:color .18s ease,background .18s ease,border-color .18s ease; }
  .product-link:hover { border-color:color-mix(in srgb,var(--primary) 16%,var(--border)); color:var(--text); background:color-mix(in srgb,var(--primary-soft) 60%,transparent); }
  .header-loading { width:34px; height:34px; border:3px solid var(--border); border-top-color:var(--primary); border-radius:50%; animation:spin .8s linear infinite; }
  @keyframes spin { to { transform:rotate(360deg); } }
  .mobile-nav { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:4px; border-top:1px solid var(--border); background:var(--surface); padding:12px 16px 16px; }
  .mobile-nav p { grid-column:1/-1; margin:2px 8px 5px; color:var(--muted); font-size:10px; font-weight:750; letter-spacing:.12em; text-transform:uppercase; }
  .mobile-nav a { display:flex; align-items:center; justify-content:space-between; border-radius:8px; padding:10px 11px; color:var(--text); font-size:13px; text-decoration:none; }
  .mobile-nav a:hover,.mobile-nav a.active { background:var(--primary-soft); color:var(--primary); }
  .mobile-signout { grid-column:1/-1; margin-top:5px; border:1px solid color-mix(in srgb,var(--danger) 25%,var(--border)); border-radius:9px; background:transparent; color:var(--danger); padding:10px 12px; text-align:left; font-size:13px; font-weight:600; }
  .workspace-frame { display:flex; flex:1; min-width:0; }
  .desktop-sidebar { position:sticky; top:68px; align-self:flex-start; width:240px; min-width:240px; height:calc(100vh - 68px); flex-direction:column; gap:11px; padding:25px 15px 18px; background-color:color-mix(in srgb,var(--surface) 90%,transparent); background-image:var(--paper-texture); background-attachment:fixed; backdrop-filter:blur(12px) saturate(115%); border-right:1px solid var(--border); }
  .sidebar-caption { margin:0 10px 6px; color:var(--muted); font-size:10px; letter-spacing:.12em; font-weight:750; }
  .sidebar-links { display:flex; flex-direction:column; gap:3px; }
  .sidebar-links a,.sidebar-footer a { display:flex; align-items:center; min-height:40px; border-radius:9px; padding:0 11px; color:var(--muted); text-decoration:none; font-size:13px; font-weight:550; }
  .sidebar-links a:hover,.sidebar-footer a:hover { background:var(--surface-raised); color:var(--text); }
  .sidebar-links a.active { background:var(--primary-soft); color:var(--primary); font-weight:650; }
  .sidebar-footer { display:flex; flex-direction:column; gap:2px; margin-top:auto; padding-top:12px; border-top:1px solid var(--border); }
  .sidebar-footer span { padding:8px 11px; color:var(--muted); font-size:10px; line-height:1.5; }
  .page-content { display:flex; flex:1; flex-direction:column; min-width:0; overflow-x:clip; }
  .page-context { display:flex; align-items:center; gap:9px; min-height:38px; padding:8px clamp(16px,3vw,42px); border-bottom:1px solid color-mix(in srgb,var(--border) 65%,transparent); color:var(--muted); font-size:11px; }
  .page-context a { color:var(--muted); text-decoration:none; }
  .page-context a:hover { color:var(--primary); }
  .page-context strong { color:var(--text); font-weight:600; }
  .auth-loading { display:grid; min-height:55vh; align-content:center; justify-items:center; color:var(--muted); font-size:13px; }
  .auth-loading span { width:32px; height:32px; border:3px solid var(--border); border-top-color:var(--primary); border-radius:50%; animation:spin .8s linear infinite; }
  .auth-loading p { margin-top:13px; }
  @media (max-width: 1023px) { .header-main { max-width:none; } }
  @media (max-width: 767px) { .public-nav { display:none; } }
  @media (max-width: 639px) {
    .header-main { height:62px; gap:8px; padding-left:12px; padding-right:12px; }
    .brand { gap:8px; }
    .brand-mark { width:36px; height:36px; border-radius:10px; }
    .brand-copy strong { font-size:15px; }
    .brand-copy small { display:none; }
    .account-menu summary { min-height:38px; padding:3px; }
    .account-copy,.chevron { display:none; }
    .desktop-sidebar { top:62px; }
    .page-context { min-height:34px; }
  }
  :global(:root[data-theme="dark"] .bg-white) { background-color: var(--surface) !important; }
  :global(:root[data-theme="dark"] .bg-slate-50), :global(:root[data-theme="dark"] .bg-slate-100) { background-color: var(--surface-raised) !important; }
  :global(:root[data-theme="dark"] .text-slate-900), :global(:root[data-theme="dark"] .text-slate-800), :global(:root[data-theme="dark"] .text-slate-700) { color: var(--text) !important; }
  :global(:root[data-theme="dark"] .text-slate-600), :global(:root[data-theme="dark"] .text-slate-500) { color: var(--muted) !important; }
  :global(:root[data-theme="dark"] .border-slate-100), :global(:root[data-theme="dark"] .border-slate-200), :global(:root[data-theme="dark"] .border-slate-300) { border-color: var(--border) !important; }
</style>
