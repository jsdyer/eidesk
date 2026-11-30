import {optionsFor,formatCell,previousDates} from './model.mjs';
const el = id => document.getElementById(id);
const node = (tag, text) => { const n = document.createElement(tag); n.textContent = text; return n; };
const ids = ['group','period','a','b','measure'];
const params = new URLSearchParams(location.search);
let config, request = 0;
const cache = new Map();
async function load(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error('Snapshot unavailable');
  return response.json();
}
function select(id, pairs, selected) {
  el(id).replaceChildren(...pairs.map(([key, label]) => new Option(label, key, false, key === selected)));
  el(id).disabled = false;
}
function drawTable(caption, headings, rows) {
  const wrap = node('div', ''); wrap.className = 'scroll';
  const table = node('table',''); table.append(node('caption',caption));
  const header = table.createTHead().insertRow();
  for (const title of headings) { const th = node('th',title); th.scope = 'col'; header.append(th); }
  const body = table.createTBody();
  for (const [label, ...cells] of rows) {
    const tr = body.insertRow(); const th = node('th',label); th.scope='row'; tr.append(th);
    for(const value of cells) tr.append(node('td',value));
  }
  wrap.append(table); return wrap;
}
async function render(changed) {
  const stamp = ++request;
  const first = config.presets[0];
  const key = optionsFor(config.groups, changed ? el('group').value : params.get('group'),first.group);
  select('group', Object.entries(config.groups).map(([k,v])=>[k,v.label]),key);
  if (!cache.has(key)) cache.set(key,load('./data/'+key+'.json').catch(error=>{ cache.delete(key); throw error; }));
  const data = await cache.get(key);
  if (stamp !== request) return;
  const metrics=config.groups[key].metrics;
  const areas = Object.entries(data.areas).sort(([,a],[,b])=>a.name.localeCompare(b.name,'en-CA'));
  const areaOptions = areas.map(([code, record])=>[code,record.name]);
  const defaultPair = config.presets.find(p=>p.group===key) || first;
  const starting = !changed;
  const read = (id,param=id) => starting ? params.get(param) : el(id).value;
  const keys = ['a','b'].map((id,i)=>{
    const previous = changed === 'group' && config.groups[key].table ? null : read(id);
    const code = optionsFor(data.areas,previous,defaultPair[id] in data.areas ? defaultPair[id] : areas[i][0]);
    select(id,areaOptions,code); return code;
  });
  const dates=Object.keys(data.periods).sort().reverse();
  const chosen=optionsFor(data.periods,changed==='group' ? null : read('period'),dates[0]);
  select('period', dates.map(d=>[d,data.periods[d]]),chosen);
  const requested = read('measure','metric');
  const isValid = /^\d+$/.test(requested ?? '') && Number(requested) < metrics.length;
  const defaultMetric = metrics[defaultPair.metric] ? defaultPair.metric : 0;
  const selected = String(isValid && changed !== 'group' ? Number(requested) : defaultMetric);
  select('measure',metrics.map((item,i)=>[String(i),item.name]),selected);
  const measure=metrics[selected];
  const byArea=keys.map(k=>data.areas[k]);
  const content = el('output'); content.replaceChildren();
  const date=node('p',data.periods[chosen]+' · '+measure.name); date.className='date';
  const cards=node('div',''); cards.className='cards';
  for (const area of byArea) {
    const card=node('article',''); card.append(node('h3',area.name),node('strong',formatCell(area.rows[chosen]?.[selected],measure.unit)));
    cards.append(card);
  }
  const names=byArea.map(a=>a.name);
  const values=(d,i,unit)=>byArea.map(a=>formatCell(a.rows[d]?.[i],unit));
  content.append(date,cards,drawTable('All measures for '+data.periods[chosen],['Measure',...names],
    metrics.map((m,i)=>[m.name,...values(chosen,i,m.unit)])));
  const seasonal=Boolean(config.groups[key].table);
  const past=previousDates(data.periods,chosen,seasonal);
  if (past.length) content.append(drawTable(measure.name+(seasonal?' in the same season':' in earlier periods'),
      ['Reference period',...names],past.map(d=>[data.periods[d],...values(d,selected,measure.unit)])));
  el('status').textContent = byArea[0] === byArea[1] ? 'Both selections show the same area.' : '';
  if(changed) {
    const url = new URL(location.href);
    url.search = new URLSearchParams({group:key,period:chosen,a:keys[0],b:keys[1],metric:selected});
    history.replaceState(null,'',url);
  }
}
function failed() { el('status').textContent='The selected table could not be loaded. Open a saved comparison below or reload this page.'; }
try {
  config=await load('./config.json'); await render('');
  for(const id of ids) el(id).addEventListener('change',()=>render(id).catch(failed));
} catch { failed(); }
