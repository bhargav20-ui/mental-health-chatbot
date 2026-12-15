const byId = id => document.getElementById(id);
const dialog = byId('memory'), notes = byId('notes'), statusLine = byId('memory-status');
async function changePrivacy(method, payload, path='/memory/') {
    const response = await fetch(path, {
        method, cache:'no-store',
        headers:{'Content-Type':'application/json','X-CSRFToken':getCSRFToken()},
        body:payload ? JSON.stringify(payload) : undefined
    });
    if (!response.ok || response.redirected) throw new Error('Request failed');
    return response.json();
}
let updating = false;
async function privacyAction(action) {
    if (updating || byId('message').disabled) return;
    updating = true;
    notes.disabled = true;
    statusLine.textContent='Working…';
    try {await action()}
    catch {statusLine.textContent='Could not complete this request. Check your connection and sign-in.'}
    finally {updating=false; notes.disabled=false}
}
byId('manage').onclick=()=>privacyAction(async()=>{
    dialog.showModal();
    notes.value='';
    byId('save-note').disabled=true;
    notes.value=(await changePrivacy('GET')).text;
    byId('save-note').disabled=false;
    statusLine.textContent=notes.value?'Edit your notes below.':'No notes saved.';
});
dialog.onclose=()=>{notes.value=''};
byId('close-memory').onclick=()=>dialog.close();
byId('save-note').onclick=()=>privacyAction(async()=>{
    if (!notes.value.trim() || Array.from(notes.value).length>12000) {
        statusLine.textContent='Enter between 1 and 12,000 characters, or use Delete notes.';
        return;
    }
    await changePrivacy('POST',{text:notes.value,consent:true});
    statusLine.textContent='Notes saved.';
});
byId('forget').onclick=()=>privacyAction(async()=>{
    if (!confirm('Delete your saved notes? Chats will remain.')) {statusLine.textContent='Cancelled.';return}
    await changePrivacy('DELETE');
    notes.value='';
    byId('save-note').disabled=false;
    statusLine.textContent='Notes deleted.';
});
byId('clear-chats').onclick=()=>privacyAction(async()=>{
    if (!confirm('Delete all of your chats permanently? Saved notes will remain.')) {statusLine.textContent='Cancelled.';return}
    await changePrivacy('POST',{confirm:true},'/history/clear/');
    location.replace('/home/');
});
