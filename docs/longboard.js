const $ = (selector, root=document) => root.querySelector(selector);
const $$ = (selector, root=document) => [...root.querySelectorAll(selector)];
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).slice(2));

const catalogueDocuments = structuredClone(window.LONG_BOARD_DOCUMENTS || []);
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

function options(rows,selected=''){return rows.map(([value,label])=>`<option value="${value}"${value===selected?' selected':''}>${label}</option>`).join('');}
function escapeHtml(value=''){return String(value).replace(/[&<>'"]/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[char]));}
function toast(message){const element=$('#toast');element.textContent=message;element.classList.add('show');setTimeout(()=>element.classList.remove('show'),2300);}
function switchTab(name){
  $$('.tab').forEach(button=>button.classList.toggle('active',button.dataset.tab===name));
  $$('.panel').forEach(panel=>panel.classList.toggle('active',panel.id===`tab-${name}`));
  if(name==='preview')refreshPreview();
}

function addSubject(data={}){
  const fragment=$('#subjectTemplate').content.cloneNode(true);const card=$('.subject-card',fragment);card.dataset.id=data.id||uid();
  $('.subject-type',card).value=data.subject_type||'individual';$('.subject-en',card).value=data.name_en||'';$('.subject-cn',card).value=data.name_cn||'';
  $('.subject-salutation',card).value=data.salutation||'';$('.signer-en',card).value=data.signer_name_en||'';$('.signer-cn',card).value=data.signer_name_cn||'';
  $('.title-en',card).value=data.title_en||'';$('.title-cn',card).value=data.title_cn||'';
  const roles=new Set(data.roles||[]);$$('.role-options input',card).forEach(input=>input.checked=roles.has(input.value));
  $('.remove-subject',card).onclick=()=>card.remove();$('.subject-type',card).onchange=()=>updateSubjectCard(card);
  $$('.subject-en,.subject-cn',card).forEach(input=>input.addEventListener('input',()=>updateSubjectCard(card)));
  $('#subjectsList').append(card);updateSubjectCard(card);
}
function updateSubjectCard(card){
  const corporate=$('.subject-type',card).value==='corporate';card.classList.toggle('is-individual',!corporate);$('.subject-salutation',card).disabled=corporate;
  $('.subject-title',card).textContent=$('.subject-en',card).value||$('.subject-cn',card).value||(corporate?'公司主体':'签署人');
}
function currentSubjects(){return $$('.subject-card').map(card=>({
  id:card.dataset.id,subject_type:$('.subject-type',card).value,name_en:$('.subject-en',card).value.trim(),name_cn:$('.subject-cn',card).value.trim(),
  salutation:$('.subject-salutation',card).value,signer_name_en:$('.signer-en',card).value.trim(),signer_name_cn:$('.signer-cn',card).value.trim(),
  title_en:$('.title-en',card).value.trim(),title_cn:$('.title-cn',card).value.trim(),roles:$$('.role-options input:checked',card).map(input=>input.value),
}));}

function addDocument(data={}){
  const row=document.createElement('tr');row.dataset.id=data.id||uid();row.dataset.party=data.responsible_party||'issuer_counsel';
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
  $('.remove-document',row).onclick=()=>row.remove();$('.doc-party',row).onchange=event=>row.dataset.party=event.target.value;
  $('.doc-generate input',row).onchange=()=>syncDocumentTemplate(row);$('#documentsBody').append(row);syncDocumentTemplate(row);
}
function syncDocumentTemplate(row){const enabled=$('.doc-generate input',row).checked;const select=$('.doc-template',row);select.disabled=!enabled;if(!enabled)select.value='none';else if(select.value==='none')select.value='corporate_general';}
function currentDocuments(){return $$('#documentsBody tr').map(row=>({
  id:row.dataset.id,number:$('.doc-number',row).value.trim(),section:$('.doc-section',row).value.trim(),name_cn:$('.doc-cn',row).value.trim(),name_en:$('.doc-en',row).value.trim(),summary:'',
  copies:Math.max(1,Number($('.doc-copies',row).value)||1),purpose:$('.doc-purpose',row).value.trim(),responsible_party:$('.doc-party',row).value,scope:$('.doc-scope',row).value,
  selected_subject_ids:[],enabled:$('.doc-enabled input',row).checked,generate_document:$('.doc-generate input',row).checked,
  template_family:$('.doc-generate input',row).checked?$('.doc-template',row).value:'none',note:$('.doc-note',row).value.trim(),
}));}
function setDocuments(documents){$('#documentsBody').innerHTML='';(documents||[]).forEach(addDocument);}

function collectProject(){return {
  project_name:$('#projectName').value.trim(),
  intermediaries:{
    issuer_counsel:$('#issuerCounsel').value.trim(),issuer_counsel_abbreviation:$('#issuerCounselAbbr').value.trim(),sponsor_counsel:$('#sponsorCounsel').value.trim(),
    sponsor_counsel_abbreviation:$('#sponsorCounselAbbr').value.trim(),auditor:$('#auditor').value.trim(),overseas_counsel:$('#overseasCounsel').value.trim(),
    share_registrar:$('#shareRegistrar').value.trim(),receiving_bank:$('#receivingBank').value.trim(),other:$('#otherParty').value.trim(),
  },subjects:currentSubjects(),documents:currentDocuments(),
};}
function validateProject(project){
  const issues=[];if(!project.project_name)issues.push('请填写 Project Name。');if(!project.subjects.length)issues.push('请至少录入一个主体或签署人。');
  if(!project.subjects.some(subject=>subject.roles.includes('issuer')))issues.push('请录入发行人，并勾选“发行人”身份。');
  project.subjects.forEach((subject,index)=>{
    if(!subject.name_en&&!subject.name_cn)issues.push(`第 ${index+1} 个主体／签署人尚未填写名称。`);
    if(!subject.roles.length)issues.push(`${subject.name_en||subject.name_cn||`第 ${index+1} 项`} 尚未勾选身份。`);
    const needsIssuerSignature=subject.subject_type==='corporate'&&subject.roles.includes('issuer')&&project.documents.some(document=>document.enabled&&document.generate_document&&document.scope==='issuer');
    if(needsIssuerSignature&&!subject.signer_name_en&&!subject.signer_name_cn)issues.push('发行人尚未填写公司签署人姓名。');
  });
  const enabled=project.documents.filter(document=>document.enabled);if(!enabled.length)issues.push('文件清单没有启用任何文件。');
  const seen=new Set();enabled.forEach((document,index)=>{if(!document.name_cn&&!document.name_en)issues.push(`第 ${index+1} 个启用文件没有文件名。`);const key=document.number?`${document.section}::${document.number}`:'';if(key&&seen.has(key))issues.push(`${document.section||'未分类'}的 Checklist 编号 ${document.number} 重复。`);if(key)seen.add(key);});
  return [...new Set(issues)];
}
function newProject(){
  $('#projectName').value='';$('#issuerCounsel').value='';$('#issuerCounselAbbr').value='';$('#sponsorCounsel').value='Jingtian & Gongcheng LLP';$('#sponsorCounselAbbr').value='JTHK';
  $('#auditor').value='EY';$('#overseasCounsel').value='';$('#shareRegistrar').value='Computershare';$('#receivingBank').value='';$('#otherParty').value='';
  $('#subjectsList').innerHTML='';addSubject({subject_type:'corporate',roles:['issuer']});setDocuments(structuredClone(catalogueDocuments));switchTab('project');
}
function refreshPreview(){
  const project=collectProject();const issues=validateProject(project);$('#validationBox').innerHTML=issues.length?issues.map(issue=>`<div class="item warn">${escapeHtml(issue)}</div>`).join(''):'<div class="item ok">检查通过：已找到发行人、适用人员和唯一的 Checklist 编号。</div>';
  const rows=BrowserDocgen.longPreviewRows(project);$('#previewSummary').innerHTML=`<span class="summary-pill">${rows.length} 项实际签署任务</span><span class="summary-pill">${new Set(rows.map(row=>row.document_id)).size} 类文件</span><span class="summary-pill">${rows.filter(row=>row.generate_document).length} 个 Word 文件</span>`;
  $('#previewBody').innerHTML=rows.map(row=>`<tr><td><strong>${escapeHtml(row.reference)}</strong></td><td>${escapeHtml(row.section)}</td><td>${escapeHtml(row.document_name_cn)}<br><span class="muted">${escapeHtml(row.document_name_en)}</span></td><td>${escapeHtml(row.subject_name)}</td><td>${row.copies}</td><td>${escapeHtml(row.responsible_party_display)}</td><td>${row.generate_document?'生成':'仅 Checklist'}</td><td>${escapeHtml(row.note||'')}</td></tr>`).join('');
}
async function generateFile(kind){
  const project=collectProject();const issues=validateProject(project);if(issues.length){switchTab('preview');toast('请先处理检查提示');return;}toast('正在生成文件');
  try{
    if(kind==='checklist'){const blob=await BrowserDocgen.documentBlob(BrowserDocgen.longChecklist(project));BrowserDocgen.saveBlob(blob,BrowserDocgen.longChecklistFilename(project));}
    else{const blob=await BrowserDocgen.longPackBlob(project);BrowserDocgen.saveBlob(blob,`${BrowserDocgen.longPackRoot(project)}.zip`);}
    toast('文件已在浏览器中生成');
  }catch(error){console.error(error);toast('生成失败，请刷新页面后重试');}
}

$$('.tab').forEach(button=>button.onclick=()=>switchTab(button.dataset.tab));
$('#addSubjectBtn').onclick=()=>addSubject();$('#addDocumentBtn').onclick=()=>addDocument({number:String(currentDocuments().length+1)});$('#newProjectBtn').onclick=newProject;$('#refreshPreviewBtn').onclick=refreshPreview;
$('#showSponsorDocsBtn').onclick=()=>$$('#documentsBody tr').forEach(row=>row.classList.toggle('filtered-out',row.dataset.party!=='sponsor_counsel'));
$('#showIssuerDocsBtn').onclick=()=>$$('#documentsBody tr').forEach(row=>row.classList.toggle('filtered-out',row.dataset.party!=='issuer_counsel'));
$('#showAllDocsBtn').onclick=()=>$$('#documentsBody tr').forEach(row=>row.classList.remove('filtered-out'));
$('#generateChecklistBtn').onclick=()=>generateFile('checklist');$('#generateFullPackBtn').onclick=()=>generateFile('pack');

newProject();
