<script lang="ts">
  import { onMount } from 'svelte'; import { api } from '$lib/api';
  let rows = $state<Awaited<ReturnType<typeof api.getAuditEvents>>>([]); let loading=$state(true); let error=$state('');
  onMount(async()=>{try{rows=await api.getAuditEvents()}catch(e){error=e instanceof Error?e.message:'Could not load activity'}finally{loading=false}});
  const stamp=(value:string)=>new Date(value).toLocaleString(undefined,{dateStyle:'medium',timeStyle:'short'});
</script>
<svelte:head><title>Activity log · ExamCheck</title></svelte:head>
<main class="mx-auto w-full max-w-6xl px-5 py-10 sm:px-8"><p class="text-xs font-semibold uppercase tracking-[.18em]" style="color:var(--primary)">Administration</p><h1 class="mt-2 text-3xl font-semibold">Activity log</h1><p class="mt-2" style="color:var(--muted)">A record of grading, assignment, publication, and review changes.</p>
  {#if loading}<div class="mt-7 rounded-2xl p-8" style="background:var(--surface)">Loading activity…</div>{:else if error}<div role="alert" class="mt-7 rounded-2xl p-6" style="background:var(--surface);color:var(--danger)">{error}</div>{:else if !rows.length}<div class="mt-7 rounded-2xl p-10 text-center" style="background:var(--surface);color:var(--muted)">No recorded activity yet.</div>{:else}<div class="mt-7 space-y-3">{#each rows as row}<article class="flex flex-wrap items-start justify-between gap-4 rounded-2xl border p-5" style="background:var(--surface);border-color:var(--border)"><div><p class="font-medium">{row.action.replaceAll('_',' ')}</p><p class="mt-1 text-sm" style="color:var(--muted)">{row.actor} · {row.entity_type} · {row.entity_id.slice(0,8)}</p>{#if row.new_value}<p class="mt-2 text-xs" style="color:var(--muted)">{JSON.stringify(row.new_value)}</p>{/if}</div><time class="text-xs" style="color:var(--muted)">{stamp(row.created_at)}</time></article>{/each}</div>{/if}
</main>
