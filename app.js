const all=s=>document.querySelectorAll(s)
function switchTab(){
  const tab=['orders','movements'].includes(location.hash.slice(1))?location.hash.slice(1):'inventory'
  all('.panel').forEach(p=>p.hidden=p.dataset.tab!==tab)
  all('nav a').forEach(a=>a.classList.toggle('active',a.hash==='#'+tab))
}
window.onhashchange=switchTab
switchTab()
all('[data-open]').forEach(b=>b.onclick=()=>document.getElementById(b.dataset.open).showModal())
all('[data-move]').forEach(b=>b.onclick=()=>{
  const d=document.querySelector('#stock')
  const form=d.querySelector('form')
  form.reset()
  form.action='/save/'+b.dataset.move+'/'+b.dataset.id
  d.querySelector('h2').textContent=b.textContent+' · '+b.closest('tr').querySelector('b').textContent
  d.showModal()
})
all('.panel input').forEach(input=>input.oninput=()=>{
  for(const row of input.closest('section').querySelectorAll('tbody tr'))
    row.hidden=!row.textContent.toLowerCase().includes(input.value.trim().toLowerCase())
})
document.querySelector('#cart').oninput=()=>{
  let total=0
  for(const el of all('[data-price]')) total+=Number(el.value)*Number(el.dataset.price)
  document.querySelector('#total').textContent=(total/100).toLocaleString('en-IN',{style:'currency',currency:'INR'})
  document.querySelector('#place').disabled=total<=0
}
