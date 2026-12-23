// This is a local draft. Use only the constrained color, number and font inputs in CSS.
(() => {
  const form = document.getElementById('settings');
  const specimen = document.getElementById('specimen');
  const data = () => {
    const values = Object.fromEntries(new FormData(form));
    for (const key of ['size', 'gap', 'radius', 'width']) values[key] = Number(values[key]);
    return { version:1, origin:form.dataset.origin, ...values };
  };
  const luminance = color => color.slice(1).match(/../g).map(x => parseInt(x, 16) / 255)
    .map(x => x <= .04045 ? x / 12.92 : ((x + .055) / 1.055) ** 2.4)
    .reduce((total, x, i) => total + x * [.2126,.7152,.0722][i], 0);
  function ratio(a, b) {
    const x = luminance(a), y = luminance(b);
    return (Math.max(x,y) + .05) / (Math.min(x,y) + .05);
  }
  function variables(v) {
    const onAccent = [v.ink, '#000000', '#ffffff'].find(c => ratio(c, v.accent) >= 4.5);
    return { ink:v.ink, paper:v.paper, accent:v.accent, link:v.link, 'on-accent':onAccent,
      display:'"'+v.display+'", serif', body:'"'+v.body+'", sans-serif', size:v.size / 16 + 'rem',
      gap:v.gap + 'px', radius:v.radius + 'px', width:v.width + 'px' };
  }
  function update() {
    const v = data(), tokens = variables(v);
    for (const [key, value] of Object.entries(tokens)) specimen.style.setProperty('--site-' + key, value);
    const ratios = [['Text', v.ink, v.paper], ['Link', v.link, v.paper], ['Button label', tokens['on-accent'], v.accent]];
    const low = ratios.some(([,a,b]) => ratio(a,b) < 4.5);
    document.getElementById('saveCSS').disabled = low || !form.checkValidity();
    const results = ratios.map(([label,a,b]) => {
      const n = ratio(a,b);
      return label + ' ' + (Math.floor(n * 100) / 100).toFixed(2) + '∶1' + (n < 4.5 ? ' (adjust)' : '');
    });
    document.getElementById('contrast').textContent = results.join(' · ') + (low ? '. Fix contrast to export CSS.' : '');
  }
  function save(name, content) {
    if (!form.reportValidity()) return;
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([content], {type:'text/plain'}));
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  }
  form.addEventListener('submit', event => event.preventDefault());
  form.addEventListener('input', update);
  form.addEventListener('reset', () => queueMicrotask(update));
  document.getElementById('saveBrand').onclick = () => save('brand.json', JSON.stringify(data(), null, 2)+'\n');
  document.getElementById('saveCSS').onclick = () => {
    const lines = Object.entries(variables(data())).map(([k,v]) => '  --site-'+k+': '+v+';');
    save('brand.css', ':root {\n'+lines.join('\n')+'\n}\n');
  };
  update();
})();
