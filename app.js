/* DocX 审单台 · 前端逻辑（无框架，单页） */
var API = (function () {
  try { return new URL('../docx-api/', location.href).href.replace(/\/$/, ''); }
  catch (e) { return '/docx-api'; }
})();
var S = { cases: [], cur: null, view: 'list', busy: false, skills: [] };
var V = document.getElementById('view');
var T = document.getElementById('toast');

function esc(s) {
  return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
  });
}
function toast(m) {
  T.textContent = m; T.classList.add('on');
  clearTimeout(T._t); T._t = setTimeout(function () { T.classList.remove('on'); }, 2200);
}
function money(v) {
  if (v == null || v === '' || isNaN(v)) return '—';
  v = Number(v);
  if (Math.abs(v) >= 1e8) return (v / 1e8).toFixed(2).replace(/\.00$/, '') + ' 亿';
  if (Math.abs(v) >= 1e4) return (v / 1e4).toFixed(0) + ' 万';
  return v + ' 元';
}
function lbl(v) {
  return { pass: '通过', warn: '转人工', fail: '退回', na: '不适用' }[v] || '待审';
}
function cls(v) {
  return { pass: 'b-pass', warn: 'b-warn', fail: 'b-fail', na: 'b-na' }[v] || 'b-na';
}
function api(path, opt) {
  return fetch(API + path, opt || {}).then(function (r) {
    return r.json().catch(function () { return { error: 'HTTP ' + r.status }; });
  });
}
function post(path, body) {
  return api(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
    body: JSON.stringify(body || {})
  });
}
function setNav(v) {
  document.getElementById('nav-list').className = v === 'cfg' ? '' : 'on';
  document.getElementById('nav-cfg').className = v === 'cfg' ? 'on' : '';
}
function go(v) { S.view = v; setNav(v); v === 'cfg' ? renderCfg() : renderList(); }

function renderList() {
  var h = ['<div class="row" style="justify-content:space-between;margin-bottom:12px">',
    '<h2 style="margin:0">案件</h2>',
    '<button class="btn sm" id="btn-new" type="button">新建案件</button></div>'];
  if (!S.cases.length) {
    h.push('<div class="card hint">还没有案件。点「新建案件」，填名称与本次申请金额，然后上传合同、发票、流水。</div>');
  }
  S.cases.forEach(function (c) {
    h.push('<button class="case ' + (c.verdict || '') + '" data-id="' + c.id + '" type="button">' +
      '<div class="t">' + esc(c.name) + ' <span class="badge ' + cls(c.verdict) + '">' +
      lbl(c.verdict) + '</span></div>' +
      '<div class="m">' + esc(c.createdAt || '') + ' · ' + (c.files || 0) + ' 份文件 · ' +
      esc(c.status === 'reviewed' ? '已审核' : (c.status === 'uploaded' ? '待审核' : '草稿')) +
      '</div></button>');
  });
  h.push('<div class="hint" style="margin-top:14px">识别在本地离线完成，源文件不外发。' +
    '<a href="source/" style="color:var(--red)">样本与源文件</a> · ' +
    '<a href="demo/" style="color:var(--red)">旧版样本台</a></div>');
  V.innerHTML = h.join('');
  document.getElementById('btn-new').onclick = renderNew;
  Array.prototype.forEach.call(V.querySelectorAll('.case'), function (b) {
    b.onclick = function () { openCase(b.getAttribute('data-id')); };
  });
}

function renderNew() {
  V.innerHTML = '<div class="card"><h2>新建案件</h2>' +
    '<label class="f"><span>案件名称</span><input id="f-name" type="text" placeholder="如：嘉茂奇 2026 年 12 月提款"></label>' +
    '<label class="f"><span>委托人 / 借款人</span><input id="f-app" type="text" placeholder="选填"></label>' +
    '<label class="f"><span>本次申请金额（元）</span><input id="f-ask" type="number" placeholder="如 40000000"></label>' +
    '<label class="f"><span>累计发放上限（合同金额的 %）</span><input id="f-pct" type="number" value="100"></label>' +
    '<div class="row"><button class="btn" id="f-ok" type="button">创建并上传</button>' +
    '<button class="btn ghost" id="f-no" type="button">取消</button></div></div>';
  document.getElementById('f-no').onclick = renderList;
  document.getElementById('f-ok').onclick = function () {
    var name = document.getElementById('f-name').value.trim();
    if (!name) return toast('请填案件名称');
    var d = {
      name: name,
      applicant: document.getElementById('f-app').value.trim(),
      ask: document.getElementById('f-ask').value,
      limitPct: document.getElementById('f-pct').value || 100
    };
    post('/cases', d).then(function (c) {
      if (!c || !c.id) return toast('创建失败：' + ((c && c.error) || '未知'));
      toast('已创建，接着上传源文件');
      S.cases.unshift({ id: c.id, name: c.name, createdAt: c.createdAt, status: 'draft', files: 0 });
      openCase(c.id);
    });
  };
}

function openCase(id) {
  api('/cases/' + id).then(function (c) {
    if (!c || c.error) return toast('打开失败');
    S.cur = c; S.view = 'detail'; setNav('list');
    if (location.hash !== '#/c/' + id) history.replaceState(null, '', '#/c/' + id);
    renderDetail();
  });
}

function renderDetail() {
  var c = S.cur, rv = c.review || {}, st = rv.stages || [];
  var f = rv.facts || {};
  var h = ['<div class="row" style="margin-bottom:12px">' +
    '<button class="btn ghost sm" id="btn-back" type="button">返回</button>' +
    '<span class="hint">' + esc(c.id) + '</span></div>'];
  h.push('<div class="card"><div class="row" style="justify-content:space-between">' +
    '<h2 style="margin:0">' + esc(c.name) + '</h2>' +
    '<span class="badge ' + cls(rv.verdict) + '">' + lbl(rv.verdict) + '</span></div>' +
    '<div class="facts" style="margin-top:12px">' +
    fact('合同金额', money(f['合同金额'])) + fact('申请金额', money(f['申请金额'])) +
    fact('已发放', money(f['已发放'])) + fact('发票合计', money(f['发票合计'])) +
    '</div></div>');

  h.push('<div class="card"><h3>源文件</h3><div id="files"></div>' +
    '<div class="drop" id="drop" style="margin-top:10px">点这里选文件，或把合同 / 发票 / 流水拖进来<br>' +
    '<span class="hint">PDF、图片（PNG/JPG）、Excel、CSV</span></div>' +
    '<input id="picker" type="file" multiple style="display:none">' +
    '<div class="row" style="margin-top:12px"><button class="btn" id="btn-run" type="button">开始审核</button>' +
    '<span class="hint" id="runhint">' + (st.length ? '已出结果，可重跑' : '上传文件后再点') + '</span></div></div>');

  if (st.length) {
    h.push('<div class="card"><h3>14 关结果</h3>' + stageBar(st) + '<div id="gates"></div></div>');
  }
  V.innerHTML = h.join('');
  document.getElementById('btn-back').onclick = renderList;
  renderFiles();
  if (st.length) renderGates(st);
  wireUpload();
  document.getElementById('btn-run').onclick = runReview;
}

function fact(k, v) {
  return '<div class="fact"><div class="k">' + esc(k) + '</div><div class="v">' + esc(v) + '</div></div>';
}
function stageBar(st) {
  var seg = st.map(function (s) {
    var col = { pass: '#00693e', warn: '#c8a24a', fail: 'var(--red)', na: '#d8d8d8' }[s.status] || '#ddd';
    return '<span style="display:inline-block;width:6.4%;height:6px;background:' + col + '"></span>';
  }).join('');
  var n = { pass: 0, warn: 0, fail: 0 };
  st.forEach(function (s) { if (n[s.status] != null) n[s.status]++; });
  return '<div style="display:flex;gap:2px;margin-bottom:10px">' + seg + '</div>' +
    '<div class="hint" style="margin-bottom:10px">通过 ' + n.pass + ' · 转人工 ' + n.warn +
    ' · 退回 ' + n.fail + '</div>';
}
function renderFiles() {
  var c = S.cur, box = document.getElementById('files');
  if (!c.files || !c.files.length) { box.innerHTML = '<div class="hint">还没有文件</div>'; return; }
  box.innerHTML = c.files.map(function (f) {
    var pg = (f.pages || []).map(function (p) { return 'p' + p.page + ' ' + p.kind; }).join(' / ');
    return '<div class="row" style="border-bottom:1px solid var(--line);padding:9px 0">' +
      '<a href="' + API + '/cases/' + c.id + '/files/' + f.id + '" target="_blank" ' +
      'style="color:#000;font-weight:600;text-decoration:none">' + esc(f.name) + '</a>' +
      '<span class="hint">' + Math.round((f.size || 0) / 1024) + ' KB ' + esc(pg) + '</span>' +
      '<button class="btn ghost sm" data-del="' + f.id + '" type="button" style="margin-left:auto">删</button></div>';
  }).join('');
  Array.prototype.forEach.call(box.querySelectorAll('[data-del]'), function (b) {
    b.onclick = function () {
      if (!confirm('删除这份文件？')) return;
      fetch(API + '/cases/' + S.cur.id + '/files/' + b.getAttribute('data-del'), { method: 'DELETE' })
        .then(function (r) { return r.json(); }).then(function (c) {
          if (c && c.id) { S.cur = c; renderDetail(); toast('已删除'); }
        });
    };
  });
}

function wireUpload() {
  var drop = document.getElementById('drop'), pick = document.getElementById('picker');
  drop.onclick = function () { pick.click(); };
  pick.onchange = function () { uploadFiles(pick.files); };
  ['dragenter', 'dragover'].forEach(function (e) {
    drop.addEventListener(e, function (ev) { ev.preventDefault(); drop.classList.add('on'); });
  });
  ['dragleave', 'drop'].forEach(function (e) {
    drop.addEventListener(e, function (ev) { ev.preventDefault(); drop.classList.remove('on'); });
  });
  drop.addEventListener('drop', function (ev) {
    ev.preventDefault();
    if (ev.dataTransfer && ev.dataTransfer.files) uploadFiles(ev.dataTransfer.files);
  });
}
function uploadFiles(list) {
  var arr = Array.prototype.slice.call(list || []);
  if (!arr.length) return;
  var i = 0, bad = 0;
  function one() {
    if (i >= arr.length) {
      toast(bad ? '上传完成，' + bad + ' 个失败' : '已上传 ' + arr.length + ' 份');
      return openCase(S.cur.id);
    }
    var f = arr[i++];
    document.getElementById('drop').innerHTML = '正在上传 ' + esc(f.name) + ' … ' + i + '/' + arr.length;
    fetch(API + '/cases/' + S.cur.id + '/files?name=' + encodeURIComponent(f.name),
      { method: 'POST', body: f }).then(function (r) { return r.json(); })
      .then(function (j) { if (!j || j.error) bad++; one(); })
      .catch(function () { bad++; one(); });
  }
  one();
}
function runReview() {
  if (S.busy) return;
  S.busy = true;
  var b = document.getElementById('btn-run');
  b.disabled = true;
  b.innerHTML = '<span class="spin"></span> 识别与判定中…';
  document.getElementById('runhint').textContent = 'OCR 逐页识别，14 关依次判定，稍等';
  post('/cases/' + S.cur.id + '/run', {}).then(function (c) {
    S.busy = false;
    if (!c || c.error) { b.disabled = false; b.textContent = '开始审核'; return toast('失败：' + ((c && c.error) || '未知')); }
    S.cur = c; renderDetail(); toast('已完成：' + lbl(c.review && c.review.verdict));
    loadCases();
  }).catch(function () { S.busy = false; b.disabled = false; b.textContent = '开始审核'; toast('网络错误'); });
}
function renderGates(st) {
  var box = document.getElementById('gates');
  box.innerHTML = st.map(function (s) {
    var evs = (s.evidence || []).map(function (e) {
      return '<div class="ev">' + esc(e.quote || e.line || '') +
        '<span class="src">' + esc(e.file || '') + (e.page ? ' · 第 ' + e.page + ' 页' : '') + '</span></div>';
    }).join('');
    return '<details class="gate"><summary><span class="gid">' + esc(s.id) + '</span>' +
      '<span><span class="gname">' + esc(s.name) + '</span>' +
      '<div class="gnote">' + esc(s.note || '') + '</div></span>' +
      '<span class="gst badge ' + cls(s.status) + '">' + lbl(s.status) + '</span></summary>' +
      (evs || '<div class="ev hint">本关无原文证据</div>') + '</details>';
  }).join('');
}
function renderCfg() {
  api('/skills').then(function (j) {
    var sk = (j && j.skills) || [];
    S.skills = sk;
    var h = ['<div class="card"><h2>技能配置</h2><div class="hint">14 关技能卡，关掉即跳过该关并标「后台已停用」；改动即时生效，下一次审核按新配置跑。</div><div style="margin-top:12px">'];
    sk.forEach(function (s) {
      h.push('<label class="f" style="display:flex;gap:10px;align-items:center">' +
        '<input type="checkbox" data-sk="' + s.id + '" ' + (s.enabled ? 'checked' : '') + '>' +
        '<span style="margin:0"><b>' + esc(s.id) + '</b> ' + esc(s.name) +
        ' <span class="hint">' + esc(s.grp || '') + '</span></span></label>');
    });
    h.push('</div></div><div class="card"><h3>全局阈值</h3>' +
      '<label class="f"><span>累计发放上限（合同金额 %）</span><input id="c-pct" type="number" value="100"></label>' +
      '<label class="f"><span>金额容差（元）</span><input id="c-tol" type="number" value="200000"></label>' +
      '<button class="btn" id="c-save" type="button">保存阈值</button></div>');
    V.innerHTML = h.join('');
    Array.prototype.forEach.call(V.querySelectorAll('[data-sk]'), function (b) {
      b.onchange = function () {
        post('/skills/' + b.getAttribute('data-sk'), { enabled: b.checked }).then(function () {
          toast(b.getAttribute('data-sk') + (b.checked ? ' 已启用' : ' 已停用'));
        });
      };
    });
    document.getElementById('c-save').onclick = function () {
      post('/settings/rules', {
        limitPct: Number(document.getElementById('c-pct').value || 100),
        tol: Number(document.getElementById('c-tol').value || 200000)
      }).then(function () { toast('阈值已保存'); });
    };
  });
}
function loadCases() {
  return api('/cases').then(function (j) {
    S.cases = (j && j.cases) || [];
    if (S.view === 'list') renderList();
  });
}
document.getElementById('nav-list').onclick = function () {
  history.replaceState(null, '', '#/'); go('list');
};
document.getElementById('nav-cfg').onclick = function () {
  history.replaceState(null, '', '#/cfg'); go('cfg');
};
function boot() {
  var h = location.hash || '';
  if (h.indexOf('#/c/') === 0) { loadCases(); openCase(h.slice(4)); return; }
  if (h === '#/cfg') { go('cfg'); return; }
  loadCases().catch(function () {
    V.innerHTML = '<div class="card">接口没连上。检查后端是否在跑（/docx-api/health），或稍后重试。</div>';
  });
}
boot();
