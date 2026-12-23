#!/usr/bin/env python3
"""build_v5_14.py — v5.14: trustworthy dates, sync and backups

Source: daddy-duty-v5_13.html if present, otherwise docs/index.html as
committed at v5.13 (the two are identical; the build copies one to the other).

Changes:
  1. Version bump v5.13 → v5.14
  2. No placeholder due date. A due date is either entered or, once the
     pregnancy is confirmed, estimated from the transfer date.
  3. New stage between transfer and a confirmed pregnancy.
  4. One snapshot shape (buildSnap/applySnap) for save, cloud, backup and
     auto-snapshots, so none of them can leave fields out.
  5. Sync compares content instead of clocks and asks before replacing work.
  6. Home card no longer breaks once a journal entry exists.
  7. Neutral example names.
  8. One-time reset: v5.14 starts blank on every device. The earlier data is
     set aside in the browser and can be downloaded from Settings.

This script does NOT commit, push or deploy. Merging the result does.
"""

import os, re, shutil, subprocess, sys
sys.stdout.reconfigure(line_buffering=True)

V5_13_COMMIT = '6b04e587c70909eeec4baaa750cd4a3e3dc88111'
PREV, OUT = 'daddy-duty-v5_13.html', 'daddy-duty-v5_14.html'


def load_env(path='.env'):
    env = {}
    try:
        with open(path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith('#') and '=' in line:
                    k, v = line.split('=', 1)
                    env[k.strip()] = v.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return env


if os.path.exists(PREV):
    src = open(PREV, encoding='utf-8').read()
else:
    src = subprocess.run(['git', 'show', f'{V5_13_COMMIT}:docs/index.html'],
                         capture_output=True, check=True).stdout.decode('utf-8')
print(f'Loaded source: {len(src)} chars')


def patch(old, new, count=1):
    """Replace exactly `count` occurrences, or stop the build."""
    global src
    found = src.count(old)
    assert found == count, f'expected {count}, found {found}: {old[:90]!r}'
    src = src.replace(old, new)


def patch_between(start, end, new):
    """Replace from `start` up to (not including) `end`."""
    global src
    assert src.count(start) == 1, f'start not unique: {start!r}'
    i = src.index(start)
    j = src.index(end, i)
    src = src[:i] + new + src[j:]


# ── 1. Credentials (kept from the source when .env is absent) + version ───────
env = load_env()
for name in ('SUPABASE_URL', 'SUPABASE_ANON_KEY'):
    if env.get(name):
        src = re.sub(rf"const {name}\s*=\s*'[^']*'", f"const {name} = '{env[name]}'", src, count=1)
patch("v5.13 \xb7 cloud sync", "v5.14 \xb7 cloud sync")

# ── 2. Dates and stages ───────────────────────────────────────────────────────
patch("function getDueDate(){return new Date((state.settings.dueDateStr||'2027-05-10')+'T00:00:00');}", r"""
/* ── DATES + STAGES ─────────────────────────────────────────────────────── */
// Pregnancy is dated from 280 days before the due date. A day-5 embryo is
// already 19 days along on transfer day, so the due date is 261 days later.
const TRANSFER_TO_DUE_DAYS = 261;
const OLD_PLACEHOLDER_DUE = '2027-05-10'; // baked in as a default through v5.13

function dayNumber(str){const p=str.split('-').map(Number);return Date.UTC(p[0],p[1]-1,p[2])/86400000;}
function daysBetween(from,to){return dayNumber(to)-dayNumber(from);}
function addDays(str,n){return new Date((dayNumber(str)+n)*86400000).toISOString().slice(0,10);}
function formatLongDate(str){return new Date(str+'T00:00:00').toLocaleDateString('en-US',{month:'long',day:'numeric',year:'numeric'});}
function knownTransferDate(s){return(s.transferDateStr&&s.transferDateStr!=='unknown')?s.transferDateStr:'';}

// '' until there is a real date to show
function getDueDateStr(){
  const s=state.settings||{};
  const transfer=knownTransferDate(s);
  if(transfer&&!s.pregnancyConfirmed)return'';
  return s.dueDateStr||(transfer?addDays(transfer,TRANSFER_TO_DUE_DAYS):'');
}
function getDueDate(){const d=getDueDateStr();return d?new Date(d+'T00:00:00'):null;}

// planning → before-transfer → waiting → pregnant → born
function getJourneyStage(){
  const s=state.settings||{};
  const transfer=knownTransferDate(s);
  if(!transfer)return'planning';
  if(daysBetween(todayStr(),transfer)>0)return'before-transfer';
  if(!s.pregnancyConfirmed)return'waiting';
  return daysBetween(todayStr(),getDueDateStr())<0?'born':'pregnant';
}

const DEFAULT_SETTINGS = {
  name:'', partnerName:'', babyNickname:'',
  familyPath:'gestational-surrogacy',
  dueDateStr:'', currentPhase:'pre-transfer', gcName:'',
  transferDateStr:'', pregnancyConfirmed:false, datesVersion:1,
  gcDistance:null, priorLoss:null, isFirstTimeParent:null, isPartnered:null, birthAttendance:null,
  userRole:null, linkedIpUserId:null, linkedIpCode:null, familyCode:null,
  sectionVisibility:{tasks:'shared',budget:'shared',shopping:'shared',hospitalBag:'shared',journal:'private',myStuffLinks:'shared',myStuffContacts:'shared',myStuffDocuments:'shared'}
};

// Fill defaults and convert dates saved before v5.14. The old placeholder can't
// be told apart from a chosen date, so it is kept only if the transfer date agrees.
function normalizeSettings(saved){
  const s=Object.assign({},DEFAULT_SETTINGS,{datesVersion:0},saved||{});
  s.sectionVisibility=Object.assign({},DEFAULT_SETTINGS.sectionVisibility,s.sectionVisibility);
  if(s.familyPath==='adoption')s.familyPath='ivf';
  if(s.datesVersion!==1){
    const transfer=knownTransferDate(s);
    if(s.dueDateStr===OLD_PLACEHOLDER_DUE&&!(transfer&&Math.abs(daysBetween(addDays(transfer,TRANSFER_TO_DUE_DAYS),s.dueDateStr))<=21))s.dueDateStr='';
    s.pregnancyConfirmed=!!(transfer&&s.dueDateStr&&daysBetween(transfer,todayStr())>=0);
    s.datesVersion=1;
  }
  return s;
}
""".strip())

patch_between("  settings:{\n    name:'', partnerName:''", "  snapshots:[]\n", "  settings:normalizeSettings({}),\n")

# seedIfEmpty(): the saved settings go through normalizeSettings
i = src.index("state.settings=Object.assign({name:''", src.index("function seedIfEmpty(){"))
end = "if(state.settings.familyPath==='adoption')state.settings.familyPath='ivf';"
j = src.index(end, i) + len(end)
src = src[:i] + "state.settings=normalizeSettings(p.settings);" + src[j:]

patch_between("function updateCountdown() {", "function updatePhaseProgress() {", r"""
function updateCountdown() {
  const numEl = document.getElementById('countdown-num');
  if (!numEl) return;
  const c = getCountdown();
  numEl.firstChild.textContent = c.num;
  document.getElementById('countdown-unit').textContent = c.unit;
  document.getElementById('countdown-sub').textContent = c.label;
}

// What the home screen counts, for every stage
function getCountdown() {
  const s = state.settings || {};
  const plural = n => n === 1 ? 'day' : 'days';
  const stage = getJourneyStage();
  if (stage === 'before-transfer') {
    const n = daysBetween(todayStr(), s.transferDateStr);
    return { num:n, unit:plural(n)+' to transfer', label:'Before transfer' };
  }
  if (stage === 'waiting') {
    const n = daysBetween(s.transferDateStr, todayStr());
    return n === 0 ? { num:'Today', unit:'', label:'Transfer day' }
                   : { num:n, unit:plural(n)+' since transfer', label:'Waiting for confirmation' };
  }
  const due = getDueDateStr();
  if (!due) return { num:'—', unit:'no date yet', label:'' };
  const left = daysBetween(todayStr(), due);
  if (left === 0) return { num:'Today', unit:'', label:'Due date' };
  return left > 0 ? { num:left, unit:plural(left)+' to go', label:'' }
                  : { num:-left, unit:plural(-left)+' past due date', label:'' };
}

""".lstrip())

patch_between("function getCurrentLibPhase() {", "function buildSurfaceContext() {", r"""
function getCurrentLibPhase() {
  const stage = getJourneyStage();
  if (stage === 'born') return 'newborn';
  if (stage !== 'pregnant') return 'preparing';
  const week = weeksPregnant();
  if (week <= 13) return 'first';
  if (week <= 27) return 'second';
  return 'third';
}

// Completed weeks, the way a clinic counts them
function weeksPregnant() {
  return Math.floor((280 - daysBetween(todayStr(), getDueDateStr())) / 7);
}

function getGestationalWeek() {
  return getJourneyStage() === 'pregnant' ? weeksPregnant() : null;
}

""".lstrip())

patch("    phaseNameEl.textContent = phaseLabel + ' · ' + fpLabel;",
      "    phaseNameEl.textContent = (getCountdown().label || phaseLabel) + ' · ' + fpLabel;")
patch("""    const today = new Date(); today.setHours(0,0,0,0);
    const msLeft = getDueDate() - today;
    const daysLeft = Math.ceil(msLeft / 86400000);
    const unitEl = daysEl.querySelector('.today-days-unit');
    daysEl.childNodes[0].textContent = daysLeft > 0 ? daysLeft : Math.abs(daysLeft);
    if (unitEl) unitEl.textContent = daysLeft > 0 ? 'days' : 'days old';
""", """    const c = getCountdown();
    const unitEl = daysEl.querySelector('.today-days-unit');
    daysEl.childNodes[0].textContent = c.num;
    if (unitEl) unitEl.textContent = c.unit;
""")

# Settings form
patch("""      <div class="settings-row">
        <label class="settings-field-label">Estimated due date</label>
        <input class="settings-input" type="date" id="s-duedate" oninput="previewSettings()" />
""", """      <div class="settings-row" style="flex-direction:column;align-items:flex-start;gap:8px;">
        <label class="settings-field-label" for="s-duedate">Due date <span class="settings-hint">(leave blank if there isn't one yet)</span></label>
        <input class="settings-input" type="date" id="s-duedate" style="width:100%;" />
""")
patch("""id="s-transferdate" style="flex:1;min-width:160px;" />""",
      """id="s-transferdate" style="flex:1;min-width:160px;" oninput="updateTransferHint(this.value)" />""")
patch("""        <div id="s-transfer-hint" style="font-size:12px;color:var(--ink-soft);line-height:1.6;"></div>
      </div>
""", """        <div id="s-transfer-hint" style="font-size:12px;color:var(--ink-soft);line-height:1.6;"></div>
      </div>
      <div class="settings-row" id="s-confirmed-row" style="display:none;flex-direction:column;align-items:flex-start;gap:8px;">
        <label class="settings-field-label" for="s-confirmed">Pregnancy confirmed by the clinic?</label>
        <select class="settings-select" id="s-confirmed" onchange="updateTransferHint(document.getElementById('s-transferdate').value)">
          <option value="no">Not yet</option>
          <option value="yes">Yes</option>
        </select>
      </div>
""")
patch("document.getElementById('s-duedate').value=s.dueDateStr||'2027-05-10';",
      "document.getElementById('s-duedate').value=s.dueDateStr||'';\n  document.getElementById('s-confirmed').value=s.pregnancyConfirmed?'yes':'no';")
patch_between("function updateTransferHint(val){", "function saveSettings(){", r"""
function updateTransferHint(val){
  const hint=document.getElementById('s-transfer-hint');
  const row=document.getElementById('s-confirmed-row');
  if(!hint||!row)return;
  const known=val&&val!=='unknown';
  const diff=known?daysBetween(todayStr(),val):null;
  row.style.display=known&&diff<=0?'':'none';
  if(!known){hint.textContent=val==='unknown'?'No problem. Add the date once you have it.':'Add your transfer date to see a countdown to it.';return;}
  if(diff>0){hint.textContent=`Transfer in ${diff} day${diff===1?'':'s'}.`;return;}
  if(document.getElementById('s-confirmed').value==='yes'){
    hint.textContent=`With no due date entered, the app estimates ${formatLongDate(addDays(val,TRANSFER_TO_DUE_DAYS))}, assuming a day-5 embryo. Enter your clinic's date when you have it.`;
    return;
  }
  hint.textContent='The app shows no due date or pregnancy week until the clinic confirms.';
}
""".lstrip())
patch("  s.dueDateStr=document.getElementById('s-duedate').value||'2027-05-10';\n",
      "  s.dueDateStr=document.getElementById('s-duedate').value;\n")
patch("  else if(s.transferDateStr!=='unknown')s.transferDateStr='';\n  state.settings=s;",
      "  else if(s.transferDateStr!=='unknown')s.transferDateStr='';\n"
      "  // A new or moved transfer starts unconfirmed again\n"
      "  s.pregnancyConfirmed=!!tdVal&&daysBetween(tdVal,todayStr())>=0&&document.getElementById('s-confirmed').value==='yes';\n"
      "  state.settings=s;")

# Onboarding
patch('id="ob-due" type="date" value="2027-05-10" />', 'id="ob-due" type="date" />', 2)
patch('<div class="ob-label">When is the baby due?</div>', '<div class="ob-label">When is the baby due? <span class="ob-sublabel">(leave blank if there isn’t a date yet)</span></div>')
patch('<div class="ob-label">Due date?</div>', '<div class="ob-label">Due date? <span class="ob-sublabel">(leave blank if there isn’t one yet)</span></div>')
patch("  state.settings.onboardingDone = true;\n",
      "  const obTransferDate = knownTransferDate(state.settings);\n"
      "  state.settings.pregnancyConfirmed = !!(obTransferDate && state.settings.dueDateStr && daysBetween(obTransferDate, todayStr()) >= 0);\n"
      "  state.settings.onboardingDone = true;\n")
src, n = re.subn(r'(<input [^>]*id="(?:ob|s)-name"[^>]*placeholder=")[^"]*"', r'\1e.g. Sam"', src)
assert n == 3, f'expected 3 name inputs, found {n}'
print('  - Dates and stages')

# ── 3. One snapshot shape for save, cloud, backup and auto-snapshots ──────────
patch_between("function save(){\n", "  try{const _r=JSON.stringify(snap)", r"""
function buildSnap(){
  const milestoneStatus=state.milestoneStatus||{};
  return{
    tasks:state.tasks,myStuff:state.myStuff,
    phaseCollapsed:Array.from(state.phaseCollapsed),thisWeek:Array.from(state.thisWeek),
    budget:state.budget,shopping:state.shopping,budgetCustomItems:state.budgetCustomItems,
    journal:state.journal||[],xp:state.xp||0,streak:state.streak||0,lastCheckinDate:state.lastCheckinDate||'',
    readCardIds:state.readCardIds||[],dailyCardLog:state.dailyCardLog||{},hospitalBag:getBag(),
    completedMilestones:Object.keys(milestoneStatus).filter(k=>milestoneStatus[k]==='done'),milestoneStatus,
    mutedTracks:state.mutedTracks||[],mutedSensitivity:state.mutedSensitivity||[],
    questionLog:state.questionLog||{},settings:state.settings||{}
  };
}

// Replace the state with a saved snapshot. Fields the snapshot doesn't have
// (backups made before v5.14 lack some) keep their current value.
function applySnap(d){
  const today=(state.dailyCardLog||{})[todayStr()];
  ['tasks','myStuff','budget','shopping','budgetCustomItems','journal','xp','streak','lastCheckinDate','readCardIds',
   'dailyCardLog','hospitalBag','milestoneStatus','mutedTracks','mutedSensitivity','questionLog'].forEach(k=>{
    if(d[k]!==undefined&&d[k]!==null)state[k]=d[k];
  });
  if(d.phaseCollapsed)state.phaseCollapsed=new Set(d.phaseCollapsed);
  if(d.thisWeek)state.thisWeek=new Set(d.thisWeek);
  if(!d.milestoneStatus)(d.completedMilestones||[]).forEach(tag=>{state.milestoneStatus[tag]='done';});
  state.completedMilestones=Object.keys(state.milestoneStatus).filter(k=>state.milestoneStatus[k]==='done');
  if(d.settings)state.settings=normalizeSettings(d.settings);
  // Keep today's card stable if the snapshot hasn't drawn one
  if(today&&!state.dailyCardLog[todayStr()])state.dailyCardLog[todayStr()]=today;
  initBudgetState();
  save();render();applySettings();renderTopbar();renderStreakStrip();renderMarkReadBtn();
  renderHomeCard();renderShoppingHomeCount();renderBagHomeCount();renderJournalHomeCount();
}

function save(){
  const snap=Object.assign(buildSnap(),{_savedAt:Date.now()});
""".lstrip())
i = src.index("data:JSON.stringify({tasks:state.tasks", src.index("function saveSnapshot(){"))
j = src.index("})};", i) + len("})};")
src = src[:i] + "data:JSON.stringify(buildSnap())};" + src[j:]
patch_between("  const snap={tasks:state.tasks,myStuff:state.myStuff", "  const blob=new Blob(",
              "  const snap=Object.assign(buildSnap(),{exportedAt:new Date().toISOString(),appVersion:'v5.14'});\n")
patch_between("  const d=pendingImportData;\n", "  closeSettings();\n  showToast('Backup restored",
              "  const d=pendingImportData;\n  pendingImportData=null;\n  applySnap(d);\n")
patch_between("    const d=JSON.parse(snaps[idx].data);\n", "    closeSettings();\n    showToast('Snapshot restored",
              "    applySnap(JSON.parse(snaps[idx].data));\n    renderNudge();renderLibHomeProgress();\n")
# createdAt is a number, so .startsWith threw and left the home card half drawn
# as soon as one journal entry existed
patch("some(e => e.createdAt && e.createdAt.startsWith(today))",
      "some(e => e.createdAt && new Date(e.createdAt).toDateString() === new Date().toDateString())")
print('  - Snapshots and backups')

# ── 4. Sync ───────────────────────────────────────────────────────────────────
patch("_syncTimer = setTimeout(pushToCloud, 2500);", "_syncTimer = setTimeout(syncWithCloud, 2500);")
patch_between("async function pushToCloud() {", "function showAuthOverlay() {", r"""
/* ── SYNC ───────────────────────────────────────────────────────────────────
   Each device remembers a fingerprint of the content it last shared with the
   cloud. That tells apart "changed here", "changed elsewhere" and "changed in
   both", which a save time can't: just opening the app saves. Nothing replaces
   unshared work without the user choosing. */
const SYNC_BASE_KEY   = 'firstdad.sync_base';    // { uid, local, cloud }
const SYNC_COPIES_KEY = 'firstdad.sync_copies';  // both sides of the last conflict
const SYNC_VERSION    = 2;                       // marks rows written by this scheme
let _syncRunning = false, _syncAgain = false, _syncPaused = false, _syncConflict = null, _syncCopySaved = false;

// Same text for the same content, whatever order the database returns keys in
function canonical(v) {
  if (Array.isArray(v)) return '[' + v.map(canonical).join(',') + ']';
  if (v && typeof v === 'object') return '{' + Object.keys(v).filter(k => v[k] !== undefined).sort().map(k => JSON.stringify(k) + ':' + canonical(v[k])).join(',') + '}';
  return JSON.stringify(v === undefined ? null : v);
}

// Covers what the user entered. Leaves out what the app changes on its own:
// save time, today's draw, streak resets, collapsed sections, empty budget rows.
function contentFingerprint(d) {
  const emptyRow = canonical(defaultBudgetEntry());
  const budget = {};
  Object.keys(d.budget || {}).forEach(k => { if (canonical(d.budget[k]) !== emptyRow) budget[k] = d.budget[k]; });
  const milestones = d.milestoneStatus || Object.fromEntries((d.completedMilestones || []).map(t => [t, 'done']));
  const text = canonical([
    d.tasks || [], d.myStuff || {}, (d.thisWeek || []).slice().sort(), budget, d.shopping || {}, d.budgetCustomItems || [],
    d.journal || [], d.xp || 0, d.readCardIds || [], d.hospitalBag || null, milestones,
    d.mutedTracks || [], d.mutedSensitivity || [], d.questionLog || {}, normalizeSettings(d.settings)
  ]);
  let a = 0xdeadbeef, b = 0x41c6ce57;
  for (let i = 0; i < text.length; i++) {
    const c = text.charCodeAt(i);
    a = Math.imul(a ^ c, 2654435761); b = Math.imul(b ^ c, 1597334677);
  }
  return text.length + '-' + (a >>> 0).toString(36) + (b >>> 0).toString(36);
}

function getSyncBase() {
  try {
    const base = JSON.parse(localStorage.getItem(SYNC_BASE_KEY));
    return base && _authUser && base.uid === _authUser.id ? base : null;
  } catch { return null; }
}
function setSyncBase(local, cloud) {
  try { localStorage.setItem(SYNC_BASE_KEY, JSON.stringify({ uid: _authUser.id, local, cloud })); }
  catch (e) { console.warn('Could not store sync base:', e); }
}

// → 'push' | 'adopt' | 'same' | 'conflict' | 'wait'
function decideSync(local, cloud, base) {
  const blankDevice = local.settings.onboardingDone !== true; // nothing entered here yet
  if (!cloud || !Array.isArray(cloud.tasks)) return blankDevice ? 'wait' : 'push';
  const lf = contentFingerprint(local), cf = contentFingerprint(cloud);
  if (lf === cf) return 'same';
  if (blankDevice) return 'adopt';
  if (!base) return 'conflict';
  const changedHere = lf !== base.local, changedElsewhere = cf !== base.cloud;
  if (!changedElsewhere) return changedHere ? 'push' : 'same';
  return changedHere ? 'conflict' : 'adopt';
}

async function syncWithCloud() {
  const sb = getSB();
  if (!sb || !_authUser || _syncPaused || _syncConflict) return;
  if (_syncRunning) { _syncAgain = true; return; }
  _syncRunning = true;
  try {
    const { data: row, error } = await sb
      .from('user_app_data')
      .select('data, updated_at')
      .eq('user_id', _authUser.id)
      .maybeSingle();
    if (error) throw error;
    let cloud = row && row.data;
    if (cloud && cloud._syncV !== SYNC_VERSION) { // from before the v5.14 reset
      if (!setAside(OLD_CLOUD_KEY, JSON.stringify(cloud))) throw new Error('No room to set the old cloud copy aside');
      cloud = null;
    }
    const local = buildSnap();
    const action = decideSync(local, cloud, getSyncBase());
    if (action === 'push') {
      const now = new Date();
      const data = JSON.parse(JSON.stringify(Object.assign(local, { _savedAt: now.getTime(), _syncV: SYNC_VERSION })));
      const { error: pushError } = await sb.from('user_app_data').upsert({ user_id: _authUser.id, data, updated_at: now.toISOString() });
      if (pushError) throw pushError;
      const f = contentFingerprint(data);
      setSyncBase(f, f);
    } else if (action === 'adopt') {
      adoptCloud(cloud);
    } else if (action === 'same') {
      setSyncBase(contentFingerprint(local), contentFingerprint(cloud));
    } else if (action === 'conflict') {
      showSyncConflict(local, cloud);
      return;
    }
    setSyncDot('synced');
  } catch (e) {
    setSyncDot('offline');
    console.warn('Sync failed, keeping this device as is:', e);
  } finally {
    _syncRunning = false;
    if (_syncAgain) { _syncAgain = false; debouncedCloudSave(); }
  }
}

function adoptCloud(cloud) {
  applySnap(cloud);
  setSyncBase(contentFingerprint(buildSnap()), contentFingerprint(cloud));
  if (state.settings.onboardingDone) closeOnboarding();
}

async function loadFromCloud() {
  await syncWithCloud();
  if (state.settings.userRole === 'partner' && state.settings.linkedIpCode) setTimeout(fetchPartnerSharedData, 200);
}

// An installed app can sit in the background for days without reloading
document.addEventListener('visibilitychange', () => {
  if (document.visibilityState === 'visible') syncWithCloud();
});

/* ── When both copies changed ── */
function describeCopy(d) {
  const done = (d.tasks || []).filter(t => t.status === 'done').length;
  const entries = (d.journal || []).length;
  const saved = d._savedAt ? new Date(d._savedAt).toLocaleString('en-US', { month:'short', day:'numeric', hour:'numeric', minute:'2-digit' }) : 'unknown';
  return `${done} task${done === 1 ? '' : 's'} done · ${entries} journal entr${entries === 1 ? 'y' : 'ies'} · ${(d.readCardIds || []).length} cards read<br>Last opened or saved: ${saved}`;
}

function showSyncConflict(local, cloud) {
  let savedAt = 0;
  try { savedAt = JSON.parse(localStorage.getItem(STORAGE_KEY))._savedAt; } catch {}
  _syncConflict = JSON.parse(JSON.stringify({ local: Object.assign({}, local, { _savedAt: savedAt }), cloud }));
  try { localStorage.setItem(SYNC_COPIES_KEY, JSON.stringify(Object.assign({ at: new Date().toISOString() }, _syncConflict))); _syncCopySaved = true; }
  catch { _syncCopySaved = false; }
  setSyncDot('pending');
  document.getElementById('sync-local-info').innerHTML = describeCopy(_syncConflict.local);
  document.getElementById('sync-cloud-info').innerHTML = describeCopy(_syncConflict.cloud);
  document.getElementById('sync-backdrop').classList.add('open');
  document.getElementById('sync-modal').classList.add('open');
}

function hideSyncConflict() {
  document.getElementById('sync-backdrop').classList.remove('open');
  document.getElementById('sync-modal').classList.remove('open');
}

function downloadSyncCopies() {
  if (!_syncConflict) return;
  const url = URL.createObjectURL(new Blob([JSON.stringify(_syncConflict, null, 2)], { type: 'application/json' }));
  const a = document.createElement('a');
  a.href = url; a.download = `daddy-duty-both-copies-${todayStr()}.json`;
  document.body.appendChild(a); a.click(); document.body.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 100);
  _syncCopySaved = true;
}

function postponeSync() {
  _syncConflict = null; _syncPaused = true;
  hideSyncConflict(); setSyncDot('offline');
  showToast('Sync is paused on this device. You’ll be asked again next time you open the app.');
}

function resolveSync(choice) {
  if (!_syncConflict) return;
  if (!_syncCopySaved) { showToast('This device is out of storage. Download both copies first.'); return; }
  const { local, cloud } = _syncConflict;
  _syncConflict = null;
  hideSyncConflict();
  if (choice === 'cloud') {
    adoptCloud(cloud);
  } else {
    if (choice === 'both') applySnap(combineSnaps(local, cloud));
    // Sync again from this cloud copy: it pushes, or asks again if the cloud moved meanwhile
    setSyncBase('', contentFingerprint(cloud));
  }
  syncWithCloud();
  showToast(choice === 'both' ? 'Both copies combined' : choice === 'cloud' ? 'Using the cloud copy' : 'Using this device’s copy');
}

// Union of two snapshots. The more recently saved one wins where one value must be
// picked. Anything done, read or packed in either stays so; differing text is kept twice.
function combineSnaps(x, y) {
  const clone = v => JSON.parse(JSON.stringify(v));
  const [a, b] = ((x._savedAt || 0) >= (y._savedAt || 0) ? [x, y] : [y, x]).map(clone);
  const out = a;
  const fill = (p, q) => { Object.keys(q || {}).forEach(k => { if (p[k] === undefined || p[k] === null || p[k] === '') p[k] = q[k]; }); return p; };
  const joinText = (p, q) => !q || (p || '').includes(q) ? (p || '') : !p || q.includes(p) ? q : p + '\n\n' + q;
  const union = (p, q) => Array.from(new Set([...(p || []), ...(q || [])]));

  // Links, contacts, documents. Starter items have a different id on each device.
  const itemIds = {};
  out.myStuff = out.myStuff || {};
  ['links', 'contacts', 'documents'].forEach(bucket => {
    const mine = out.myStuff[bucket] = out.myStuff[bucket] || [];
    const same = (p, q) => canonical(Object.assign({}, p, { id: 0 })) === canonical(Object.assign({}, q, { id: 0 }));
    ((b.myStuff || {})[bucket] || []).forEach(item => {
      const byId = mine.find(m => m.id === item.id);
      const match = byId || mine.find(m => same(m, item));
      if (!match) { mine.push(item); return; }
      if (byId && !same(byId, item)) mine.push(Object.assign({}, item, { id: uid('m_') }));
      itemIds[item.id] = match.id;
    });
  });

  // Tasks, matched by id, then by title for starter tasks
  const taskIds = {}, matched = new Set();
  const byId = new Map(out.tasks.map(t => [t.id, t]));
  (b.tasks || []).forEach(t => {
    (t.attachments || []).forEach(at => { at.id = itemIds[at.id] || at.id; });
    const m = byId.get(t.id) || out.tasks.find(o => !matched.has(o.id) && o.createdBy === 'seed' && t.createdBy === 'seed' && o.title === t.title);
    if (!m) { out.tasks.push(t); return; }
    matched.add(m.id); taskIds[t.id] = m.id;
    if (t.status === 'done') m.status = 'done';
    m.pinned = m.pinned || t.pinned;
    m.dueDate = m.dueDate || t.dueDate;
    m.notes = joinText(m.notes, t.notes);
    m.steps = m.steps || [];
    (t.steps || []).forEach(s => { const o = m.steps.find(e => e.text === s.text); if (!o) m.steps.push(s); else o.done = o.done || s.done; });
    m.attachments = m.attachments || [];
    (t.attachments || []).forEach(at => { if (!m.attachments.some(o => o.type === at.type && o.id === at.id)) m.attachments.push(at); });
  });
  out.thisWeek = union(a.thisWeek, (b.thisWeek || []).map(id => taskIds[id] || id));

  // Journal: two versions of one entry both stay
  out.journal = out.journal || [];
  (b.journal || []).forEach(e => {
    const m = out.journal.find(o => o.id === e.id);
    if (!m) out.journal.push(e);
    else if (m.body !== e.body) out.journal.push(Object.assign({}, e, { id: uid('j_') }));
  });
  out.journal.sort((p, q) => (q.createdAt || 0) - (p.createdAt || 0));

  out.readCardIds = union(a.readCardIds, b.readCardIds);
  out.xp = Math.max(a.xp || 0, b.xp || 0, out.readCardIds.length * 10);
  if ((b.lastCheckinDate || '') > (a.lastCheckinDate || '')) { out.lastCheckinDate = b.lastCheckinDate; out.streak = b.streak; }
  out.dailyCardLog = Object.assign({}, b.dailyCardLog, a.dailyCardLog);

  out.shopping = out.shopping || {};
  Object.entries(b.shopping || {}).forEach(([id, item]) => {
    const m = out.shopping[id];
    if (!m) out.shopping[id] = item;
    else { m.bought = !!(m.bought || item.bought); fill(m, item); }
  });
  out.hospitalBag = out.hospitalBag || {};
  Object.entries(b.hospitalBag || {}).forEach(([tab, items]) => {
    const mine = out.hospitalBag[tab] = out.hospitalBag[tab] || [];
    (items || []).forEach(item => {
      const m = mine.find(o => o.id === item.id && o.text === item.text);
      if (m) m.packed = m.packed || item.packed;
      else if (item.custom || item.packed || !mine.length) mine.push(mine.some(o => o.id === item.id) ? Object.assign({}, item, { id: uid('b_') }) : item);
    });
  });

  out.budget = out.budget || {};
  const emptyRow = canonical(defaultBudgetEntry());
  Object.entries(b.budget || {}).forEach(([id, row]) => {
    const m = out.budget[id];
    if (!m || canonical(m) === emptyRow) { out.budget[id] = row; return; }
    const notes = joinText(m.notes, row.notes);
    fill(m, row); m.notes = notes;
  });
  out.budgetCustomItems = out.budgetCustomItems || [];
  (b.budgetCustomItems || []).forEach(item => { const m = out.budgetCustomItems.find(o => o.id === item.id); if (m) fill(m, item); else out.budgetCustomItems.push(item); });

  const rank = { 'not-started': 1, 'in-progress': 2, 'done': 3 };
  out.milestoneStatus = out.milestoneStatus || {};
  Object.entries(b.milestoneStatus || {}).forEach(([tag, st]) => { if ((rank[st] || 0) > (rank[out.milestoneStatus[tag]] || 0)) out.milestoneStatus[tag] = st; });
  out.questionLog = out.questionLog || {};
  Object.entries(b.questionLog || {}).forEach(([id, entry]) => { const m = out.questionLog[id]; if (!m || (!m.answered && entry.answered)) out.questionLog[id] = entry; });
  out.mutedTracks = union(a.mutedTracks, b.mutedTracks);
  out.mutedSensitivity = union(a.mutedSensitivity, b.mutedSensitivity);
  out.settings = fill(normalizeSettings(a.settings), normalizeSettings(b.settings));
  return out;
}

""".lstrip())
patch("    localStorage.removeItem('firstdad.snapshots');\n",
      "    localStorage.removeItem('firstdad.snapshots');\n"
      "    localStorage.removeItem(SYNC_BASE_KEY);\n    localStorage.removeItem(SYNC_COPIES_KEY);\n"
      "    localStorage.removeItem(OLD_LOCAL_KEY);\n    localStorage.removeItem(OLD_CLOUD_KEY);\n")
patch('<div class="picker-backdrop" id="settings-backdrop"', """<div class="picker-backdrop" id="sync-backdrop"></div>
<div class="picker-modal" id="sync-modal" role="dialog" aria-modal="true" aria-labelledby="sync-title" style="max-width:520px;">
  <div class="picker-header"><h3 id="sync-title">Two copies <em>don't match</em></h3></div>
  <div style="font-size:14px;line-height:1.6;color:var(--ink-soft);padding:16px 24px 24px;">
    <p style="margin-bottom:14px;">This device and the cloud each have changes the other doesn't. Nothing has been replaced.</p>
    <p style="margin-bottom:12px;"><strong style="color:var(--ink);">This device</strong><br><span id="sync-local-info"></span></p>
    <p style="margin-bottom:16px;"><strong style="color:var(--ink);">Cloud copy</strong><br><span id="sync-cloud-info"></span></p>
    <button class="card-btn primary" onclick="resolveSync('both')" style="width:100%;justify-content:center;">Combine both</button>
    <p style="font-size:12px;margin:8px 0 16px;">Keeps every entry and task from both. Anything you deleted on only one of them comes back.</p>
    <div style="display:flex;gap:8px;flex-wrap:wrap;">
      <button class="tiny-btn" onclick="resolveSync('local')">Use this device</button>
      <button class="tiny-btn" onclick="resolveSync('cloud')">Use cloud copy</button>
      <button class="tiny-btn" onclick="downloadSyncCopies()">Download both</button>
      <button class="tiny-btn" onclick="postponeSync()">Decide later</button>
    </div>
  </div>
</div>

<div class="picker-backdrop" id="settings-backdrop\"""")
print('  - Sync')

# ── 5. One-time reset ─────────────────────────────────────────────────────────
patch("/* INIT */\nloadPrefs();\n", r"""
/* ── ONE-TIME RESET (v5.14) ───────────────────────────────────────────────
   Data saved by earlier versions is set aside, not loaded. */
function setAside(key, raw) {
  if (localStorage.getItem(key)) return true; // keep the first copy
  try { localStorage.setItem(key, raw); return true; } catch { return false; }
}
(function resetOnce() {
  if (localStorage.getItem('firstdad.data_epoch') === '2') return;
  const raw = localStorage.getItem(STORAGE_KEY) || localStorage.getItem(LEGACY_KEY_V22);
  localStorage.removeItem('firstdad.snapshots');
  if (raw && !setAside(OLD_LOCAL_KEY, raw)) return; // no room for a copy: change nothing
  localStorage.removeItem(STORAGE_KEY);
  localStorage.removeItem(LEGACY_KEY_V22);
  localStorage.setItem('firstdad.data_epoch', '2');
})();
function downloadOldData() {
  [[OLD_LOCAL_KEY, 'device'], [OLD_CLOUD_KEY, 'cloud']].forEach(([key, from]) => {
    const raw = localStorage.getItem(key);
    if (!raw) return;
    const url = URL.createObjectURL(new Blob([raw], { type: 'application/json' }));
    const a = document.createElement('a');
    a.href = url; a.download = `daddy-duty-before-reset-${from}.json`;
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 100);
  });
}

/* INIT */
loadPrefs();
""".lstrip())
patch("const LEGACY_KEY_V22 = 'firstdad.todo.v2_2';",
      "const LEGACY_KEY_V22 = 'firstdad.todo.v2_2';\n"
      "const OLD_LOCAL_KEY = 'firstdad.before_reset_device';\nconst OLD_CLOUD_KEY = 'firstdad.before_reset_cloud';")
patch("""↓ Export backup file</button>
""", """↓ Export backup file</button>
        <button class="tiny-btn" id="old-data-btn" onclick="downloadOldData()" style="font-size:11px;display:none;">↓ Download data from before the reset</button>
""")
patch("  renderSnapshotsList();\n  toggleGCField(", "  document.getElementById('old-data-btn').style.display=(localStorage.getItem(OLD_LOCAL_KEY)||localStorage.getItem(OLD_CLOUD_KEY))?'':'none';\n  renderSnapshotsList();\n  toggleGCField(")
# The cloud copy may arrive before the setup dialog's delay is over
patch("    setTimeout(showOnboarding, 400);", "    setTimeout(() => { if (!state.settings.onboardingDone) showOnboarding(); }, 400);")
print('  - One-time reset')

# ── 6. Write, then check ──────────────────────────────────────────────────────
for gone in ("dueDateStr||'2027-05-10'", "May 10, 2027", "pushToCloud", "restoreStateFromObject", "appVersion:'v5.13'"):
    assert gone not in src, f'{gone!r} still present'

with open(OUT, 'w', encoding='utf-8') as f:
    f.write(src)
node = shutil.which('node') or '/opt/homebrew/bin/node'
app_script = max(re.findall(r'<script(?!\s+src)[^>]*>(.*?)</script>', src, re.DOTALL), key=len)
with open('/tmp/check_v5_14.js', 'w', encoding='utf-8') as f:
    f.write(app_script)
result = subprocess.run([node, '--check', '/tmp/check_v5_14.js'], capture_output=True, text=True)
assert result.returncode == 0, f'JS syntax error:\n{result.stderr}'

shutil.copy(OUT, 'docs/index.html')
sw = open('docs/sw.js', encoding='utf-8').read()
sw = re.sub(r"daddy-duty-v5-\d+", 'daddy-duty-v5-14', sw)
with open('docs/sw.js', 'w', encoding='utf-8') as f:
    f.write(sw)
print(f'✨ Built {OUT} and docs/. JS syntax OK. Nothing was committed or deployed.')
