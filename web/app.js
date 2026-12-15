/**
 * Offline interactive workforce compensation and hiring dashboard.
 * Consumes embedded JSON arrays: people, audit, months, and bands.
 */

const qs = (selector) => document.querySelector(selector);

const SVG_PATHS = {
  grid: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  ranks: 'M3 20v-7h5v7z M10 20V4h5v16z M17 20V9h5v11z',
  check: 'M12 2 3.5 5v6Q4 18 12 22q8-4 8.5-11V5z M8 12l3 3 5-6',
  download: 'M12 3v12 M7 10l5 5 5-5 M4 15v5h16v-5',
  people: 'M16 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2 M9 3a4 4 0 1 0 .01 8A4 4 0 0 0 9 3 M16 3a4 4 0 0 1 0 8 M18 14q4 1 4 7',
  rupee: 'M6 4h13 M6 9h13 M6 4h4a5 5 0 0 1 0 10H7l8 7',
  layers: 'm2 7 10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
  wallet: 'M20 8V6H5a2 2 0 0 1 0-4h12v4 M3 4v15q0 2 2 2h15v-5 M21 11h-5a2.5 2.5 0 0 0 0 5h5z',
  office: 'M3 21h18M5 21V3h10v18 M15 9h5v12M8 7h.5M11 7h.5M8 11h.5M11 11h.5M9 21v-5h2v5',
  date: 'M3 5h18v16H3z M3 10h18M8 3v4M16 3v4',
  down: 'm6 9 6 6 6-6',
  right: 'm9 6 6 6-6 6',
  close: 'm6 6 12 12M6 18 18 6',
  reset: 'M4 11a8 8 0 1 1 2 7M4 4v7h7',
  search: 'M10 3a7 7 0 1 0 .01 14A7 7 0 0 0 10 3 M15 15l6 6',
  code: 'm7 7-5 5 5 5 M17 7l5 5-5 5M14 4l-4 16',
  book: 'M12 6q-5-3-10-1v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
  chart: 'M3 19h18 M4 15l6-6 4 4 7-9 M15 4h6v6',
  gear: 'M12 3 4 7.5v9L12 21l8-4.5v-9z M12 9a3 3 0 1 0 .01 6A3 3 0 0 0 12 9',
  voice: 'M3 8h5l12-5v16L8 14H3z M8 8v6l2 7H6l-2-7',
};

const renderIcon = (name, size = 18) =>
  `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="${SVG_PATHS[name]}"/></svg>`;

const SERIES_COLORS = ['#0f766e', '#2563eb', '#7c3aed', '#d97706', '#e11d48', '#0284c7'];
const DEPT_LIST = [...new Set(people.map((rec) => rec.department))].sort();
const HIRE_YEARS = [...new Set(months.map((ym) => ym.slice(0, 4)))].reverse();

const formatLakhs = (inr) => `₹${(inr / 100000).toFixed(2)}L`;
const formatCompactPayroll = (inr) => (inr >= 1e7 ? `₹${(inr / 1e7).toFixed(2)}Cr` : formatLakhs(inr));
const formatInt = (val) => val.toLocaleString('en-IN');
const formatFullInr = (inr) => `₹${formatInt(Math.round(inr))}`;
const formatMonthLabel = (ym) =>
  new Date(`${ym}-01T00:00:00`).toLocaleDateString('en-GB', { month: 'short', year: 'numeric' });

const escapeHtml = (raw) =>
  String(raw).replace(/[&<>"']/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));

function groupBy(items, keyFn) {
  const buckets = new Map();
  for (const item of items) {
    const key = keyFn(item);
    if (!buckets.has(key)) {
      buckets.set(key, []);
    }
    buckets.get(key).push(item);
  }
  return buckets;
}

function toPeriodKey(isoDate, isQuarterly) {
  if (!isQuarterly) {
    return isoDate.slice(0, 7);
  }
  const quarter = Math.ceil(Number(isoDate.slice(5, 7)) / 3);
  return `${isoDate.slice(0, 4)} Q${quarter}`;
}

function computeSummary(records) {
  const sortedPay = records.map((rec) => rec.annual_inr).sort((a, b) => a - b);
  const count = sortedPay.length;
  const sumPay = sortedPay.reduce((acc, val) => acc + val, 0);
  const meanPay = count ? sumPay / count : 0;
  const medianPay = count ? (sortedPay[count >> 1] + sortedPay[(count - 1) >> 1]) / 2 : 0;
  return [count, meanPay, medianPay, sumPay];
}

const TAB_LABELS = ['Overview', 'Salary ranks', 'Data quality'];
const PAGE_TITLES = [
  'Workforce compensation & hiring overview',
  'Department salary rankings',
  'Source audit & data quality',
];

const appState = {
  view: 0,
  quarter: false,
  dept: '',
  year: '',
  band: '',
  date: '',
  search: '',
  page: 0,
  sort: 'department',
  dir: 1,
};

function getFilteredRecords(excludeKey = '') {
  const st = appState;
  return people.filter((emp) => {
    if (st.dept && emp.department !== st.dept) return false;
    if (st.year && !emp.hire_date.startsWith(st.year)) return false;
    if (excludeKey !== 'band' && st.band && emp.salary_band !== st.band) return false;
    if (excludeKey !== 'date' && st.date) {
      const empPeriod = toPeriodKey(emp.hire_date, st.date.includes('Q'));
      if (empPeriod !== st.date) return false;
    }
    return true;
  });
}

function applyState(patch) {
  Object.assign(appState, { page: 0 }, patch);
  const drawer = qs('#drawer');
  if (drawer.open) {
    drawer.close();
  }
  renderApp();
}

function buildSelectHtml(id, placeholder, options, iconName) {
  const optionTags = options
    .map((opt) => `<option ${opt === appState[id] ? 'selected' : ''}>${escapeHtml(opt)}</option>`)
    .join('');
  return `<label class="field">${renderIcon(iconName, 17)}<select aria-label="${placeholder}" id="${id}"><option value="">${placeholder}</option>${optionTags}</select>${renderIcon('down', 15)}</label>`;
}

function renderApp() {
  hideTooltip();
  const st = appState;
  const tabIcons = ['grid', 'ranks', 'check'];

  qs('nav').innerHTML = TAB_LABELS
    .map(
      (label, idx) =>
        `<button data-page="${idx}" class="${st.view === idx ? 'current' : ''}" ${st.view === idx ? 'aria-current="page"' : ''}>${renderIcon(tabIcons[idx], 17)}${label}</button>`
    )
    .join('');

  qs('#export').innerHTML = `${renderIcon('download', 16)}Export CSV`;
  qs('h1').textContent = PAGE_TITLES[st.view];
  qs('#subtitle').textContent =
    st.view === 2
      ? 'Full raw snapshot · Cutoff 31 Dec 2025'
      : 'Annual compensation in INR · Snapshot as of 31 Dec 2025';

  if (st.view === 2) {
    qs('#filters').innerHTML = '';
  } else {
    const bandDropdown = st.view === 1 ? buildSelectHtml('band', 'All salary bands', bands, 'layers') : '';
    qs('#filters').innerHTML =
      buildSelectHtml('dept', 'All departments', DEPT_LIST, 'office') +
      buildSelectHtml('year', 'All hire years', HIRE_YEARS, 'date') +
      bandDropdown +
      `<button title="Clear all filters" aria-label="Reset filters" class="square" id="reset">${renderIcon('reset')}</button>`;
  }

  const activeChips = ['date', 'band']
    .filter((key) => st[key])
    .map((key) => {
      const chipText = key === 'date' && !st.date.includes('Q') ? formatMonthLabel(st.date) : escapeHtml(st[key]);
      return `<button class="pill" data-clear="${key}">${chipText}${renderIcon('close', 14)}</button>`;
    })
    .join('');
  qs('#active').innerHTML = activeChips && st.view !== 2 ? `<div class="tags">${activeChips}</div>` : '';

  if (st.view === 0) {
    renderOverview();
  } else if (st.view === 1) {
    renderRankDirectory();
  } else {
    renderQualityAudit();
  }
}

function buildSparklineSvg(values, strokeHex, gradIdx) {
  const maxVal = Math.max(...values);
  const minVal = Math.min(...values);
  const coords = values.map((val, idx) => [
    (idx * 100) / (values.length - 1 || 1),
    39 - (31 * (val - minVal)) / (maxVal - minVal || 1),
  ]);

  let pathCmd = `M${coords[0].join(' ')}`;
  for (let i = 1; i < coords.length; i++) {
    const [x2, y2] = coords[i];
    const [x1, y1] = coords[i - 1];
    const midX = (x1 + x2) / 2;
    pathCmd += ` C${midX} ${y1},${midX} ${y2},${x2} ${y2}`;
  }

  return `<svg class="spark" viewBox="0 0 100 50" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="sp${gradIdx}" x2="0" y2="1"><stop stop-color="${strokeHex}" stop-opacity=".2"/><stop offset="1" stop-color="${strokeHex}" stop-opacity="0"/></linearGradient></defs><path d="${pathCmd} L100 50H0Z" fill="url(#sp${gradIdx})"/><path d="${pathCmd}" fill="none" stroke="${strokeHex}" stroke-width="2" vector-effect="non-scaling-stroke"/></svg>`;
}

function renderOverview() {
  const matching = getFilteredRecords();
  const kpis = computeSummary(matching);
  const formattedVals = [formatInt(kpis[0]), formatLakhs(kpis[1]), formatLakhs(kpis[2]), formatCompactPayroll(kpis[3])];

  const byMonth = groupBy(matching, (rec) => rec.hire_date.slice(0, 7));
  const recentMonths = months.filter((m) => byMonth.has(m)).slice(-12).map((m) => computeSummary(byMonth.get(m)));

  const kpiCards = [
    ['Employees', 'people'],
    ['Average salary', 'rupee'],
    ['Median salary', 'layers'],
    ['Annual payroll', 'wallet'],
  ]
    .map(([label, icName], idx) => {
      const tipText = `${idx ? formatFullInr(kpis[idx]) : formatInt(kpis[0])} · Monthly trend across last ${recentMonths.length} active months`;
      const sparkHtml = recentMonths.length > 1 ? buildSparklineSvg(recentMonths.map((m) => m[idx]), SERIES_COLORS[idx], idx) : '';
      return `<div class="tile" title="${tipText}"><div class="tile-head"><i style="color:${SERIES_COLORS[idx]};background:${SERIES_COLORS[idx]}17">${renderIcon(icName, 19)}</i>${label}</div><div class="value">${kpis[0] ? formattedVals[idx] : '—'}</div>${sparkHtml}</div>`;
    })
    .join('');

  const deptRows = [...groupBy(matching, (rec) => rec.department)]
    .map(([deptName, rows]) => [deptName, ...computeSummary(rows)])
    .sort((a, b) => b[2] - a[2]);

  const deptIcons = ['book', 'code', 'people', 'voice', 'gear', 'chart'];
  const deptTableRows = deptRows
    .map(([deptName, count, avgPay, medPay, totalPay]) => {
      const deptIdx = DEPT_LIST.indexOf(deptName);
      const barPct = (100 * avgPay) / deptRows[0][2];
      return `<tr data-drill="${escapeHtml(deptName)}"><td><button class="title" aria-label="Inspect ${escapeHtml(deptName)}"><i style="color:${SERIES_COLORS[deptIdx]};background:${SERIES_COLORS[deptIdx]}17">${renderIcon(deptIcons[deptIdx], 17)}</i>${escapeHtml(deptName)}</button></td><td class="num">${count}</td><td class="avg" title="${formatFullInr(avgPay)}"><div class="flex"><div class="bar"><div style="width:${barPct}%"></div></div><strong>${formatLakhs(avgPay)}</strong></div></td><td class="num" title="${formatFullInr(medPay)}">${formatLakhs(medPay)}</td><td class="num" title="${formatFullInr(totalPay)}">${formatCompactPayroll(totalPay)}</td><td>${renderIcon('right', 16)}</td></tr>`;
    })
    .join('');

  const periodButtons = ['Monthly', 'Quarterly']
    .map((lbl, idx) => `<button data-period="${idx}" class="${idx === Number(appState.quarter) ? 'selected' : ''}">${lbl}</button>`)
    .join('');

  qs('#view').innerHTML = `
    <section class="tiles">${kpiCards}</section>
    <section class="middle">
      <article class="panel">
        <div class="panel-head">
          <div><h2>Hiring cadence</h2><p>Select any point to filter by period</p></div>
          <div class="toggle">${periodButtons}</div>
        </div>
        <div class="chart" id="trend"></div>
      </article>
      <article class="panel">
        <div class="panel-head"><div><h2>Compensation tiers</h2><p>Headcount share across salary bands</p></div></div>
        ${buildDonutHtml(getFilteredRecords('band'))}
      </article>
    </section>
    <article class="panel">
      <div class="panel-head">
        <div><h2>Department summary</h2><p>Click a team row to inspect top earners and hiring history</p></div>
        <button class="link" data-page="1">Open salary ranks ${renderIcon('right', 15)}</button>
      </div>
      <div class="tablebox">
        <table class="dept-table">
          <thead>
            <tr><th>Department</th><th class="num">Employees</th><th>Average salary &nbsp;↓</th><th class="num">Median salary</th><th class="num">Annual payroll</th><th></th></tr>
          </thead>
          <tbody>${deptTableRows || '<tr><td class="empty" colspan="6">No records match the current filters. Try resetting filters.</td></tr>'}</tbody>
        </table>
      </div>
    </article>`;

  drawTrendChart(qs('#trend'), getFilteredRecords('date'), appState.quarter, true);
}

function buildDonutHtml(rows) {
  const bandBuckets = groupBy(rows, (rec) => rec.salary_band);
  const totalCount = rows.length;
  const activeBandCount = bands.filter((b) => bandBuckets.has(b)).length;
  let arcOffset = 0;
  let arcsMarkup = '';
  let legendMarkup = '';

  bands.forEach((bandLabel, idx) => {
    const count = bandBuckets.get(bandLabel)?.length || 0;
    const sharePct = totalCount ? (count / totalCount) * 100 : 0;
    const swatch = SERIES_COLORS[idx];
    const isHighlighted = !appState.band || appState.band === bandLabel;
    const dataAttrs = `data-band="${idx}" data-tip="${escapeHtml(bandLabel)} · ${count} employees (${sharePct.toFixed(1)}%)"`;
    const sliceGap = activeBandCount > 1 ? Math.min(0.6, sharePct * 0.15) : 0;

    if (count) {
      arcsMarkup += `<circle class="arc" ${dataAttrs} fill="none" cx="100" cy="100" r="82" pathLength="100" stroke="${swatch}" stroke-width="24" stroke-dasharray="${sharePct - sliceGap} ${100 - sharePct + sliceGap}" stroke-dashoffset="${-arcOffset - sliceGap / 2}" opacity="${isHighlighted ? 1 : 0.23}" transform="rotate(-90 100 100)"/>`;
    }
    arcOffset += sharePct;

    const shortLabel = bandLabel
      .replace('and above', '+')
      .replaceAll('<₹', '')
      .replace('L – ', '–')
      .replace('L +', 'L+');
    legendMarkup += `<button ${dataAttrs} aria-pressed="${bandLabel === appState.band}" style="opacity:${isHighlighted ? 1 : 0.55}" ${count || appState.band === bandLabel ? '' : 'disabled'}><i style="background:${swatch}"></i>${escapeHtml(shortLabel)}<b>${count}</b><small>${sharePct.toFixed(1)}%</small></button>`;
  });

  const centerVal = formatInt(appState.band ? bandBuckets.get(appState.band)?.length || 0 : totalCount);
  return `<div class="donutarea"><svg class="donut" viewBox="0 0 200 200" aria-label="Salary band breakdown">${arcsMarkup}<text x="100" y="102" fill="#132024" font-size="30" font-weight="690" text-anchor="middle">${centerVal}</text><text x="100" y="123" fill="#5a6b70" font-size="12.5" text-anchor="middle">Employees</text></svg><div class="legend">${legendMarkup}</div></div>`;
}

function drawTrendChart(container, rows, isQuarterly, interactive) {
  const periodKeys = [...new Set(months.filter((m) => !appState.year || m.startsWith(appState.year)).map((m) => toPeriodKey(m, isQuarterly)))];
  const grouped = groupBy(rows, (rec) => toPeriodKey(rec.hire_date, isQuarterly));
  const counts = periodKeys.map((key) => grouped.get(key)?.length || 0);

  const width = container.clientWidth;
  const height = container.clientHeight;
  const leftPad = 29;
  const rightPad = width - 19;
  const topPad = 24;
  const bottomPad = height - 28;
  const stepX = (rightPad - leftPad) / (counts.length - 1 || 1);
  const peakCount = Math.max(...counts);
  const yStep = [1, 2, 3, 4, 5, 10, 15, 20, 25, 30, 40, 50, 75, 100, 150].find((k) => 4 * k >= peakCount) || Math.ceil(peakCount / 4);

  const mapX = (idx) => leftPad + idx * stepX;
  const mapY = (val) => bottomPad - ((bottomPad - topPad) * val) / (4 * yStep);

  let labelStride = Math.max(1, Math.ceil((counts.length * 58) / (rightPad - leftPad)));
  if (!isQuarterly && counts.length === 36) {
    labelStride = width > 730 ? 3 : width > 535 ? 4 : 6;
  }

  let gridSvg = '';
  for (let tick = 0; tick < 5; tick++) {
    const tickY = mapY(tick * yStep);
    gridSvg += `<path d="M${leftPad} ${tickY}H${rightPad}" stroke="#dfe8e7" ${tick ? 'stroke-dasharray="4 4"' : ''}/><text x="${leftPad - 10}" y="${tickY + 4}" text-anchor="end">${tick * yStep}</text>`;
  }

  let linePath = '';
  let pointsSvg = '';
  const peakIdx = counts.indexOf(peakCount);

  counts.forEach((val, idx) => {
    const px = mapX(idx);
    const py = mapY(val);
    const key = periodKeys[idx];
    const axisShort = isQuarterly ? key.slice(-2) : formatMonthLabel(key).slice(0, 3);

    if (idx % labelStride === 0) {
      gridSvg += `<text x="${px}" y="${height - 4}" text-anchor="middle">${axisShort}${appState.year ? '' : ` ’${key.slice(2, 4)}`}</text>`;
    }

    linePath += `${idx ? 'L' : 'M'}${px} ${py}`;
    const isSelected = interactive && appState.date === key;
    const isPeak = idx === peakIdx && peakCount > 0;
    const tipLabel = `${isQuarterly ? key : formatMonthLabel(key)} · ${val}${val === 1 ? ' hire' : ' hires'}`;

    const interactiveAttrs = interactive ? `role="button" tabindex="0" aria-label="${tipLabel}" data-date="${key}"` : '';
    const peakBadge = isPeak
      ? `<rect x="${px - 18}" width="36" y="${py - 29}" height="21" rx="6" fill="#0f766e"/><text text-anchor="middle" x="${px}" y="${py - 14}" font-weight="650" fill="white">${val}</text>`
      : '';

    pointsSvg += `<g class="point" data-tip="${tipLabel}" ${interactiveAttrs}><g class="dot" opacity="${isSelected ? 1 : 0}"><path d="M${px} ${py}V${bottomPad}" stroke="#0f766e" stroke-dasharray="4 3"/><circle cx="${px}" cy="${py}" r="8" fill="#0d94882b"/></g><circle cx="${px}" cy="${py}" r="${isPeak || isSelected ? 4.8 : 2.9}" fill="${isPeak || isSelected ? '#0f766e' : 'white'}" stroke="${isPeak || isSelected ? 'white' : '#0f766e'}" stroke-width="1.8"/>${peakBadge}<rect x="${Math.max(0, px - stepX / 2)}" y="0" width="${Math.min(stepX, px + stepX / 2, width - px + stepX / 2)}" height="${bottomPad + 6}" fill="transparent"/></g>`;
  });

  container.innerHTML = `<svg viewBox="0 0 ${width} ${height}" aria-label="Hiring trend chart" font-size="11" fill="#5a6b70"><defs><linearGradient id="${container.id}fade" x2="0" y2="1"><stop stop-color="#0d9488" stop-opacity=".22"/><stop offset="1" stop-color="#0d9488" stop-opacity=".01"/></linearGradient></defs>${gridSvg}<path d="${linePath} L${rightPad} ${bottomPad}H${leftPad}Z" fill="url(#${container.id}fade)"/><path d="${linePath}" stroke="#0f766e" fill="none" stroke-width="2.6" stroke-linejoin="round"/>${pointsSvg}</svg>`;
}

function openDepartmentModal(deptName) {
  const deptStaff = getFilteredRecords().filter((rec) => rec.department === deptName);
  const [count, meanPay, , totalPay] = computeSummary(deptStaff);
  const drawer = qs('#drawer');
  const filterSummary = [appState.year ? `${appState.year} hires` : 'All hire years', appState.date, appState.band]
    .filter(Boolean)
    .join(' · ');

  const topRowsHtml = deptStaff
    .slice(0, 5)
    .map(
      (emp) =>
        `<tr><td>${escapeHtml(emp.employee_name)}<small>${escapeHtml(emp.employee_id)}</small></td><td>${formatLakhs(emp.annual_inr)}</td><td>${emp.salary_rank}</td><td>${emp.dense_rank}</td></tr>`
    )
    .join('');

  drawer.innerHTML = `
    <div class="panel-head"><h2 id="drawerTitle">${escapeHtml(deptName)}</h2><button id="close" class="square" aria-label="Close details">${renderIcon('close')}</button></div>
    <p>${escapeHtml(filterSummary)}</p>
    <div class="kpis">${['Employees', 'Mean salary', 'Payroll'].map((lbl, idx) => `<div>${lbl}<b>${[count, formatLakhs(meanPay), formatCompactPayroll(totalPay)][idx]}</b></div>`).join('')}</div>
    <h3>Monthly hiring</h3>
    <div class="chart" id="detailtrend"></div>
    <h3>Top earners in selection</h3>
    <div class="tablebox"><table><thead><tr><th>Employee</th><th>Salary</th><th>Rank</th><th>Dense</th></tr></thead><tbody>${topRowsHtml}</tbody></table></div>
    <button class="primary" id="explore">View all ${count} employees</button>
    <p>Rankings evaluate the entire department roster; equal salaries share the same rank.</p>`;

  qs('#explore').onclick = () => applyState({ view: 1, dept: deptName, search: '' });
  qs('#close').onclick = () => drawer.close();

  drawer.append(qs('#tooltip'));
  drawer.onclose = () => {
    document.body.append(qs('#tooltip'));
    hideTooltip();
  };
  drawer.showModal();
  drawer.scrollTop = 0;
  drawTrendChart(qs('#detailtrend'), deptStaff, false, false);
}

const DIRECTORY_COLUMNS = {
  employee_name: 'Employee',
  department: 'Department',
  job_title: 'Role',
  hire_date: 'Hire date',
  annual_inr: 'Annual salary',
  salary_rank: 'Rank',
  dense_rank: 'Dense rank',
};

function getSortedDirectoryRows() {
  const sortField = appState.sort;
  const term = appState.search.toLowerCase().trim();

  return getFilteredRecords()
    .filter((rec) => `${rec.employee_name} ${rec.employee_id} ${rec.job_title}`.toLowerCase().includes(term))
    .sort((a, b) => {
      const cmp = typeof a[sortField] === 'string' ? a[sortField].localeCompare(b[sortField]) : a[sortField] - b[sortField];
      return (
        appState.dir * cmp ||
        a.department.localeCompare(b.department) ||
        a.salary_rank - b.salary_rank ||
        a.employee_id.localeCompare(b.employee_id)
      );
    });
}

function renderRankDirectory() {
  qs('#view').innerHTML = `
    <div class="note"><b>Tie-breaking rule:</b> Identical salaries share a rank. Standard <code>RANK()</code> leaves a gap after ties (1, 1, 3), whereas <code>DENSE_RANK()</code> continues sequentially (1, 1, 2). Ranks always cover the full department.</div>
    <article class="panel">
      <div class="panel-head">
        <h2>Employee directory</h2>
        <label class="search">${renderIcon('search', 16)}<input id="search" aria-label="Search employees" placeholder="Search name, ID, or role" value="${escapeHtml(appState.search)}"></label>
      </div>
      <div id="ranktable"></div>
    </article>`;

  qs('#search').oninput = (evt) => {
    appState.search = evt.target.value;
    appState.page = 0;
    refreshRankTable();
  };
  refreshRankTable();
}

function refreshRankTable() {
  const pageSize = 12;
  const rows = getSortedDirectoryRows();
  const offset = appState.page * pageSize;
  const slice = rows.slice(offset, offset + pageSize);

  const headerCells = Object.entries(DIRECTORY_COLUMNS)
    .map(([colKey, label]) => {
      const arrow = appState.sort === colKey ? (appState.dir > 0 ? '↑' : '↓') : '↕';
      return `<th><button data-sort="${colKey}">${label} ${arrow}</button></th>`;
    })
    .join('');

  const bodyRows = slice
    .map(
      (emp) =>
        `<tr><td><b>${escapeHtml(emp.employee_name)}</b><small>${escapeHtml(emp.employee_id)}</small></td><td>${escapeHtml(emp.department)}</td><td>${escapeHtml(emp.job_title)}</td><td>${emp.hire_date}</td><td>${formatFullInr(emp.annual_inr)}</td><td><span class="badge">${emp.salary_rank}</span></td><td>${emp.dense_rank}</td></tr>`
    )
    .join('');

  qs('#ranktable').innerHTML = `
    <div class="tablebox">
      <table>
        <thead><tr>${headerCells}</tr></thead>
        <tbody>${bodyRows || '<tr><td class="empty" colspan="7">No matching employees found. Try adjusting search or filters.</td></tr>'}</tbody>
      </table>
    </div>
    <div class="pager">
      ${rows.length ? offset + 1 : 0}–${offset + slice.length} of ${formatInt(rows.length)} employees
      <div class="flex">
        <button class="smallbutton" data-next="-1" ${offset ? '' : 'disabled'}>Previous</button>
        <button class="smallbutton" data-next="1" ${offset + pageSize < rows.length ? '' : 'disabled'}>Next</button>
      </div>
    </div>`;
}

function renderQualityAudit() {
  const tieGroups = [...groupBy(people, (rec) => `${rec.department}|${rec.annual_inr}`).values()].filter((g) => g.length > 1);
  const dupCount = audit.filter((rec) => rec.reason === 'Duplicate ID').length;
  const futureCount = audit.filter((rec) => rec.reason === 'Future hire').length;

  const summaryCards = [
    [dupCount, 'Duplicate IDs', 'Retained the latest valid snapshot per employee ID.'],
    [futureCount, 'Future hires', 'Filtered out joining dates after 31 Dec 2025.'],
    [tieGroups.length, 'Salary tie groups', 'Preserved matching pay records across distinct staff within a department.'],
  ]
    .map(
      ([metric, title, detail], idx) =>
        `<article class="panel"><h3>${title}</h3><div class="value" style="color:${SERIES_COLORS[idx]};margin:10px 0">${metric}</div><p>${detail}</p></article>`
    )
    .join('');

  const auditRows = audit
    .map((entry) => `<tr>${Object.values(entry).map((val) => `<td>${escapeHtml(val)}</td>`).join('')}</tr>`)
    .join('');

  qs('#view').innerHTML = `
    <div class="note"><b>${formatInt(people.length + audit.length)} source rows</b> &nbsp;→&nbsp; ${audit.length} excluded &nbsp;→&nbsp; <b>${formatInt(people.length)} retained employees</b>. Audit metrics always reflect the complete raw input.</div>
    <div class="quality">${summaryCards}</div>
    <article class="panel">
      <div class="panel-head"><h2>Excluded records log</h2></div>
      <div class="tablebox">
        <table>
          <thead><tr><th>Source line</th><th>Employee ID</th><th>Reason</th><th>Hire date</th><th>Last update</th></tr></thead>
          <tbody>${auditRows}</tbody>
        </table>
      </div>
    </article>`;
}

function exportCurrentCsv() {
  const rows = appState.view === 2 ? audit : appState.view === 1 ? getSortedDirectoryRows() : getFilteredRecords();
  const headers = Object.keys((appState.view === 2 ? audit : people)[0] || {});
  const csvLines = [headers, ...rows.map((rec) => headers.map((col) => rec[col]))]
    .map((line) => line.map((cell) => `"${String(cell).replace(/^[=+@-]/, "'$&").replaceAll('"', '""')}"`).join(','))
    .join('\r\n');

  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([`\ufeff${csvLines}`], { type: 'text/csv;charset=utf-8' }));
  link.download = ['employees', 'salary-ranks', 'exceptions'][appState.view] + '.csv';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 5000);
}

function hideTooltip() {
  qs('#tooltip').style.display = 'none';
}

document.addEventListener('pointermove', (evt) => {
  const target = evt.target.closest('[data-tip]');
  const tipEl = qs('#tooltip');
  if (!target) {
    hideTooltip();
    return;
  }
  tipEl.textContent = target.dataset.tip;
  tipEl.style.display = 'block';
  tipEl.style.left = `${Math.min(evt.clientX + 14, innerWidth - tipEl.offsetWidth - 12)}px`;
  tipEl.style.top = `${Math.max(5, evt.clientY - 55)}px`;
});

document.addEventListener('scroll', hideTooltip, true);

document.addEventListener('keydown', (evt) => {
  if ((evt.key === 'Enter' || evt.key === ' ') && evt.target.matches('[data-date]')) {
    evt.preventDefault();
    evt.target.dispatchEvent(new MouseEvent('click', { bubbles: true }));
  }
});

document.addEventListener('click', (evt) => {
  const drawer = qs('#drawer');
  if (evt.target === drawer && evt.clientX < drawer.getBoundingClientRect().left) {
    drawer.close();
  }

  const trigger = evt.target.closest('button,[data-drill],[data-date],[data-band]');
  if (!trigger) return;

  const data = trigger.dataset;
  if (trigger.id === 'reset') {
    applyState({ dept: '', year: '', date: '', band: '', search: '', quarter: false });
  } else if (trigger.id === 'export') {
    exportCurrentCsv();
  } else if ('page' in data) {
    applyState({ view: Number(data.page), search: '' });
  } else if (data.clear) {
    applyState({ [data.clear]: '' });
  } else if ('period' in data) {
    applyState({ quarter: Boolean(Number(data.period)), date: '' });
  } else if ('band' in data) {
    const chosen = bands[data.band];
    applyState({ band: appState.band === chosen ? '' : chosen });
  } else if (data.date) {
    applyState({ date: appState.date === data.date ? '' : data.date });
  } else if (data.sort) {
    appState.dir = appState.sort === data.sort ? -appState.dir : 1;
    appState.sort = data.sort;
    appState.page = 0;
    refreshRankTable();
  } else if (data.next) {
    appState.page += Number(data.next);
    refreshRankTable();
  } else if (trigger.closest('[data-drill]')) {
    openDepartmentModal(trigger.closest('[data-drill]').dataset.drill);
  }
});

qs('#filters').onchange = (evt) => {
  const key = evt.target.id;
  applyState({ [key]: evt.target.value, ...(key === 'year' ? { date: '' } : {}) });
};

window.addEventListener('resize', () => {
  if (!appState.view) {
    drawTrendChart(qs('#trend'), getFilteredRecords('date'), appState.quarter, true);
  }
  if (qs('#drawer').open) {
    const activeDept = qs('#drawerTitle').textContent;
    drawTrendChart(qs('#detailtrend'), getFilteredRecords().filter((p) => p.department === activeDept), false, false);
  }
});

renderApp();
