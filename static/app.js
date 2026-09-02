const $ = (s, root=document) => root.querySelector(s);
const $$ = (s, root=document) => [...root.querySelectorAll(s)];
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).slice(2));

let currentProjectId = null;
let projectCustomTitles = [];
let pdfConversionAvailable = false;

const BUILTIN_TITLES = [
  {id:'chairman', title_en:'Chairman', title_cn:'主席'},
  {id:'vice_chairman', title_en:'Vice Chairman', title_cn:'副主席'},
  {id:'executive_director', title_en:'Executive Director', title_cn:'执行董事', aliases:['ED']},
  {id:'non_executive_director', title_en:'Non-executive Director', title_cn:'非执行董事', aliases:['NED']},
  {id:'independent_non_executive_director', title_en:'Independent Non-executive Director', title_cn:'独立非执行董事', aliases:['INED']},
  {id:'chief_executive_officer', title_en:'Chief Executive Officer (CEO)', title_cn:'首席执行官', aliases:['CEO']},
  {id:'chief_financial_officer', title_en:'Chief Financial Officer (CFO)', title_cn:'首席财务官', aliases:['CFO']},
  {id:'chief_operating_officer', title_en:'Chief Operating Officer (COO)', title_cn:'首席运营官', aliases:['COO']},
  {id:'chief_technology_officer', title_en:'Chief Technology Officer (CTO)', title_cn:'首席技术官', aliases:['CTO']},
  {id:'president', title_en:'President', title_cn:'总裁'},
  {id:'vice_president', title_en:'Vice President', title_cn:'副总裁'},
  {id:'general_manager', title_en:'General Manager', title_cn:'总经理', aliases:['GM']},
  {id:'deputy_general_manager', title_en:'Deputy General Manager', title_cn:'副总经理', aliases:['DGM']},
  {id:'company_secretary', title_en:'Company Secretary', title_cn:'公司秘书'},
  {id:'joint_company_secretary', title_en:'Joint Company Secretary', title_cn:'联席公司秘书', aliases:['JCS']},
  {id:'board_secretary', title_en:'Secretary to the Board', title_cn:'董事会秘书'},
];

const ROLE_LABEL = {
  issuer_representative: '代表发行人',
  executive_director: '执行董事',
  non_executive_director: '非执行董事',
  independent_non_executive_director: '独立非执行董事',
  senior_management: '高级管理人员',
  joint_company_secretary: '联席公司秘书',
  controlling_shareholder_representative: '控股股东代表',
  former_director: '离任董事',
};

function toast(msg){ const el=$('#toast'); el.textContent=msg; el.classList.add('show'); setTimeout(()=>el.classList.remove('show'),2200); }

function normalizedTitle(entry={}){
  return {
    id:entry.id||`custom-${uid()}`,
    title_en:(entry.title_en||'').trim(),
    title_cn:(entry.title_cn||'').trim(),
    custom:!!entry.custom,
  };
}
function titleLabel(entry){ return [entry.title_en,entry.title_cn].filter(Boolean).join(' ⁄ '); }
function titleCatalog(){
  const rows=[...BUILTIN_TITLES,...projectCustomTitles];
  return rows.filter((entry,index)=>rows.findIndex(other=>
    (other.title_en||'').toLowerCase()===(entry.title_en||'').toLowerCase() &&
    (other.title_cn||'')===(entry.title_cn||'')
  )===index);
}
function refreshTitleCatalog(card){
  const input=$('.person-title-search',card);
  const list=$('.person-title-options',card);
  const listId=`title-options-${card.dataset.id}`;
  list.id=listId; input.setAttribute('list',listId); list.innerHTML='';
  titleCatalog().forEach(entry=>{
    const option=document.createElement('option');
    option.value=titleLabel(entry); list.append(option);
  });
}
function refreshTitleCatalogs(){ $$('.person-card').forEach(refreshTitleCatalog); }
function findTitle(raw){
  const needle=raw.trim().toLowerCase();
  if(!needle)return null;
  return titleCatalog().find(entry=>{
    const candidates=[titleLabel(entry),entry.title_en,entry.title_cn,...(entry.aliases||[])];
    return candidates.some(value=>(value||'').toLowerCase()===needle);
  })||null;
}
function joinEnglishTitles(values){
  if(values.length<2)return values[0]||'';
  if(values.length===2)return `${values[0]} and ${values[1]}`;
  return `${values.slice(0,-1).join(', ')} and ${values.at(-1)}`;
}
function renderPersonTitles(card){
  const container=$('.selected-titles',card); container.innerHTML='';
  if(!card._positions.length){
    const empty=document.createElement('span'); empty.className='empty-title-note'; empty.textContent='尚未选择职位'; container.append(empty);
  }
  card._positions.forEach((entry,index)=>{
    const chip=document.createElement('div'); chip.className='selected-title-chip';
    const label=document.createElement('span'); label.textContent=titleLabel(entry); chip.append(label);
    const controls=document.createElement('div'); controls.className='title-chip-controls';
    const up=document.createElement('button'); up.type='button'; up.className='link title-order'; up.textContent='↑'; up.title='向前移动'; up.disabled=index===0;
    up.onclick=()=>{[card._positions[index-1],card._positions[index]]=[card._positions[index],card._positions[index-1]];renderPersonTitles(card);};
    const down=document.createElement('button'); down.type='button'; down.className='link title-order'; down.textContent='↓'; down.title='向后移动'; down.disabled=index===card._positions.length-1;
    down.onclick=()=>{[card._positions[index],card._positions[index+1]]=[card._positions[index+1],card._positions[index]];renderPersonTitles(card);};
    const remove=document.createElement('button'); remove.type='button'; remove.className='link danger title-remove'; remove.textContent='删除';
    remove.onclick=()=>{card._positions.splice(index,1);renderPersonTitles(card);};
    controls.append(up,down,remove); chip.append(controls); container.append(chip);
  });
  const titleEn=joinEnglishTitles(card._positions.map(x=>x.title_en).filter(Boolean));
  const titleCn=card._positions.map(x=>x.title_cn).filter(Boolean).join('、');
  $('.person-title-en',card).value=titleEn; $('.person-title-cn',card).value=titleCn;
  $('.title-preview-en',card).textContent=titleEn||'尚未选择';
  $('.title-preview-cn',card).textContent=titleCn||'尚未选择';
}
function addPersonTitle(card,entry){
  const duplicate=card._positions.some(item=>
    item.id===entry.id || (item.title_en.toLowerCase()===entry.title_en.toLowerCase() && item.title_cn===entry.title_cn)
  );
  if(duplicate){toast('该职位已添加');return;}
  card._positions.push(normalizedTitle(entry)); renderPersonTitles(card);
}
function addSearchedTitle(card){
  const input=$('.person-title-search',card); const entry=findTitle(input.value);
  if(!entry){toast('请从列表选择职位，或使用“其他职位”新增');return;}
  addPersonTitle(card,entry); input.value='';
}
function setSalutation(card,value=''){
  const select=$('.person-salutation',card); const other=$('.person-salutation-other',card);
  const standard=['','Mr.','Ms.','Dr.','Prof.'];
  if(standard.includes(value)){select.value=value;other.value='';}
  else{select.value='__other__';other.value=value;}
  other.classList.toggle('is-hidden',select.value!=='__other__');
}
function currentSalutation(card){
  return $('.person-salutation',card).value==='__other__'
    ? $('.person-salutation-other',card).value.trim()
    : $('.person-salutation',card).value;
}

function switchTab(name){
  $$('.tab').forEach(b=>b.classList.toggle('active', b.dataset.tab===name));
  $$('.panel').forEach(p=>p.classList.toggle('active', p.id===`tab-${name}`));
  if(name==='rules') refreshPreview();
}
$$('.tab').forEach(b=>b.addEventListener('click',()=>switchTab(b.dataset.tab)));

function addEntity(data={}){
  const node=$('#entityTemplate').content.cloneNode(true);
  const card=$('.entity-card',node);
  card.dataset.id=data.id||uid();
  $('.entity-en',card).value=data.name_en||'';
  $('.entity-cn',card).value=data.name_cn||'';
  $('.entity-type',card).value=data.entity_type||'other';
  $('.remove-entity',card).onclick=()=>{card.remove(); refreshEntityOptions();};
  ['.entity-en','.entity-cn','.entity-type'].forEach(s=>$(s,card).addEventListener('input',()=>{updateEntityTitle(card);refreshEntityOptions();}));
  $('#entitiesList').append(card);
  updateEntityTitle(card); refreshEntityOptions();
}
function updateEntityTitle(card){ $('.entity-title',card).textContent=$('.entity-en',card).value||$('.entity-cn',card).value||'公司主体'; }

function currentEntities(){
  return $$('.entity-card').map(card=>({
    id:card.dataset.id,
    name_en:$('.entity-en',card).value.trim(),
    name_cn:$('.entity-cn',card).value.trim(),
    entity_type:$('.entity-type',card).value,
  }));
}
function refreshEntityOptions(){
  const entities=currentEntities();
  $$('.capacity-row').forEach(row=>{
    const select=$('.capacity-entity',row); const old=select.value;
    select.innerHTML='<option value="">选择代表主体</option>'+entities.filter(e=>e.entity_type!=='issuer').map(e=>`<option value="${e.id}">${escapeHtml(e.name_en||e.name_cn||'未命名主体')}</option>`).join('');
    select.value=old;
    updateCapacityVisibility(row);
  });
}

function addPerson(data={}){
  const node=$('#personTemplate').content.cloneNode(true);
  const card=$('.person-card',node); card.dataset.id=data.id||uid();
  setSalutation(card,data.salutation||'');
  $('.person-en',card).value=data.name_en||'';
  $('.person-cn',card).value=data.name_cn||'';
  card._positions=(data.positions||[]).map(normalizedTitle);
  if(!card._positions.length && (data.title_en||data.title_cn)){
    card._positions=[normalizedTitle({id:`legacy-${uid()}`,title_en:data.title_en||'',title_cn:data.title_cn||'',custom:true})];
  }
  $('.person-status',card).value=data.current_status||'current';
  $('.remove-person',card).onclick=()=>card.remove();
  $('.add-capacity',card).onclick=()=>addCapacity(card);
  $('.person-salutation',card).onchange=()=>{
    $('.person-salutation-other',card).classList.toggle(
      'is-hidden', $('.person-salutation',card).value!=='__other__'
    );
  };
  $('.add-person-title',card).onclick=()=>addSearchedTitle(card);
  $('.person-title-search',card).onkeydown=event=>{if(event.key==='Enter'){event.preventDefault();addSearchedTitle(card);}};
  $('.show-custom-title',card).onclick=()=>$('.custom-title-editor',card).classList.remove('is-hidden');
  $('.cancel-custom-title',card).onclick=()=>$('.custom-title-editor',card).classList.add('is-hidden');
  $('.save-custom-title',card).onclick=()=>{
    const titleEn=$('.custom-title-en',card).value.trim(); const titleCn=$('.custom-title-cn',card).value.trim();
    if(!titleEn||!titleCn){toast('新增职位时请同时填写中英文');return;}
    let entry=titleCatalog().find(item=>item.title_en.toLowerCase()===titleEn.toLowerCase() && item.title_cn===titleCn);
    if(!entry){entry=normalizedTitle({id:`custom-${uid()}`,title_en:titleEn,title_cn:titleCn,custom:true});projectCustomTitles.push(entry);refreshTitleCatalogs();}
    addPersonTitle(card,entry);
    $('.custom-title-en',card).value=''; $('.custom-title-cn',card).value=''; $('.custom-title-editor',card).classList.add('is-hidden');
  };
  $$('.person-en,.person-cn',card).forEach(el=>el.addEventListener('input',()=>updatePersonTitle(card)));
  $('#peopleList').append(card);
  refreshTitleCatalog(card); renderPersonTitles(card);
  (data.capacities||[]).forEach(c=>addCapacity(card,c));
  if(!(data.capacities||[]).length) addCapacity(card);
  updatePersonTitle(card);
}
function updatePersonTitle(card){ $('.person-title',card).textContent=$('.person-en',card).value||$('.person-cn',card).value||'签署人'; }
function addCapacity(personCard,data={}){
  const node=$('#capacityTemplate').content.cloneNode(true);
  const row=$('.capacity-row',node);
  $('.capacity-role',row).value=data.role||'executive_director';
  $('.capacity-title-en',row).value=data.title_en_override||'';
  $('.capacity-title-cn',row).value=data.title_cn_override||'';
  $('.remove-capacity',row).onclick=()=>row.remove();
  $('.capacity-role',row).onchange=()=>updateCapacityVisibility(row);
  $('.capacities',personCard).append(row);
  refreshEntityOptions();
  $('.capacity-entity',row).value=data.represented_entity_id||'';
  updateCapacityVisibility(row);
}
function updateCapacityVisibility(row){
  const needs=$('.capacity-role',row).value==='controlling_shareholder_representative';
  $('.capacity-entity',row).classList.toggle('hidden',!needs);
  if(!needs) $('.capacity-entity',row).value='';
}

function collectProject(){
  const entities=currentEntities();
  const issuer=entities.find(e=>e.entity_type==='issuer')||entities[0];
  const people=$$('.person-card').map(card=>({
    id:card.dataset.id,
    name_en:$('.person-en',card).value.trim(), name_cn:$('.person-cn',card).value.trim(), salutation:currentSalutation(card),
    title_en:$('.person-title-en',card).value.trim(), title_cn:$('.person-title-cn',card).value.trim(), current_status:$('.person-status',card).value, remarks:'',
    positions:card._positions.map(normalizedTitle),
    capacities:$$('.capacity-row',card).map(row=>({
      role:$('.capacity-role',row).value,
      represented_entity_id:$('.capacity-entity',row).value||null,
      title_en_override:$('.capacity-title-en',row).value.trim()||null,
      title_cn_override:$('.capacity-title-cn',row).value.trim()||null,
    }))
  }));
  return {
    id:currentProjectId,
    project_name:$('#projectName').value.trim(), issuer_entity_id:issuer?.id||'',
    issuer_counsel:{name:$('#issuerCounselName').value.trim(),abbreviation:$('#issuerCounselAbbr').value.trim()},
    sponsor_counsel:{name:$('#sponsorCounselName').value.trim(),abbreviation:$('#sponsorCounselAbbr').value.trim()},
    represented_side:$('#representedSide').value,
    entities,people,custom_titles:projectCustomTitles.map(normalizedTitle),
    options:{
      include_senior_management_training:$('#includeSmTraining').checked,
      include_optional_senior_management_training_confirmation:$('#includeSmTrainingConfirmation').checked,
      checklist_title_en:'Signing Master Checklist for A1 Submission', checklist_title_cn:'提交 A1 申请签字控制表'
    },
    rule_overrides:[]
  };
}

function validateProject(p){
  const out=[];
  if(!p.project_name) out.push('请填写 Project Name；该名称会显示在 Checklist 顶部及签字包名称中。');
  if(!p.entities.some(e=>e.entity_type==='issuer')) out.push('请至少设置一个发行人主体。');
  if(!p.people.length) out.push('请至少加入一名签署人。');
  p.people.forEach(person=>{
    if(!person.name_en && !person.name_cn) out.push('存在未填写姓名的签署人。');
    person.capacities.forEach(c=>{
      if(c.role==='controlling_shareholder_representative' && !c.represented_entity_id) out.push(`${person.name_en||person.name_cn} 的控股股东代表身份尚未选择代表主体。`);
      if(c.role==='former_director' && person.current_status!=='former') out.push(`${person.name_en||person.name_cn} 已选择离任董事身份，建议把 Status 改为 Former。`);
    });
  });
  return out;
}

async function refreshPreview(){
  const project=collectProject(); const issues=validateProject(project); const box=$('#validationBox');
  box.innerHTML=issues.length?issues.map(x=>`<div class="item warn">${escapeHtml(x)}</div>`).join(''):'<div class="item ok">规则校验通过。Former Director 会固定触发 DDQ 与 background/litigation confirmation。纯高级管理人员默认不会触发董事培训文件。</div>';
  const res=await fetch('/api/preview',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(project)});
  if(!res.ok){toast('规则预览失败');return}
  const data=await res.json();
  const tbody=$('#previewTable tbody'); tbody.innerHTML='';
  data.rows.forEach(r=>{
    const tr=document.createElement('tr');
    tr.innerHTML=`<td><strong>${escapeHtml(r.checklist_ref)}</strong></td><td>${escapeHtml(r.person_name_en)}<br>${escapeHtml(r.person_name_cn)}</td><td>${escapeHtml(ROLE_LABEL[r.role]||r.role)}</td><td>${escapeHtml(r.entity_name_en||r.entity_name_cn||'')}</td><td>${escapeHtml(r.document_name_cn)}<br><span class="muted">${escapeHtml(r.document_name_en)}</span>${r.note_cn?`<br><em>${escapeHtml(r.note_cn)}</em>`:''}</td><td>${escapeHtml(r.responsible_side==='issuer'?($('#issuerCounselAbbr').value||'Issuer Counsel'):($('#sponsorCounselAbbr').value||'Sponsor Counsel'))}</td><td>${r.copies}</td><td>${escapeHtml(r.scope)}</td>`;
    tbody.append(tr);
  });
}

async function saveProject(){
  const project=collectProject();
  const res=await fetch('/api/projects',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(project)});
  if(!res.ok){toast('保存失败');return}
  const saved=await res.json(); currentProjectId=saved.id; toast('项目已保存'); loadProjectList();
}
async function loadProjectList(){
  const res=await fetch('/api/projects'); const rows=await res.json();
  $('#projectList').innerHTML=rows.map(p=>`<div class="project-item" data-id="${p.id}"><div class="name">${escapeHtml(p.project_name)}</div><div class="time">${escapeHtml(new Date(p.updated_at).toLocaleString())}</div></div>`).join('');
  $$('.project-item').forEach(el=>el.onclick=()=>loadProject(el.dataset.id));
}
async function loadProject(id){
  const res=await fetch(`/api/projects/${id}`); if(!res.ok)return; const p=await res.json(); currentProjectId=p.id;
  $('#projectName').value=p.project_name||''; $('#representedSide').value=p.represented_side||'issuer';
  $('#issuerCounselName').value=p.issuer_counsel?.name||''; $('#issuerCounselAbbr').value=p.issuer_counsel?.abbreviation||'';
  $('#sponsorCounselName').value=p.sponsor_counsel?.name||''; $('#sponsorCounselAbbr').value=p.sponsor_counsel?.abbreviation||'';
  $('#includeSmTraining').checked=!!p.options?.include_senior_management_training; $('#includeSmTrainingConfirmation').checked=!!p.options?.include_optional_senior_management_training_confirmation;
  projectCustomTitles=(p.custom_titles||[]).map(normalizedTitle);
  $('#entitiesList').innerHTML=''; (p.entities||[]).forEach(addEntity);
  $('#peopleList').innerHTML=''; (p.people||[]).forEach(addPerson);
  switchTab('project'); toast('项目已载入');
}
function newProject(){
  currentProjectId=null; $('#projectName').value=''; $('#representedSide').value='issuer';
  projectCustomTitles=[];
  $('#issuerCounselName').value=''; $('#issuerCounselAbbr').value='JTHK'; $('#sponsorCounselName').value=''; $('#sponsorCounselAbbr').value='ZLHK';
  $('#includeSmTraining').checked=false; $('#includeSmTrainingConfirmation').checked=false;
  $('#entitiesList').innerHTML=''; $('#peopleList').innerHTML='';
  addEntity({name_en:'',name_cn:'',entity_type:'issuer'}); switchTab('project');
}

function responseFilename(res, fallback){
  const disposition=res.headers.get('Content-Disposition')||'';
  const encoded=disposition.match(/filename\*=UTF-8''([^;]+)/i);
  if(encoded){try{return decodeURIComponent(encoded[1])}catch(_){}}
  const plain=disposition.match(/filename="?([^";]+)"?/i);
  return plain?.[1]||fallback;
}

async function downloadEndpoint(url, fallbackFilename){
  const project=collectProject(); const issues=validateProject(project); if(issues.length){switchTab('rules');toast('请先处理规则校验提示');return;}
  toast('正在生成文件');
  const res=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(project)});
  if(!res.ok){toast('生成失败');return}
  const blob=await res.blob(); saveDownload(blob,responseFilename(res,fallbackFilename)); toast('文件已生成');
}

function saveDownload(blob,filename){
  const a=document.createElement('a'); a.href=URL.createObjectURL(blob); a.download=filename; document.body.append(a); a.click();
  const href=a.href; a.remove(); setTimeout(()=>URL.revokeObjectURL(href),1000);
}

async function responseErrorMessage(res){
  try{
    const data=await res.json();
    if(data?.detail)return data.detail;
  }catch(_){}
  return `转换失败（${res.status}）`;
}

async function refreshWordToPdfStatus(){
  const status=$('#wordToPdfStatus'); const button=$('#convertWordToPdfBtn');
  try{
    const res=await fetch('/api/convert/word-to-pdf/status');
    if(!res.ok)throw new Error('status unavailable');
    const data=await res.json(); pdfConversionAvailable=!!data.available;
    status.textContent=data.message||''; status.className=`conversion-status ${data.available?'ok':'warn'}`;
  }catch(_){
    pdfConversionAvailable=false; status.textContent='无法连接本机转换服务，请确认网站后端已经启动。'; status.className='conversion-status warn';
  }
  button.disabled=!pdfConversionAvailable||!$('#wordToPdfInput').files.length;
}

async function convertWordToPdf(){
  const input=$('#wordToPdfInput'); const button=$('#convertWordToPdfBtn'); const status=$('#wordToPdfStatus');
  const file=input.files[0];
  if(!file){toast('请先选择 DOCX 或 ZIP');return;}
  if(!pdfConversionAvailable){toast('本机转换服务不可用');return;}
  if(file.size>200*1024*1024){toast('单次转换上限为 200 MB');return;}

  const previous=button.textContent; button.disabled=true; button.textContent='正在转换…';
  status.textContent='正在本机转换；文件较多时可能需要数分钟，请不要关闭页面。'; status.className='conversion-status';
  try{
    const res=await fetch(`/api/convert/word-to-pdf?filename=${encodeURIComponent(file.name)}`,{
      method:'POST',headers:{'Content-Type':'application/octet-stream'},body:file,
    });
    if(!res.ok)throw new Error(await responseErrorMessage(res));
    const blob=await res.blob(); const count=res.headers.get('X-Converted-Files')||'1';
    saveDownload(blob,responseFilename(res,file.name.replace(/\.(docx|zip)$/i,' - PDF.$1')));
    status.textContent=`转换完成：共生成 ${count} 个 PDF。`; status.className='conversion-status ok'; toast('PDF 已生成');
  }catch(error){
    status.textContent=error.message||'转换失败，请检查文件。'; status.className='conversion-status warn'; toast('转换失败');
  }finally{
    button.textContent=previous; button.disabled=!pdfConversionAvailable||!input.files.length;
  }
}

function escapeHtml(s=''){return s.replace(/[&<>'"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[c]));}

$('#addEntityBtn').onclick=()=>addEntity(); $('#addPersonBtn').onclick=()=>addPerson(); $('#newProjectBtn').onclick=newProject; $('#saveProjectBtn').onclick=saveProject; $('#refreshPreviewBtn').onclick=refreshPreview;
$('#generateChecklistBtn').onclick=()=>downloadEndpoint('/api/generate/checklist','A1 Signing Master Checklist.docx');
$('#generateMyPackBtn').onclick=()=>downloadEndpoint(`/api/generate/pack?side=${$('#representedSide').value}`,'A1 signing pages.zip');
$('#generateAllPackBtn').onclick=()=>downloadEndpoint('/api/generate/pack?side=all','A1 signing pages - ALL.zip');
$('#wordToPdfInput').onchange=()=>{
  const file=$('#wordToPdfInput').files[0];
  $('#wordToPdfFileName').textContent=file?`${file.name} · ${(file.size/1024/1024).toFixed(1)} MB`:'尚未选择文件';
  $('#convertWordToPdfBtn').disabled=!pdfConversionAvailable||!file;
};
$('#convertWordToPdfBtn').onclick=convertWordToPdf;

newProject(); loadProjectList(); refreshWordToPdfStatus();
