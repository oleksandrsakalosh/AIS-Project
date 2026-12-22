const root = '/api/memberships';
const checkouts = root + '/checkouts';
const recoveryKey = 'pohyb.membership-action';
const uncertain = new Set(['network', 'storage_unavailable', 'internal_error']);
const errors = {
  checkout_pending: 'Už máte uložený výber. Pred ďalším výberom ho najprv zrušte.',
  checkout_not_found: 'Výber sa nenašiel. Skontrolujte históriu.',
  plan_not_found: 'Toto členstvo už nie je v ponuke.',
  plan_changed: 'Ponuka sa zmenila. Skontrolujte nové podmienky a vyberte si znova.',
  create_request_conflict: 'Požiadavka už patrí inému výberu. Skontrolujte históriu.',
  csrf_invalid: 'Prihlásenie sa obnovilo. Skontrolujte výber a potvrďte ho znova.'
};
const states = {active: 'Aktívne', pending: 'Čakajúce', expired: 'Expirované'};
const prices = new Intl.NumberFormat('sk-SK', {style: 'currency', currency: 'EUR'});
const dates = new Intl.DateTimeFormat('sk-SK', {
  timeZone: 'Europe/Bratislava', dateStyle: 'medium', timeStyle: 'short'
});
const when = value => dates.format(new Date(value));
const price = plan => prices.format(plan.amount_minor / 100);
const terms = plan => plan.name === plan.duration_days + ' dní'
  ? plan.name : plan.name + ' · ' + plan.duration_days + ' dní';
const period = item => item.typ + ' · ' + states[item.stav] + ' · ' +
  when(item.valid_from) + ' – ' + when(item.valid_until);

export function clearChoiceRecovery() {
  try { sessionStorage.removeItem(recoveryKey); } catch { /* No accessible tab storage. */ }
}

export async function setupMemberships({accountId, api, element, notice, messages, signIn, refreshToken}) {
  const byId = id => document.getElementById(id);
  const panel = byId('choices'), refresh = byId('choice-refresh');
  const saved = byId('saved-choice'), offers = byId('choice-plans'), log = byId('choice-history');
  let action, busy = false;

  function leave(path) {
    clearChoiceRecovery();
    panel.replaceChildren();
    document.querySelector('.account')?.remove();
    window.location.replace(path);
  }

  if (Number(panel.dataset.account) !== accountId) return leave('/schedule');
  try {
    const stored = JSON.parse(sessionStorage.getItem(recoveryKey));
    const intent = stored?.action;
    if (stored?.accountId === accountId && (intent?.body?.request_id ||
        (Number.isSafeInteger(intent?.id) && intent.id > 0))) action = intent;
    else clearChoiceRecovery();
  } catch { clearChoiceRecovery(); }

  function button(label, fn, primary = false) {
    const node = element('button', 'button ' + (primary ? 'button-primary' : 'button-outline'), label);
    node.addEventListener('click', () => { if (!busy) fn(); });
    return node;
  }

  function row(title, subtitle) {
    const item = element('div', 'reservation-row');
    const info = element('div');
    info.append(element('strong', '', title), element('p', 'muted', subtitle));
    item.append(info);
    return item;
  }

  function choice(item, open, historical = false) {
    const abandoned = item.status === 'abandoned';
    const title = terms(item.plan) + ' · ' + price(item.plan);
    const line = row(title, 'Uložené ' + when(item.created_at) +
      (abandoned ? ' · Zrušené ' + when(item.abandoned_at) : ' · Bez aktivácie'));
    if (historical && !abandoned) {
      line.append(element('span', 'pill', 'ULOŽENÉ'));
    } else if (!open) {
      line.append(button(abandoned ? 'Zobraziť detail' : 'Otvoriť výber', () => load(item.checkout_id)));
    } else if (!abandoned && !action) {
      line.append(button('Zrušiť výber', () => {
        if (window.confirm('Zrušiť uložený výber „' + title + '“? Vaše členstvo sa nezmení.')) {
          submit({id: item.checkout_id});
        }
      }));
    }
    return line;
  }

  function showPlans(plans, blocked, preview) {
    offers.replaceChildren();
    if (!plans.length) offers.append(element('p', 'muted', 'Momentálne nie sú dostupné žiadne členstvá.'));
    for (const plan of plans) {
      const card = element('article', 'training-card');
      card.append(element('h3', '', terms(plan)), element('p', 'choice-price', price(plan)));
      if (preview === plan) {
        card.classList.add('choice-preview');
        card.append(button('Uložiť výber', () => submit({body: {
          plan_id: plan.plan_id, plan_version: plan.plan_version, request_id: crypto.randomUUID()
        }}), true), button('Späť na ponuku', () => showPlans(plans, false)));
      } else if (!blocked) {
        card.append(button('Vybrať ' + terms(plan), () => showPlans(plans, false, plan)));
      }
      offers.append(card);
      if (preview === plan) card.querySelector('button').focus();
    }
  }

  function render(plans, current, history, detail) {
    const label = byId('current-period');
    label.textContent = current ? period(current) : 'Nemáte evidované členstvo';
    label.classList.toggle('membership-inactive', current?.stav !== 'active');
    byId('periods').replaceChildren(...history.memberships.map(item => element('p', 'muted', period(item))));
    if (!history.memberships.length) byId('periods').textContent = 'Zatiaľ nemáte žiadne členstvá.';
    const pending = history.checkouts.find(item => item.status === 'pending');
    saved.replaceChildren();
    if (action) {
      const retry = row('Výsledok nebol potvrdený', 'Opätovné odoslanie použije pôvodnú požiadavku.');
      retry.append(button('Odoslať znova', () => submit(action)));
      saved.append(retry);
    }
    if (pending) {
      saved.append(choice(pending, detail?.checkout_id === pending.checkout_id));
      saved.append(element('p', 'muted', 'Ak chcete vybrať iné členstvo, najprv zrušte uložený výber.'));
    } else if (!action) saved.textContent = 'Nemáte uložený výber.';
    showPlans(plans, Boolean(pending || action));
    log.replaceChildren();
    if (!history.checkouts.length) log.textContent = 'Zatiaľ ste si nič nevybrali.';
    for (const item of history.checkouts) {
      const opened = item.checkout_id === detail?.checkout_id;
      const line = choice(item, opened, true);
      if (opened && item.status === 'abandoned') line.append(element('span', 'pill pill-muted', 'ZRUŠENÉ'));
      log.append(line);
    }
  }

  function lock() {
    busy = true;
    refresh.disabled = true;
    panel.setAttribute('aria-busy', 'true');
    panel.querySelectorAll('button').forEach(node => { node.disabled = true; });
  }

  function resolved() {
    action = null;
    clearChoiceRecovery();
  }

  async function load(id, feedback, error = false) {
    lock();
    try {
      const [plans, current, history] = await Promise.all([
        api(root + '/plans'), api('/memberships/current'), api(root + '/history')
      ]);
      const match = action && history.checkouts.find(item => action.body
        ? item.request_id === action.body.request_id : item.checkout_id === action.id);
      if (match) id = match.checkout_id;
      const detail = id && await api(checkouts + '/' + id);
      // Do not display another tab's newly signed-in account under the old page header.
      const session = await api('/session');
      if (!session.user) return signIn();
      if (session.user.id !== accountId) return leave('/schedule');
      refreshToken(session.csrf_token);
      if (match && (action.body || detail.status === 'abandoned')) {
        resolved();
        feedback = detail.status === 'pending' ? 'Výber je uložený.' : 'Výber je zrušený.';
        error = false;
      }
      if (detail) {
        const pos = history.checkouts.findIndex(item => item.checkout_id === id);
        if (pos >= 0) history.checkouts[pos] = detail;
      }
      render(plans.items, current.membership, history, detail);
      refresh.textContent = 'Obnoviť údaje';
      if (feedback) notice(feedback, error);
      else byId('message').hidden = true;
      if (detail?.status === 'pending') saved.querySelector('button')?.focus();
    } catch (failure) {
      if (failure.code === 'unauthorized') return;
      if (failure.code === 'forbidden') return leave('/staff');
      if (failure.code === 'checkout_not_found' && id) {
        resolved();
        return await load(null, errors.checkout_not_found, true);
      }
      if (failure.code === 'network' || failure.code === 'storage_unavailable') {
        byId('current-period').textContent = 'Stav členstva sa nepodarilo overiť.';
      }
      refresh.textContent = 'Skúsiť znova';
      notice('Údaje sa nepodarilo overiť. Pred ďalšou zmenou ich načítajte znova.', true);
    } finally {
      busy = false;
      refresh.disabled = false;
      panel.setAttribute('aria-busy', 'false');
    }
  }

  async function submit(intent) {
    try {
      sessionStorage.setItem(recoveryKey, JSON.stringify({accountId, action: intent}));
    } catch {
      notice('Pre bezpečné opakovanie požiadavky povoľte úložisko prehliadača.', true);
      return;
    }
    action = intent;
    lock();
    try {
      const item = intent.body
        ? await api(checkouts, {method: 'POST', body: JSON.stringify(intent.body)})
        : await api(checkouts + '/' + intent.id, {method: 'DELETE'});
      return load(item.checkout_id);
    } catch (failure) {
      if (failure.code === 'unauthorized') return;
      if (failure.code === 'forbidden') return leave('/staff');
      if (uncertain.has(failure.code)) return load();
      resolved();
      return load(null, errors[failure.code] || messages[failure.code] || messages.internal_error, true);
    }
  }

  refresh.addEventListener('click', () => load());
  document.addEventListener('visibilitychange', async () => {
    if (document.hidden || busy) return;
    try {
      const {user} = await api('/session');
      if (!user) return signIn();
      if (user.id !== accountId) leave('/schedule');
    } catch {
      if (!busy) await load();
    }
  });
  window.addEventListener('pageshow', event => { if (event.persisted) window.location.reload(); });
  await load();
}
