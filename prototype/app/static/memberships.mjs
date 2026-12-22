const root = '/api/memberships';
const checkouts = root + '/checkouts';
const recoveryKey = 'pohyb.membership-action';
const uncertain = new Set(['network', 'storage_unavailable', 'internal_error']);
const errors = {
  checkout_pending: 'Už máte uložený výber. Pred ďalším výberom ho najprv zrušte.',
  checkout_not_found: 'Výber sa nenašiel. Skontrolujte históriu.',
  checkout_settled: 'Výber už bol uhradený simuláciou.',
  checkout_abandoned: 'Tento výber bol zrušený.',
  attempt_conflict: 'Identifikátor už patrí inému pokusu. Skontrolujte históriu.',
  renewal_scheduled: 'Obnovenie je už naplánované. Ďalšie bude dostupné po začiatku nového obdobia.',
  plan_not_found: 'Toto členstvo už nie je v ponuke.',
  plan_changed: 'Ponuka sa zmenila. Skontrolujte nové podmienky a vyberte si znova.',
  create_request_conflict: 'Požiadavka už patrí inému výberu. Skontrolujte históriu.',
  csrf_invalid: 'Prihlásenie sa obnovilo. Skontrolujte výber a potvrďte ho znova.'
};
const states = {active: 'Aktívne', pending: 'Čakajúce', expired: 'Expirované'};
const outcomes = {settled: 'Simulácia úspešná', declined: 'Simulácia zamietnutá', timed_out: 'Časový limit simulácie'};
const prices = new Intl.NumberFormat('sk-SK', {style: 'currency', currency: 'EUR'});
const dates = new Intl.DateTimeFormat('sk-SK', {
  timeZone: 'Europe/Bratislava', day: 'numeric', month: 'short', year: 'numeric',
  hour: '2-digit', minute: '2-digit', timeZoneName: 'shortOffset'
});
const when = value => dates.format(new Date(value));
const price = plan => prices.format(plan.amount_minor / 100);
const terms = plan => plan.name === plan.duration_days + ' dní'
  ? plan.name : plan.name + ' · ' + plan.duration_days + ' dní';
const period = item => item.typ + ' · ' + states[item.stav] + ' · ' +
  when(item.valid_from) + ' – ' + when(item.valid_until);
const attemptPath = (id, key) => `${checkouts}/${id}/attempts${key ? '/' + key : ''}`;

function purchaseBlock(item, plans, history) {
  const plan = plans.find(plan => plan.plan_id === item.plan.plan_id);
  if (!plan) return errors.plan_not_found;
  if (Object.keys(item.plan).some(key => plan[key] !== item.plan[key])) return errors.plan_changed;
  if (history.attempts.some(({settlement}) => settlement && history.memberships.some(
    period => period.id_clenstva === settlement.id_clenstva && period.stav === 'pending'
  ))) return errors.renewal_scheduled;
  return '';
}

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

  function choice(item, open, historical = false, allowAbandon = false) {
    const abandoned = item.status === 'abandoned';
    const settled = item.status === 'settled';
    const title = terms(item.plan) + ' · ' + price(item.plan);
    const line = row(title, 'Uložené ' + when(item.created_at) +
      (abandoned ? ' · Zrušené ' + when(item.abandoned_at) : settled ? ' · Uhradené simuláciou' : ' · Bez aktivácie'));
    if (historical && item.status === 'pending') {
      line.append(element('span', 'pill', 'ULOŽENÉ'));
    } else if (!open) {
      line.append(button(item.status === 'pending' ? 'Otvoriť výber' : 'Zobraziť detail', () => load(item.checkout_id)));
    } else if (item.status === 'pending' && (!action || allowAbandon)) {
      line.append(button('Zrušiť výber', () => {
        if (window.confirm('Zrušiť uložený výber „' + title + '“? Vaše členstvo sa nezmení.')) {
          submit({id: item.checkout_id});
        }
      }));
    }
    return line;
  }

  function simulation(item, current, history, block) {
    const section = element('div', 'training-card simulation');
    if (block) {
      section.append(element('p', 'muted', block));
      return section;
    }
    const renewal = current?.stav === 'active';
    const failed = history.attempts.some(attempt => attempt.checkout_id === item.checkout_id);
    section.append(element('h3', '', failed ? 'Nový pokus' : renewal ? 'Obnoviť členstvo' : 'Kúpiť členstvo'));
    section.append(element('p', '', 'Simulácia platby. Nebudú vám účtované žiadne peniaze.'));
    section.append(element('p', 'muted', renewal
      ? 'Pri úspechu začne nové obdobie po skončení aktuálneho (' + when(current.valid_until) + '). Čas určí potvrdenie simulácie.'
      : 'Pri úspechu začne členstvo okamihom potvrdenia simulácie.'));
    const label = element('label', '', 'Výsledok simulácie');
    label.htmlFor = 'simulation-scenario';
    const select = element('select', '');
    select.id = label.htmlFor;
    for (const [value, title] of [['', 'Vyberte výsledok'], ['success', 'Úspech'],
      ['decline', 'Zamietnutie'], ['timeout', 'Časový limit']]) {
      const option = element('option', '', title);
      option.value = value;
      select.append(option);
    }
    const confirm = button('Potvrdiť simuláciu', () => submit({
      id: item.checkout_id, attempt: {attempt_id: crypto.randomUUID(), scenario: select.value}
    }), true);
    confirm.disabled = true;
    select.addEventListener('change', () => { confirm.disabled = !select.value || busy; });
    section.append(label, select, confirm);
    return section;
  }

  function attemptLine(attempt, history, selected) {
    const line = row(outcomes[attempt.outcome], price(attempt) + ' · ' + when(attempt.recorded_at));
    const checkout = history.checkouts.find(item => item.checkout_id === attempt.checkout_id);
    if (checkout) line.firstChild.append(element('p', 'muted', terms(checkout.plan)));
    if (attempt.settlement) {
      const grant = history.memberships.find(item => item.id_clenstva === attempt.settlement.id_clenstva);
      if (grant) line.firstChild.append(element('p', 'muted', period(grant)));
    }
    if (selected !== attempt.attempt_id) {
      line.append(button('Zobraziť výsledok', () => load(attempt.checkout_id, null, false, attempt.attempt_id)));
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

  function render(plans, current, history, detail, selectedAttempt) {
    const label = byId('current-period');
    label.textContent = current ? period(current) : 'Nemáte evidované členstvo';
    label.classList.toggle('membership-inactive', current?.stav !== 'active');
    byId('periods').replaceChildren(...history.memberships.map(item => element('p', 'muted', period(item))));
    if (!history.memberships.length) byId('periods').textContent = 'Zatiaľ nemáte žiadne členstvá.';
    const pending = history.checkouts.find(item => item.status === 'pending');
    const block = pending && purchaseBlock(pending, plans, history);
    saved.replaceChildren();
    if (action) {
      const retry = row(action.attempt ? 'Výsledok neznámy' : 'Výsledok nebol potvrdený',
        action.attempt && block ? block : 'Opätovné odoslanie použije pôvodnú požiadavku.');
      if (!action.attempt || !block) retry.append(button('Odoslať znova', () => submit(action)));
      saved.append(retry);
    }
    if (pending) {
      const open = detail?.checkout_id === pending.checkout_id;
      saved.append(choice(pending, open, false, Boolean(action?.attempt && block)));
      if (open && !action) saved.append(simulation(pending, current, history, block));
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
    const attemptLog = byId('attempt-history');
    attemptLog.replaceChildren(...history.attempts.map(attempt => attemptLine(attempt, history, selectedAttempt)));
    if (!history.attempts.length) attemptLog.textContent = 'Zatiaľ nemáte žiadne pokusy o simulovanú platbu.';
  }

  function lock() {
    busy = true;
    refresh.disabled = true;
    panel.setAttribute('aria-busy', 'true');
    panel.querySelectorAll('button, select').forEach(node => { node.disabled = true; });
  }

  function resolved() {
    action = null;
    clearChoiceRecovery();
  }

  async function load(id, feedback, error = false, selectedAttempt) {
    lock();
    try {
      let result;
      const intent = action?.attempt ? action : null;
      const key = intent?.attempt.attempt_id || selectedAttempt;
      if (intent) id = intent.id;
      if (key) {
        try {
          result = await api(attemptPath(id, key));
        } catch (failure) {
          if (failure.code !== 'attempt_not_found' || !intent) throw failure;
        }
      }
      const [plans, current, history] = await Promise.all([
        api(root + '/plans'), api('/memberships/current'), api(root + '/history')
      ]);
      const recorded = key && history.attempts.find(item => item.attempt_id === key);
      const conflict = intent && recorded &&
        (recorded.checkout_id !== id || recorded.scenario !== intent.attempt.scenario);
      // The write may have committed between the first status lookup and the history read.
      if (intent && !result && recorded && !conflict) result = await api(attemptPath(id, key));
      if (result && (!recorded || result.attempt_id !== key || result.checkout_id !== id ||
          recorded.checkout_id !== id || recorded.scenario !== result.scenario ||
          recorded.outcome !== result.outcome)) {
        throw new Error('Attempt reads changed during refresh');
      }
      if (conflict) {
        feedback = errors.attempt_conflict;
        error = true;
      } else if (result) {
        selectedAttempt = key;
        feedback = outcomes[result.outcome] + '.';
        error = result.outcome !== 'settled';
      }
      const match = action && history.checkouts.find(item => action.body
        ? item.request_id === action.body.request_id : item.checkout_id === action.id);
      if (match) id = match.checkout_id;
      const detail = id && await api(checkouts + '/' + id);
      const snapshotChoice = id && history.checkouts.find(item => item.checkout_id === id);
      if ((detail && snapshotChoice?.status !== detail.status) ||
          (history.memberships.find(item => item.stav === 'active')?.id_clenstva ?? null) !==
          (current.membership?.stav === 'active' ? current.membership.id_clenstva : null)) {
        throw new Error('Membership reads changed during refresh');
      }
      // Do not display another tab's newly signed-in account under the old page header.
      const session = await api('/session');
      if (!session.user) return signIn();
      if (session.user.id !== accountId) return leave('/schedule');
      refreshToken(session.csrf_token);
      if (intent && (result || conflict || detail?.status !== 'pending')) {
        if (!result && !conflict && detail) {
          feedback = errors[detail.status === 'settled' ? 'checkout_settled' : 'checkout_abandoned'];
          error = true;
        }
        resolved();
      } else if (match && !action.attempt && (action.body || detail.status !== 'pending')) {
        const created = Boolean(action.body);
        resolved();
        feedback = detail.status === 'settled' ? errors.checkout_settled
          : detail.status === 'abandoned' ? 'Výber je zrušený.' : 'Výber je uložený.';
        error = !created && detail.status === 'settled';
      }
      if (detail) {
        const pos = history.checkouts.findIndex(item => item.checkout_id === id);
        if (pos >= 0) history.checkouts[pos] = detail;
      }
      render(plans.items, current.membership, history, detail, selectedAttempt);
      refresh.textContent = 'Obnoviť údaje';
      if (feedback) notice(feedback, error);
      else byId('message').hidden = true;
      if (!feedback && detail?.status === 'pending') saved.querySelector('select, button')?.focus();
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
      if (intent.attempt) {
        await api(attemptPath(intent.id), {method: 'POST', body: JSON.stringify(intent.attempt)});
        return load(intent.id);
      }
      const item = intent.body
        ? await api(checkouts, {method: 'POST', body: JSON.stringify(intent.body)})
        : await api(checkouts + '/' + intent.id, {method: 'DELETE'});
      return load(item.checkout_id);
    } catch (failure) {
      if (failure.code === 'unauthorized') return;
      if (failure.code === 'forbidden') return leave('/staff');
      if (uncertain.has(failure.code) || failure.status >= 500 ||
          (intent.attempt && failure.status === 402)) return load();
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
