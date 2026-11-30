<script lang="ts">
  import { page } from '$app/stores';
  const descriptions: Record<number, string> = {
    403: 'You do not have access to this part of ExamCheck.',
    404: 'We could not find the page you were looking for.',
    500: 'Something went wrong while loading this page.'
  };
</script>

<svelte:head><title>{$page.status} · ExamCheck</title></svelte:head>
<main class="flex min-h-[60vh] items-center justify-center px-6 py-16 text-center" style="color:var(--text)">
  <div class="max-w-md">
    <p class="mb-3 text-sm font-medium" style="color:var(--primary)">{$page.status}</p>
    <h1 class="text-2xl font-semibold tracking-tight">{#if $page.status === 403}Access restricted{:else if $page.status === 404}Page not found{:else}Page unavailable{/if}</h1>
    <p class="mt-3 text-sm" style="color:var(--muted)">{descriptions[$page.status] || 'Please try again or return to your workspace.'}</p>
    <a href="/" class="mt-6 inline-flex rounded-lg px-4 py-2.5 text-sm font-medium text-white no-underline" style="background:var(--primary)">Return to workspace</a>
  </div>
</main>
