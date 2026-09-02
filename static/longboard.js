const $ = (selector, root=document) => root.querySelector(selector);
const $$ = (selector, root=document) => [...root.querySelectorAll(selector)];
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).slice(2));

let currentProjectId = null;
let catalogueDocuments = [];
let pdfConversionAvailable = false;

const SCOPE_OPTIONS = [
  ['issuer','发行人'],['directors','全体董事'],['executive_directors','执行董事'],
  ['non_executive_directors','非执行董事'],['independent_non_executive_directors','独立非执行董事'],
  ['chief_executive_officer','首席执行官'],['chief_financial_officer','首席财务官'],
  ['senior_management','高级管理人员'],['company_secretaries','公司秘书'],
  ['controlling_shareholders','控股股东'],['all_individuals','全部个人'],
];
const PARTY_OPTIONS = [
  ['issuer_counsel','公司律师'],['sponsor_counsel','保荐人律师'],['auditor','审计师'],
  ['overseas_counsel','公司境外律师'],['share_registrar','股份登记处'],
  ['receiving_bank','收款银行'],['company','公司'],['other','其他'],
];
const TEMPLATE_OPTIONS = [
  ['none','不生成'],['corporate_general','公司／一般签字页'],['corporate_hkua','包销协议（见证）'],
  ['corporate_iua','国际包销协议'],['profit_board','董事会批准签字页'],
  ['pricing_acceptance','定价确认签字页'],['specimen_signatures','签名式样表'],
  ['individual_signature','个人签字页'],['individual_witness','个人签字页（见证）'],
  ['certificate','证明书签字页'],
];

function options(rows, selected=''){
  return rows.map(([value,label])=>`<option value="${value}"${value===selected?' selected':''}>${label}</option>`).join('');
}
function escapeHtml(value=''){
  return String(value).replace(/[&<>'"]/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[char]));
}
function toast(message){
  const element=$('#toast'); element.textContent=message; element.classList.add('show');
  setTimeout(()=>element.classList.remove('show'),2300);
}
function switchTab(name){
  $$('.tab').forEach(button=>button.classList.toggle('active',button.dataset.tab===name));
  $$('.panel').forEach(panel=>panel.classList.toggle('active',panel.id===`tab-${name}`));
  if(name==='preview')refreshPreview();
}

function addSubject(data={}){
  const fragment=$('#subjectTemplate').content.cloneNode(true);
  const card=$('.subject-card',fragment); card.dataset.id=data.id||uid();
  $('.subject-type',card).value=data.subject_type||'individual';
  $('.subject-en',card).value=data.name_en||''; $('.subject-cn',card).value=data.name_cn||'';
  $('.subject-salutation',card).value=data.salutation||'';
  $('.signer-en',card).value=data.signer_name_en||''; $('.signer-cn',card).value=data.signer_name_cn||'';
  $('.title-en',card).value=data.title_en||''; $('.title-cn',card).value=data.title_cn||'';
  const roles=new Set(data.roles||[]);
  $$('.role-options input',card).forEach(input=>input.checked=roles.has(input.value));
  $('.remove-subject',card).onclick=()=>card.remove();
  $('.subject-type',card).onchange=()=>updateSubjectCard(card);
  $$('.subject-en,.subject-cn',card).forEach(input=>input.addEventListener('input',()=>updateSubjectCard(card)));
  $('#subjectsList').append(card); updateSubjectCard(card);
}
function updateSubjectCard(card){
  const corporate=$('.subject-type',card).value==='corporate';
  card.classList.toggle('is-individual',!corporate);
  $('.subject-salutation',card).disabled=corporate;
  $('.subject-title',card).textContent=$('.subject-en',card).value||$('.subject-cn',card).value||(corporate?'公司主体':'签署人');
}
function currentSubjects(){
  return $$('.subject-card').map(card=>({
    id:card.dataset.id,
    subject_type:$('.subject-type',card).value,
    name_en:$('.subject-en',card).value.trim(), name_cn:$('.subject-cn',card).value.trim(),
    salutation:$('.subject-salutation',card).value,
    signer_name_en:$('.signer-en',card).value.trim(), signer_name_cn:$('.signer-cn',card).value.trim(),
    title_en:$('.title-en',card).value.trim(), title_cn:$('.title-cn',card).value.trim(),
    roles:$$('.role-options input:checked',card).map(input=>input.value),
  }));
}

function addDocument(data={}){
  const row=document.createElement('tr'); row.dataset.id=data.id||uid();
  row.dataset.party=data.responsible_party||'issuer_counsel';
  row.innerHTML=`
    <td class="doc-enabled"><input type="checkbox" ${data.enabled!==false?'checked':''} /></td>
    <td><input class="doc-number" value="${escapeHtml(data.number||'')}" aria-label="编号" /></td>
    <td><input class="doc-section" value="${escapeHtml(data.section||'自定义文件')}" aria-label="分类" /></td>
    <td><div class="doc-name-fields"><input class="doc-cn" value="${escapeHtml(data.name_cn||'')}" placeholder="中文文件名" /><input class="doc-en" value="${escapeHtml(data.name_en||'')}" placeholder="English document name" /></div></td>
    <td><select class="doc-scope">${options(SCOPE_OPTIONS,data.scope||'issuer')}</select></td>
    <td><input class="doc-copies" type="number" min="1" max="100" value="${Number(data.copies)||1}" /></td>
    <td><select class="doc-party">${options(PARTY_OPTIONS,data.responsible_party||'issuer_counsel')}</select></td>
    <td class="doc-generate"><input type="checkbox" ${data.generate_document!==false?'checked':''} /></td>
    <td><select class="doc-template">${options(TEMPLATE_OPTIONS,data.template_family||'corporate_general')}</select></td>
    <td><div class="doc-notes-fields"><input class="doc-purpose" value="${escapeHtml(data.purpose||'')}" placeholder="Footer／文件用途" /><input class="doc-note" value="${escapeHtml(data.note||'')}" placeholder="备注" /></div></td>
    <td><button type="button" class="link danger remove-document">删除</button></td>`;
  $('.remove-document',row).onclick=()=>row.remove();
  $('.doc-party',row).onchange=event=>row.dataset.party=event.target.value;
  $('.doc-generate input',row).onchange=()=>syncDocumentTemplate(row);
  $('#documentsBody').append(row); syncDocumentTemplate(row);
}
function syncDocumentTemplate(row){
  const enabled=$('.doc-generate input',row).checked;
  const select=$('.doc-template',row); select.disabled=!enabled;
  if(!enabled)select.value='none';
  else if(select.value==='none')select.value='corporate_general';
}
function currentDocuments(){
  return $$('#documentsBody tr').map(row=>({
    id:row.dataset.id, number:$('.doc-number',row).value.trim(), section:$('.doc-section',row).value.trim(),
    name_cn:$('.doc-cn',row).value.trim(), name_en:$('.doc-en',row).value.trim(), summary:'',
    copies:Math.max(1,Number($('.doc-copies',row).value)||1),
    purpose:$('.doc-purpose',row).value.trim(), responsible_party:$('.doc-party',row).value,
    scope:$('.doc-scope',row).value, selected_subject_ids:[], enabled:$('.doc-enabled input',row).checked,
    generate_document:$('.doc-generate input',row).checked,
    template_family:$('.doc-generate input',row).checked?$('.doc-template',row).value:'none',
    note:$('.doc-note',row).value.trim(),
  }));
}
function setDocuments(documents){
  $('#documentsBody').innerHTML=''; (documents||[]).forEach(addDocument);
}

function collectProject(){
  return {
    id:currentProjectId, project_name:$('#projectName').value.trim(),
    intermediaries:{
      issuer_counsel:$('#issuerCounsel').value.trim(), issuer_counsel_abbreviation:$('#issuerCounselAbbr').value.trim(),
      sponsor_counsel:$('#sponsorCounsel').value.trim(), sponsor_counsel_abbreviation:$('#sponsorCounselAbbr').value.trim(),
      auditor:$('#auditor').value.trim(), overseas_counsel:$('#overseasCounsel').value.trim(),
      share_registrar:$('#shareRegistrar').value.trim(), receiving_bank:$('#receivingBank').value.trim(),
      other:$('#otherParty').value.trim(),
    },
    subjects:currentSubjects(), documents:currentDocuments(),
  };
}
function validateProject(project){
  const issues=[];
  if(!project.project_name)issues.push('请填写 Project Name。');
  if(!project.subjects.length)issues.push('请至少录入一个主体或签署人。');
  if(!project.subjects.some(subject=>subject.roles.includes('issuer')))issues.push('请录入发行人，并勾选“发行人”身份。');
  project.subjects.forEach((subject,index)=>{
    if(!subject.name_en&&!subject.name_cn)issues.push(`第 ${index+1} 个主体／签署人尚未填写名称。`);
    if(!subject.roles.length)issues.push(`${subject.name_en||subject.name_cn||`第 ${index+1} 项`} 尚未勾选身份。`);
    if(subject.subject_type==='corporate' && project.documents.some(document=>document.enabled&&document.generate_document&&document.scope==='issuer') && subject.roles.includes('issuer') && !subject.signer_name_en&&!subject.signer_name_cn){
      issues.push('发行人尚未填写公司签署人姓名。');
    }
  });
  const enabled=project.documents.filter(document=>document.enabled);
  if(!enabled.length)issues.push('文件清单没有启用任何文件。');
  const seen=new Set();
  enabled.forEach((document,index)=>{
    if(!document.name_cn&&!document.name_en)issues.push(`第 ${index+1} 个启用文件没有文件名。`);
    const number=document.number.trim();
    const key=number?`${document.section.trim()}::${number}`:'';
    if(key&&seen.has(key))issues.push(`${document.section||'未分类'}的 Checklist 编号 ${number} 重复。`);
    if(key)seen.add(key);
  });
  return [...new Set(issues)];
}

async function loadCatalogue(){
  const response=await fetch('/api/long-board/catalogue');
  if(!response.ok)throw new Error('无法载入长董事会文件清单');
  const catalogue=await response.json(); catalogueDocuments=catalogue.documents||[];
  if(catalogue.description)$('#catalogueDescription').textContent=`${catalogue.description}份数及项目特有文件仍需逐项核对。`;
}

async function saveProject(){
  const project=collectProject();
  if(!project.project_name){toast('请先填写项目名称');return;}
  const response=await fetch('/api/long-board/projects',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(project)});
  if(!response.ok){toast('项目保存失败');return;}
  const saved=await response.json(); currentProjectId=saved.id; await loadProjectList(); toast('长董事会项目已保存');
}
async function loadProjectList(){
  const response=await fetch('/api/long-board/projects');
  const rows=response.ok?await response.json():[];
  $('#projectList').innerHTML=rows.map(project=>`<div class="project-item" data-id="${project.id}"><div class="name">${escapeHtml(project.project_name)}</div><div class="time">${escapeHtml(new Date(project.updated_at).toLocaleString())}</div></div>`).join('');
  $$('.project-item').forEach(item=>item.onclick=()=>loadProject(item.dataset.id));
}
async function loadProject(id){
  const response=await fetch(`/api/long-board/projects/${id}`); if(!response.ok)return;
  const project=await response.json(); currentProjectId=project.id;
  $('#projectName').value=project.project_name||'';
  const intermediary=project.intermediaries||{};
  $('#issuerCounsel').value=intermediary.issuer_counsel||''; $('#issuerCounselAbbr').value=intermediary.issuer_counsel_abbreviation||'';
  $('#sponsorCounsel').value=intermediary.sponsor_counsel||''; $('#sponsorCounselAbbr').value=intermediary.sponsor_counsel_abbreviation||'';
  $('#auditor').value=intermediary.auditor||''; $('#overseasCounsel').value=intermediary.overseas_counsel||'';
  $('#shareRegistrar').value=intermediary.share_registrar||''; $('#receivingBank').value=intermediary.receiving_bank||''; $('#otherParty').value=intermediary.other||'';
  $('#subjectsList').innerHTML=''; (project.subjects||[]).forEach(addSubject); setDocuments(project.documents||[]);
  switchTab('project'); toast('项目已载入');
}
function newProject(){
  currentProjectId=null; $('#projectName').value='';
  $('#issuerCounsel').value=''; $('#issuerCounselAbbr').value='';
  $('#sponsorCounsel').value='Jingtian & Gongcheng LLP'; $('#sponsorCounselAbbr').value='JTHK'; $('#auditor').value='EY';
  $('#overseasCounsel').value=''; $('#shareRegistrar').value='Computershare'; $('#receivingBank').value=''; $('#otherParty').value='';
  $('#subjectsList').innerHTML=''; addSubject({subject_type:'corporate',roles:['issuer']});
  setDocuments(structuredClone(catalogueDocuments)); switchTab('project');
}

async function refreshPreview(){
  const project=collectProject(); const issues=validateProject(project); const box=$('#validationBox');
  box.innerHTML=issues.length?issues.map(issue=>`<div class="item warn">${escapeHtml(issue)}</div>`).join(''):'<div class="item ok">检查通过：已找到发行人、适用人员和唯一的 Checklist 编号。</div>';
  const response=await fetch('/api/long-board/preview',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(project)});
  if(!response.ok){toast('预览失败');return;}
  const data=await response.json(); const rows=data.rows||[];
  $('#previewSummary').innerHTML=`<span class="summary-pill">${rows.length} 项实际签署任务</span><span class="summary-pill">${new Set(rows.map(row=>row.document_id)).size} 类文件</span><span class="summary-pill">${rows.filter(row=>row.generate_document).length} 个 Word 文件</span>`;
  $('#previewBody').innerHTML=rows.map(row=>`<tr><td><strong>${escapeHtml(row.reference)}</strong></td><td>${escapeHtml(row.section)}</td><td>${escapeHtml(row.document_name_cn)}<br><span class="muted">${escapeHtml(row.document_name_en)}</span></td><td>${escapeHtml(row.subject_name)}</td><td>${row.copies}</td><td>${escapeHtml(row.responsible_party_display)}</td><td>${row.generate_document?'生成':'仅 Checklist'}</td><td>${escapeHtml(row.note||'')}</td></tr>`).join('');
}

function responseFilename(response,fallback){
  const disposition=response.headers.get('Content-Disposition')||'';
  const encoded=disposition.match(/filename\*=UTF-8''([^;]+)/i);
  if(encoded){try{return decodeURIComponent(encoded[1])}catch(_){}}
  return fallback;
}
function saveDownload(blob,filename){
  const anchor=document.createElement('a'); anchor.href=URL.createObjectURL(blob); anchor.download=filename; document.body.append(anchor); anchor.click();
  const url=anchor.href; anchor.remove(); setTimeout(()=>URL.revokeObjectURL(url),1000);
}
async function downloadEndpoint(url,fallback){
  const project=collectProject(); const issues=validateProject(project);
  if(issues.length){switchTab('preview');toast('请先处理检查提示');return;}
  toast('正在生成文件');
  const response=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(project)});
  if(!response.ok){toast('生成失败');return;}
  saveDownload(await response.blob(),responseFilename(response,fallback)); toast('文件已生成');
}

async function responseErrorMessage(response){
  try{const data=await response.json();if(data?.detail)return data.detail;}catch(_){}
  return `转换失败（${response.status}）`;
}
async function refreshWordToPdfStatus(){
  const status=$('#wordToPdfStatus');
  try{
    const response=await fetch('/api/convert/word-to-pdf/status'); const data=await response.json();
    pdfConversionAvailable=!!data.available; status.textContent=data.message||''; status.className=`conversion-status ${data.available?'ok':'warn'}`;
  }catch(_){pdfConversionAvailable=false;status.textContent='无法连接本机转换服务。';status.className='conversion-status warn';}
  $('#convertWordToPdfBtn').disabled=!pdfConversionAvailable||!$('#wordToPdfInput').files.length;
}
async function convertWordToPdf(){
  const file=$('#wordToPdfInput').files[0]; if(!file||!pdfConversionAvailable)return;
  const button=$('#convertWordToPdfBtn'); button.disabled=true; button.textContent='正在转换…';
  try{
    const response=await fetch(`/api/convert/word-to-pdf?filename=${encodeURIComponent(file.name)}`,{method:'POST',headers:{'Content-Type':'application/octet-stream'},body:file});
    if(!response.ok)throw new Error(await responseErrorMessage(response));
    saveDownload(await response.blob(),responseFilename(response,'Long Board signing pages - PDF.zip'));
    $('#wordToPdfStatus').textContent='转换完成，请抽查分页。'; $('#wordToPdfStatus').className='conversion-status ok'; toast('PDF 已生成');
  }catch(error){$('#wordToPdfStatus').textContent=error.message;$('#wordToPdfStatus').className='conversion-status warn';toast('转换失败');}
  finally{button.textContent='一键转换并下载';button.disabled=!pdfConversionAvailable||!file;}
}

$$('.tab').forEach(button=>button.onclick=()=>switchTab(button.dataset.tab));
$('#addSubjectBtn').onclick=()=>addSubject(); $('#addDocumentBtn').onclick=()=>addDocument({number:String(currentDocuments().length+1)});
$('#newProjectBtn').onclick=newProject; $('#saveProjectBtn').onclick=saveProject; $('#refreshPreviewBtn').onclick=refreshPreview;
$('#showSponsorDocsBtn').onclick=()=>$$('#documentsBody tr').forEach(row=>row.classList.toggle('filtered-out',row.dataset.party!=='sponsor_counsel'));
$('#showIssuerDocsBtn').onclick=()=>$$('#documentsBody tr').forEach(row=>row.classList.toggle('filtered-out',row.dataset.party!=='issuer_counsel'));
$('#showAllDocsBtn').onclick=()=>$$('#documentsBody tr').forEach(row=>row.classList.remove('filtered-out'));
$('#generateChecklistBtn').onclick=()=>downloadEndpoint('/api/long-board/generate/checklist','Long Board Checklist.docx');
$('#generateFullPackBtn').onclick=()=>downloadEndpoint('/api/long-board/generate/pack?party=all','Long Board signing pages.zip');
$('#wordToPdfInput').onchange=()=>{
  const file=$('#wordToPdfInput').files[0]; $('#wordToPdfFileName').textContent=file?`${file.name} · ${(file.size/1024/1024).toFixed(1)} MB`:'尚未选择文件';
  $('#convertWordToPdfBtn').disabled=!pdfConversionAvailable||!file;
};
$('#convertWordToPdfBtn').onclick=convertWordToPdf;

(async()=>{
  try{await loadCatalogue();}catch(error){toast(error.message);}
  newProject(); await loadProjectList(); refreshWordToPdfStatus();
})();
