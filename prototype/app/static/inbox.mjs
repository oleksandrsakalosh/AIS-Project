const endpoint = '/api/notifications';
const localTime = new Intl.DateTimeFormat('sk-SK', {
  timeZone: 'Europe/Bratislava', year: 'numeric', month: 'numeric', day: 'numeric',
  hour: '2-digit', minute: '2-digit', second: '2-digit', timeZoneName: 'shortOffset'
});
const displayTime = value => localTime.format(new Date(value));
const titles = {
  client: {reservation_confirmed: 'Vaša rezervácia bola potvrdená', reservation_cancelled: 'Vaša rezervácia bola zrušená'},
  trainer: {reservation_confirmed: 'Pribudla rezervácia', reservation_cancelled: 'Rezervácia bola zrušená'}
};
const labels = {
  aktivita: 'Aktivita', priestor: 'Miestnosť', starts_at: 'Začiatok', ends_at: 'Koniec', capacity: 'Kapacita'
};

export function setupInbox({api, element, notice, signIn}) {
  const heading = document.querySelector('#inbox-heading');
  const list = document.querySelector('#inbox-items');
  const count = document.querySelector('#inbox-count');
  const refreshButton = document.querySelector('#inbox-refresh');
  const {accountId, role} = heading.dataset;
  let generation = 0;
  let busy = false;
  let refreshNeeded = false;
  let closed = false;
  let paused = false;

  function clearList(message) {
    count.textContent = '';
    list.replaceChildren(element('p', 'empty', message));
  }

  function leave(user) {
    closed = true;
    generation++;
    list.replaceChildren();
    count.textContent = '';
    if (!user) signIn();
    else window.location.replace(user.role === 'client' ? '/schedule' : '/staff');
  }

  async function currentSession(version) {
    const session = await api('/session');
    if (version !== generation || closed) return null;
    if (String(session.user?.id) !== accountId || session.user?.role !== role) {
      leave(session.user);
      return null;
    }
    return session;
  }

  function render(snapshot) {
    count.textContent = `Neprečítané: ${snapshot.unread_count}`;
    list.replaceChildren();
    if (!snapshot.items.length) list.append(element('p', 'empty', 'Nemáte žiadne oznámenia.'));
    for (const item of snapshot.items) {
      const {training, previous, read_at: readAt} = item;
      const card = element('article', 'reservation-row');
      const details = element('div');
      details.append(
        element('time', 'date-label', displayTime(item.created_at)),
        element('h2', '', titles[role][item.kind] || 'Tréning bol upravený'),
        element('p', '', `${training.aktivita} · ${training.priestor}`),
        element('p', 'muted', `${displayTime(training.starts_at)} – ${displayTime(training.ends_at)}`)
      );
      details.firstChild.dateTime = item.created_at;
      if (previous) {
        const changes = element('ul', 'inbox-changes');
        for (const [field, before] of Object.entries(previous)) {
          const format = field.endsWith('_at') ? displayTime : String;
          const after = training[field];
          const change = before === after ? format(after) : `${format(before)} → ${format(after)}`;
          changes.append(element('li', '', `${labels[field]}: ${change}`));
        }
        details.append(changes);
      }
      const actions = element('div', 'reservation-side');
      actions.append(element('span', readAt ? 'pill pill-muted' : 'pill', readAt ? 'Prečítané' : 'Neprečítané'));
      if (!readAt) {
        const mark = element('button', 'button button-outline', 'Označiť ako prečítané');
        mark.type = 'button';
        mark.addEventListener('click', () => update(item.notification_id, mark));
        actions.append(mark);
      }
      card.append(details, actions);
      list.append(card);
    }
  }

  async function update(noticeId, markButton) {
    if (busy || closed || paused || document.hidden) return;
    busy = true;
    const version = ++generation;
    refreshButton.disabled = true;
    list.setAttribute('aria-busy', 'true');
    const isCurrent = () => version === generation && !closed;
    const isMark = noticeId !== undefined;
    if (isMark) {
      for (const button of list.querySelectorAll('button')) button.disabled = true;
    } else {
      refreshButton.textContent = 'Obnoviť';
      clearList('Načítavam oznámenia…');
    }
    let confirmedMark = false;
    try {
      const session = await currentSession(version);
      if (!session) return;
      if (isMark) {
        try {
          await api(`${endpoint}/${noticeId}/read`, {
            method: 'PUT', headers: {'X-CSRF-Token': session.csrf_token}
          });
          confirmedMark = true;
          if (isCurrent()) {
            const label = markButton.parentElement.querySelector('.pill');
            label.textContent = 'Prečítané';
            label.classList.add('pill-muted');
            count.textContent = '';
          }
        } catch (error) {
          if (error.status === 401 || error.code === 'forbidden') throw error;
        }
      }
      if (!isCurrent()) return;
      const snapshot = await api(endpoint);
      const verified = await currentSession(version);
      if (!verified || !isCurrent()) return;
      if (verified.csrf_token !== session.csrf_token) {
        refreshNeeded = true;
        return;
      }
      render(snapshot);
      if (isMark) {
        const marked = snapshot.items.some(item => item.notification_id === noticeId && item.read_at);
        notice(marked ? 'Oznámenie je prečítané.' : 'Oznámenie sa nepodarilo označiť. Skúste znova.', !marked);
        if (marked) refreshButton.focus();
      }
    } catch (error) {
      if (!isCurrent()) return;
      if (error.status === 401 || error.code === 'forbidden') {
        leave(error.status === 401 ? null : {role: 'staff'});
        return;
      }
      const message = !isMark ? 'Oznámenia sa nepodarilo načítať.'
        : confirmedMark ? 'Oznámenie je prečítané. Zoznam sa nepodarilo obnoviť.'
        : 'Výsledok označenia sa nepodarilo overiť. Najprv obnovte oznámenia.';
      clearList(message);
      refreshButton.textContent = 'Skúsiť znova';
    } finally {
      busy = false;
      if (!closed && !paused) {
        refreshButton.disabled = false;
        list.setAttribute('aria-busy', 'false');
        if (refreshNeeded && !document.hidden) {
          refreshNeeded = false;
          void update();
        }
      }
    }
  }

  function suspend() {
    generation++;
    if (!paused) clearList('Načítavam oznámenia…');
  }

  function refresh() {
    if (closed || paused) return;
    if (busy) refreshNeeded = true;
    else void update();
  }

  refreshButton.addEventListener('click', refresh);
  document.addEventListener('visibilitychange', () => document.hidden ? suspend() : refresh());
  window.addEventListener('pagehide', suspend);
  window.addEventListener('pageshow', event => { if (event.persisted) refresh(); });
  void update();
  return {
    pause() {
      paused = true;
      refreshNeeded = false;
      suspend();
    },
    resume() {
      paused = false;
      refresh();
    },
  };
}
