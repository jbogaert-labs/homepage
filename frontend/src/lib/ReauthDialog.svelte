<script>
  import { t } from './i18n.js'
  import { onMount } from 'svelte'
  import { api } from './api.js'
  import Modal from './Modal.svelte'

  // Vraagt de 2FA-code voor een gevoelige actie (terminal openen, sleutel toevoegen, ...).
  // Zonder login (login: er is geen echte sessie op dit toestel) vraagt een gevoelige actie ook thuis een echte login
  // (webcheck 20/12): dan wachtwoord en code, via /auth/login, en daarna geldt dit toestel als ingelogd.
  let { login = false, username = '' } = $props()
  let ingelogd = $state(false)
  let pending = $state(null)
  let code = $state('')
  let password = $state('')
  let full = $derived(login && !ingelogd)
  let error = $state('')
  // Vraagt intussen nog iets een code (twee uploads tegelijk): één code beantwoordt ze allemaal.
  let more = []

  onMount(() => {
    const h = (e) => {
      e.detail.handled = true
      if (pending) { more.push(e.detail); return }
      pending = e.detail
      code = ''
      password = ''
      error = ''
    }
    window.addEventListener('hp:reauth', h)
    return () => window.removeEventListener('hp:reauth', h)
  })

  async function submit(e) {
    e.preventDefault()
    try {
      if (full) {
        const r = await api('/auth/login', { method: 'POST', body: { username, password, code } })
        if (!r.ok) throw new Error(t('auth.code_app'))
        ingelogd = true
        password = ''
      } else {
        await api('/auth/reauth', { method: 'POST', body: { code } })
      }
      const all = [pending, ...more.splice(0)]
      pending = null
      all.forEach((p) => p.resolve())
    } catch (err) {
      error = err.message
    }
  }
  function cancel() {
    const all = [pending, ...more.splice(0)]
    pending = null
    all.forEach((p) => p.reject(new Error(t('alg.geannuleerd'))))
  }
</script>

{#if pending}
  <Modal title="sudo -v" guard={false} onclose={cancel}>
    <form onsubmit={submit}>
      <p class="hint">{t(full ? 'reauth.login_uitleg' : 'reauth.uitleg')}</p>
      {#if full}
        <input type="text" name="username" value={username} autocomplete="username" hidden readonly />
        <label class="lbl" for="ra-pw">{t('auth.wachtwoord')}</label>
        <!-- svelte-ignore a11y_autofocus -->
        <input id="ra-pw" type="password" bind:value={password} autocomplete="current-password" required autofocus />
      {/if}
      <label class="lbl" for="ra-code">{t('auth.code')}</label>
      <!-- svelte-ignore a11y_autofocus -->
      <input id="ra-code" bind:value={code} inputmode="numeric" autocomplete="one-time-code" maxlength="6" required={full} autofocus={!full} />
      <p class="err">{error}</p>
      <div class="row">
        <button class="btn">{t('alg.bevestigen')}</button>
        <button type="button" class="btn alt" onclick={cancel}>{t('alg.annuleren')}</button>
      </div>
    </form>
  </Modal>
{/if}
