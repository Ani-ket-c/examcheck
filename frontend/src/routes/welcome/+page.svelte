<script lang="ts">
 import {onMount} from 'svelte'; import {goto} from '$app/navigation'; import {api,type User} from '$lib/api';
 let user=$state<User|null>(null); let loading=$state(true);
 onMount(async()=>{try{user=await api.getMe()}catch{api.logout();await goto('/login')}finally{loading=false}});
 const home=()=>user?.role==='professor'?'/professor':user?.role==='student'?'/student':'/';
</script>
<svelte:head><title>Welcome · ExamCheck</title></svelte:head>
<main class="flex min-h-[calc(100vh-4rem)] items-center justify-center px-5 py-10"><section class="w-full max-w-xl rounded-3xl border p-8 text-center sm:p-10" style="background:var(--surface);border-color:var(--border)"><div class="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl text-lg font-semibold" style="background:var(--primary-soft);color:var(--primary)">EC</div>{#if loading}<p class="mt-6" style="color:var(--muted)">Finishing account setup…</p>{:else if user}<p class="mt-6 text-xs font-semibold uppercase tracking-[.16em]" style="color:var(--primary)">Welcome to ExamCheck</p><h1 class="mt-3 text-3xl font-semibold">You’re all set, {user.full_name.split(' ')[0]}.</h1><p class="mt-3" style="color:var(--muted)">Your evaluator account is ready. Open your assigned grading queue whenever you’re ready.</p><button onclick={()=>goto(home())} class="mt-7 rounded-xl px-5 py-3 font-medium text-white" style="background:var(--primary)">Open my workspace</button>{/if}</section></main>
