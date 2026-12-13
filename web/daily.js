// A task is never automatically sent to a model. Planning creates an editable draft.
const $ = id => document.getElementById(id);
const when = ms => new Date(ms).toLocaleString(undefined, {dateStyle:'medium', timeStyle:'short'});
const overdue = task => !task.done && task.due !== null && task.due <= Date.now();

export function setupDay({request, speak, ready, voice}) {
  const dialog = $('daily'), notice = $('dueNotice'), list = $('dailyList');
  const status = message => { $('dailyStatus').textContent = message; };
  let agent, revision = 0, busy = false, tasks = [], draft = null;

  function badges() {
    const open = tasks.filter(t => !t.done).length, due = tasks.filter(overdue).length;
    $('todayCount').textContent = open || '';
    notice.hidden = !due || dialog.open;
    const text = due === 1 ? '1 reminder due' : due + ' reminders due';
    if (notice.textContent !== text) notice.textContent = text;
  }

  function button(label, onClick) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'quiet';
    b.textContent = label;
    b.onclick = onClick;
    return b;
  }

  function render() {
    badges();
    const open = tasks.filter(t => !t.done);
    $('dailyPlan').disabled = !open.length || busy;
    $('dailyRead').disabled = !open.length || busy || !voice();
    $('taskSubmit').disabled = busy;
    list.replaceChildren();
    $('dailyDate').textContent = new Date().toLocaleDateString(undefined, {weekday:'long', month:'long', day:'numeric'});
    $('dailyTitle').textContent = 'Today with ' + ($('name').value || 'Nova');
    status(tasks.length ? (tasks.length - open.length) + ' of ' + tasks.length + ' complete' : 'Start with one thing you want to finish.');
    for (const task of tasks) {
      const row = document.createElement('li'), title = document.createElement('span');
      const check = document.createElement('input'), label = document.createElement('label');
      row.dataset.done = task.done;
      check.type = 'checkbox';
      check.checked = task.done;
      check.onchange = () => change(task, {done:check.checked});
      title.textContent = task.title;
      label.append(check, title);
      row.append(label);
      if (task.due !== null) {
        const date = document.createElement('small');
        date.textContent = (overdue(task) ? 'Due · ' : '') + when(task.due);
        date.dataset.due = overdue(task);
        title.append(date);
      }
      if (overdue(task)) row.append(button('Snooze 10m', () => change(task, {due:Date.now()+600000})));
      const remove = button('Remove', () => {
        if (confirm('Remove this task from the list?')) change(task, null);
      });
      remove.setAttribute('aria-label', 'Remove ' + task.title);
      row.append(remove);
      list.append(row);
    }
  }

  async function sync(path = '', method = 'GET', data) {
    if (busy) return false;
    const id = ++revision;
    busy = true;
    $('taskSubmit').disabled = true;
    list.inert = true;
    let message;
    try {
      const result = await request('/'+agent+'/tasks'+path, method, data);
      if (id !== revision) return false;
      tasks = result;
      return true;
    } catch (err) {
      if (id !== revision) return false;
      message = err.message;
      if (method !== 'GET') {
        try {
          const current = await request('/'+agent+'/tasks');
          if (id === revision) tasks = current;
        } catch { message += ' Reopen Today to retry.'; }
      }
      return false;
    } finally {
      if (id === revision) {
        busy = false;
        list.inert = false;
        render();
        if (message) status(message);
      }
    }
  }

  function change({id, revision, title, due, done}, patch) {
    const path = '/' + id + '?revision=' + revision;
    return patch ? sync(path, 'PUT', {title, due, done, ...patch}) : sync(path, 'DELETE');
  }

  $('dailyAdd').onsubmit = async e => {
    e.preventDefault();
    const title = $('taskTitle').value.trim(), date = $('taskTime').value;
    const due = date ? new Date(date).getTime() : null;
    if (!title) return status('Enter a task.');
    if (date && (!Number.isFinite(due) || due < 0)) return status('Choose a valid reminder date.');
    if (await sync('', 'POST', {title, due})) {
      if ($('taskTitle').value.trim() === title && $('taskTime').value === date) $('dailyAdd').reset();
      $('taskTitle').focus();
    }
  };
  $('todayOpen').hidden = false;
  if ($('todayStart')) {
    $('todayStart').hidden = false;
    $('todayStart').onclick = () => $('todayOpen').click();
  }
  notice.onclick = $('todayOpen').onclick = () => {
    dialog.showModal();
    badges();
    if (!busy) void sync();
  };
  $('dailyClose').onclick = () => dialog.close();
  dialog.onclose = badges;

  function firstTasks(max) {
    return tasks.filter(t => !t.done).slice(0, max)
      .map(t => t.title + (t.due === null ? '' : ' by ' + when(t.due)));
  }
  $('dailyRead').onclick = () => {
    if (busy || !ready()) return status('Finish the current voice session or reply first.');
    dialog.close();
    const items = firstTasks(3);
    void speak('Next on your list. ' + items.join('. ') + '.');
  };
  $('dailyPlan').onclick = () => {
    if (busy || !ready()) return status('Finish the current voice session or reply first.');
    const prompt = $('prompt');
    if (prompt.value.trim() && prompt.value !== draft) return status('Finish your current chat draft first.');
    draft = 'Suggest a short plan for these tasks. What should I do first?\n' +
      firstTasks(12).map(item => '• ' + item).join('\n');
    dialog.close();
    document.querySelector('[data-page=companion]').click();
    prompt.value = draft;
    prompt.dispatchEvent(new Event('input'));
    prompt.focus();
    prompt.setSelectionRange(0, 0);
    prompt.scrollTop = 0;
  };

  // Background windows can throttle timers. Reconcile as soon as this one returns.
  function tick() {
    if (!busy && dialog.open && list.querySelectorAll('[data-due=true]').length !== tasks.filter(overdue).length) render();
    else badges();
  }
  setInterval(tick, 10000);
  document.addEventListener('visibilitychange', () => {
    tick();
    if (!document.hidden && !busy && !dialog.open) void sync();
  });
  function attachTaskAction(answer) {
    const add = button('Add to Today', () => {
      const title = $('taskTitle');
      if (!title.value) {
        const text = answer.textContent.trim().split(/\r?\n/)[0].replace(/^[-*#\s]+/, '');
        title.value = Array.from(text).slice(0,200).join('');
      }
      $('todayOpen').click();
      title.select();
    });
    add.classList.add('taskFromReply');
    answer.after(add);
  }
  return {attachTaskAction, switchTo(next) {
    if (draft !== null && $('prompt').value === draft) $('prompt').value = '';
    draft = null;
    agent = next;
    tasks = [];
    busy = false;
    dialog.close();
    $('dailyAdd').reset();
    badges();
    void sync();
  }};
}
