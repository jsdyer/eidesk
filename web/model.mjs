export function optionsFor(items, value, fallback) {
  return Object.hasOwn(items, value) ? value : Object.hasOwn(items, fallback) ? fallback : Object.keys(items)[0];
}
export function formatCell(cell, unit) {
  const value = cell?.[0], quality = cell?.[1] || '';
  let text = 'Unavailable';
  if (Number.isFinite(value)) {
    if (unit === '$/hour') text = 'CA$' + value.toFixed(2) + '/h';
    else if (unit === '%') text = value.toFixed(1) + '%';
    else text = value.toLocaleString('en-CA') + ' ' + unit;
  }
  return text + (quality ? ' [' + quality + ']' : '');
}
export function previousDates(periods, chosen, sameSeason) {
  return Object.keys(periods).filter(d => d < chosen && (!sameSeason || d.slice(-2) === chosen.slice(-2))).sort().reverse().slice(0,6);
}
