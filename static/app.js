const $ = id => document.getElementById(id);
async function loadSettings(){
  const s=await (await fetch('/api/settings')).json();
  $('sensitivity').value=s.sensitivity; $('sensitivity-value').textContent=s.sensitivity;
  $('retention').value=s.retention_days; $('motion-enabled').checked=s.motion_enabled;
  $('rotation').value=s.rotation ?? 0;
  $('autofocus').checked=s.autofocus ?? true;
  $('lens-position').value=s.lens_position ?? 2.0;
  $('lens-position-value').textContent=(+(s.lens_position ?? 2.0)).toFixed(1);
  $('zoom').value=s.zoom ?? 0; $('zoom-value').textContent=(s.zoom ?? 0)+'%';
  $('manual-focus-controls').hidden=$('autofocus').checked;
  $('motion-state').textContent=s.motion_enabled?'Enabled':'Disabled';
}
$('sensitivity').addEventListener('input',e=>$('sensitivity-value').textContent=e.target.value);
$('autofocus').addEventListener('change',()=>{
  $('manual-focus-controls').hidden=$('autofocus').checked;
});
$('lens-position').addEventListener('input',e=>$('lens-position-value').textContent=(+e.target.value).toFixed(1));
$('zoom').addEventListener('input',e=>$('zoom-value').textContent=e.target.value+'%');
$('save-settings').addEventListener('click',async()=>{
  const body={
    sensitivity:+$('sensitivity').value,
    retention_days:+$('retention').value,
    motion_enabled:$('motion-enabled').checked,
    rotation:+$('rotation').value,
    autofocus:$('autofocus').checked,
    lens_position:+$('lens-position').value,
    zoom:+$('zoom').value
  };
  const r=await fetch('/api/settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  $('settings-message').textContent=r.ok?'Settings saved.':'Could not save settings.';
  $('motion-state').textContent=body.motion_enabled?'Enabled':'Disabled';
});
$('motion-enabled').addEventListener('change',()=>$('motion-state').textContent=$('motion-enabled').checked?'Enabled':'Disabled');
$('snapshot').addEventListener('click',async()=>{
  $('snapshot').disabled=true;$('snapshot').textContent='Taking photo…';
  try{const r=await fetch('/api/snapshot',{method:'POST'});const d=await r.json();alert(d.ok?'Photo saved!':d.error);}
  catch(e){alert('Could not take photo.');}
  $('snapshot').disabled=false;$('snapshot').textContent='📸 Take a photo';
});
async function updateStatus(){
  try{const s=await (await fetch('/api/status')).json();
    $('status').textContent=s.ready?'● Camera online':'Camera unavailable';
    $('status').style.background=s.ready?'#e5f4e8':'#fbe5e2';
    $('status').style.color=s.ready?'#24643b':'#9b3028';
    $('motion-score').textContent='Motion score: '+s.motion_score+'%';
    $('last-motion').textContent=s.error?'Camera error: '+s.error:(s.last_motion?'Last motion: '+new Date(s.last_motion).toLocaleString():'No motion captured yet');
  }catch(e){$('status').textContent='Disconnected';}
}
loadSettings();updateStatus();setInterval(updateStatus,3000);
