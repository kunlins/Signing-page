(function (root) {
  'use strict';

  const CN_FONT = 'Songti SC';
  const EN_FONT = 'Times New Roman';
  const DARK_BLUE = '213E6A';
  const LIGHT_BLUE = 'AFC4E5';
  const BURGUNDY = '8C2D34';
  const PARTY_FILLS = {
    issuer_counsel: 'DCE6F1', sponsor_counsel: 'EAF1DD', auditor: 'ECECEC',
    overseas_counsel: 'FFF2CC', share_registrar: 'FDE9D9', receiving_bank: 'E2F0D9',
    company: 'FFFFFF', other: 'FFFFFF',
  };

  const A1_RULES = {
    m103: rule('m103', 'M103 表格 (A1 表格) 发行人的承诺', "Form M103 (Form A1) (e-form) issuer's undertaking", 'issuer', 1, 'checklist_only', 'none', '递交 A1 申请时由电子系统生成，签字包不生成 Word。'),
    working_capital: rule('working_capital', '公司向保荐人确认营运资金充足的确认函', "Company's Confirmation Letter to the Sponsor Regarding Sufficiency of Working Capital", 'sponsor', 1, 'entity', 'corporate_general'),
    company_b2b: rule('company_b2b', '上市公司之背对背确认函', "Company's A1 back-to-back confirmations", 'sponsor', 2, 'entity', 'corporate_zlhk'),
    company_litigation: rule('company_litigation', '背景及诉讼查册确认函（代表公司及所有并表集团公司）', 'Confirmations regarding background and litigation search results', 'sponsor', 2, 'entity', 'corporate_zlhk', '', '诉讼调查结果确认函'),
    csrc_indemnity: rule('csrc_indemnity', '上市公司出具的中国证监会弥偿契据', 'CSRC indemnity letter from the Company', 'sponsor', 1, 'entity', 'corporate_general'),
    company_general: rule('company_general', '公司通用签字页', 'General Purpose Signing Pages Company', 'issuer', 6, 'entity', 'corporate_general_variants'),
    prospectus_cover: rule('prospectus_cover', '招股说明书封面确认函', 'Prospectus cover confirmation', 'issuer', 1, 'entity', 'corporate_cover_cn'),
    training_attendance: rule('training_attendance', '董高培训签到表', 'DSM training attendance form', 'issuer', 1, 'project', 'training_attendance'),
    director_training_confirmation: rule('director_training_confirmation', '董事确认函（董高培训）', "Director's confirmation (DSM training)", 'issuer', 1, 'person', 'director_training_confirmation_cn'),
    training_test: rule('training_test', '董高培训测试签署', 'DSM training test signature page', 'sponsor', 2, 'person', 'training_test_bilingual'),
    director_ddq: rule('director_ddq', '董事尽调问卷签字页', 'Director due diligence questionnaire signature page', 'sponsor', 2, 'person', 'ddq_current'),
    director_senior_ddq: rule('director_senior_ddq', '董事及高管尽调问卷签字页', 'Director and senior management due diligence questionnaire signature page', 'sponsor', 2, 'person', 'ddq_current'),
    senior_ddq: rule('senior_ddq', '高管尽调问卷签字页', 'Senior management due diligence questionnaire signature page', 'sponsor', 2, 'person', 'ddq_current'),
    ed_b2b: rule('ed_b2b', '执行董事之背对背确认函', "ED's A1 back-to-back confirmations", 'sponsor', 2, 'person', 'individual_zlhk'),
    ned_b2b: rule('ned_b2b', '非执行董事之背对背确认函', "NED's A1 back-to-back confirmations", 'sponsor', 2, 'person', 'individual_zlhk'),
    ined_b2b: rule('ined_b2b', '独立非执行董事之背对背确认函', "INED's A1 back-to-back confirmations", 'sponsor', 2, 'person', 'individual_zlhk'),
    senior_b2b: rule('senior_b2b', '高管之背对背确认函', "Senior Management's A1 back-to-back confirmations", 'sponsor', 2, 'person', 'individual_zlhk'),
    individual_litigation: rule('individual_litigation', '背景及诉讼查册确认函', 'Confirmations regarding background and litigation search results', 'sponsor', 2, 'person', 'individual_zlhk', '', '诉讼调查结果确认函'),
    individual_general: rule('individual_general', '个人通用签字页', 'General Purpose Signing Pages Individual', 'issuer', 5, 'person', 'individual_general_variants'),
    individual_connected: rule('individual_connected', '关连人士问卷', 'Connected Persons Questionnaire', 'issuer', 1, 'person', 'individual_questionnaire_cn'),
    individual_competing: rule('individual_competing', '同业竞争问卷', 'Competing Business Questionnaire', 'issuer', 1, 'person', 'individual_questionnaire_cn'),
    jcs_litigation: rule('jcs_litigation', '背景及诉讼查册确认函', 'Confirmations regarding background and litigation search results', 'sponsor', 1, 'person', 'individual_zlhk', '', '诉讼调查结果确认函'),
    jcs_general: rule('jcs_general', '个人通用签字页', 'General Purpose Signing Pages Individual', 'issuer', 5, 'person', 'individual_general_variants'),
    former_ddq: rule('former_ddq', '离任董事尽调问卷签字页', 'Former director due diligence questionnaire signature page', 'sponsor', 2, 'person', 'former_director_ddq'),
    former_litigation: rule('former_litigation', '背景及诉讼查册确认函', 'Confirmations regarding background and litigation search results', 'sponsor', 2, 'person', 'individual_zlhk_no_title', '', '诉讼调查结果确认函'),
    cs_b2b: rule('cs_b2b', '控股股东之背对背确认函', "CS's A1 back-to-back confirmations", 'sponsor', 2, 'entity', 'corporate_zlhk'),
    cs_litigation: rule('cs_litigation', '背景及诉讼查册确认函', 'Confirmations regarding background and litigation search results', 'sponsor', 2, 'entity', 'corporate_zlhk', '', '诉讼调查结果确认函'),
    cs_general: rule('cs_general', '公司通用签字页', 'General Purpose Signing Pages Company', 'issuer', 3, 'entity', 'corporate_general_variants_one_each'),
    cs_connected: rule('cs_connected', '关连人士问卷', 'Connected Persons Questionnaire', 'issuer', 1, 'entity', 'corporate_questionnaire_cn'),
    cs_competing: rule('cs_competing', '同业竞争问卷', 'Competing Business Questionnaire', 'issuer', 1, 'entity', 'corporate_questionnaire_cn'),
    senior_training_confirmation_optional: rule('senior_training_confirmation_optional', '高级管理人员培训确认函', 'Senior management training confirmation', 'issuer', 1, 'person', 'senior_training_confirmation_cn'),
  };

  const ROLE_DOCS = {
    issuer_representative: ['m103','working_capital','company_b2b','company_litigation','csrc_indemnity','company_general','prospectus_cover'],
    executive_director: ['training_attendance','director_training_confirmation','training_test','director_ddq','ed_b2b','individual_litigation','individual_general','individual_connected','individual_competing'],
    non_executive_director: ['training_attendance','director_training_confirmation','training_test','director_ddq','ned_b2b','individual_litigation','individual_general','individual_connected','individual_competing'],
    independent_non_executive_director: ['training_attendance','director_training_confirmation','training_test','director_ddq','ined_b2b','individual_litigation','individual_connected','individual_general'],
    senior_management: ['senior_ddq','senior_b2b','individual_litigation','individual_connected','individual_general'],
    joint_company_secretary: ['jcs_litigation','jcs_general'],
    controlling_shareholder_representative: ['cs_b2b','cs_litigation','cs_general','cs_connected','cs_competing'],
    former_director: ['former_ddq','former_litigation'],
  };
  const DIRECTOR_ROLES = new Set(['executive_director','non_executive_director','independent_non_executive_director']);
  const ROLE_LABEL_CN = {
    issuer_representative:'作为发行人代表', executive_director:'作为执行董事', non_executive_director:'作为非执行董事',
    independent_non_executive_director:'作为独立非执行董事', senior_management:'作为高级管理人员',
    joint_company_secretary:'作为联席公司秘书', controlling_shareholder_representative:'作为控股股东代表', former_director:'作为离任董事',
  };
  const FILENAME_LABELS = {
    working_capital:'Company working capital confirmation', company_b2b:'Company A1 back-to-back confirmation',
    company_litigation:'Background and litigation confirmation', csrc_indemnity:'CSRC indemnity letter', company_general:'General signing pages',
    prospectus_cover:'Prospectus cover confirmation', training_attendance:'DSM training attendance form', director_training_confirmation:'董事培训确认函',
    senior_training_confirmation_optional:'高级管理人员培训确认函', training_test:'DSM training test signature page', director_ddq:'Director DDQ signature page',
    director_senior_ddq:'Director and senior management DDQ signature page', senior_ddq:'Senior management DDQ signature page',
    ed_b2b:'Executive director A1 back-to-back confirmation', ned_b2b:'Non-executive director A1 back-to-back confirmation',
    ined_b2b:'Independent non-executive director A1 back-to-back confirmation', senior_b2b:'Senior management A1 back-to-back confirmation',
    individual_litigation:'Background and litigation confirmation', individual_general:'General signing pages', individual_connected:'关连人士问卷',
    individual_competing:'同业竞争问卷', jcs_litigation:'Background and litigation confirmation', jcs_general:'General signing pages - Joint Company Secretary',
    former_ddq:'Former director DDQ signature page', former_litigation:'Background and litigation confirmation',
    cs_b2b:'Controlling shareholder A1 back-to-back confirmation', cs_litigation:'Background and litigation confirmation', cs_general:'General signing pages',
    cs_connected:'关连人士问卷', cs_competing:'同业竞争问卷',
  };

  function rule(key, nameCn, nameEn, side, copies, scope, family, noteCn='', footerLabelCn='') {
    return {key, name_cn:nameCn, name_en:nameEn, responsible_side:side, copies, scope, template_family:family, note_cn:noteCn, footer_label_cn:footerLabelCn};
  }
  function deps() {
    if (!root.docx || !root.JSZip) throw new Error('Word 生成组件未能载入，请检查网络后刷新页面。');
    return root.docx;
  }
  function safeFilename(value, limit=150) {
    const cleaned=String(value||'').replace(/[\\/:*?"<>|]+/g,'_').trim().replace(/\.+$/,'');
    return (cleaned||'document').slice(0,limit);
  }
  function pad(value){return String(value).padStart(2,'0');}
  function dateParts(date=new Date()){
    return {ymd:`${date.getFullYear()}${pad(date.getMonth()+1)}${pad(date.getDate())}`,md:`${pad(date.getMonth()+1)}${pad(date.getDate())}`};
  }
  function alpha(index){let out='',n=index;while(true){out=String.fromCharCode(65+n%26)+out;n=Math.floor(n/26)-1;if(n<0)return out;}}
  function nameLabel(value){return [value?.name_en,value?.name_cn].filter(Boolean).join(' ').trim();}
  function run(value, bold=false, opts={}){
    const d=deps();
    return new d.TextRun({text:String(value??''),bold,size:opts.size||22,color:opts.color,break:opts.break,font:{ascii:opts.font||EN_FONT,hAnsi:opts.font||EN_FONT,eastAsia:CN_FONT,cs:opts.font||EN_FONT}});
  }
  function para(parts='', opts={}){
    const d=deps();
    const values=Array.isArray(parts)?parts:[parts];
    const children=values.flatMap(part=>{
      const detail=typeof part==='object'&&part!==null&&'text' in part?part:{text:part};
      return String(detail.text??'').split('\n').map((line,index)=>run(line,detail.bold??!!opts.bold,{...opts,...detail,break:index?1:undefined}));
    });
    return new d.Paragraph({children,alignment:opts.alignment||d.AlignmentType.LEFT,spacing:{after:opts.after??80,line:opts.line||240},keepNext:!!opts.keepNext,pageBreakBefore:!!opts.pageBreakBefore});
  }
  function pageBreak(){const d=deps();return new d.Paragraph({children:[new d.PageBreak()]});}
  function signatureLine(){return para('______________________________________',{after:100});}
  function footer(label){
    const d=deps();
    return new d.Footer({children:[para(`〔签字页（${label||'签署文件'}）〕`,{alignment:d.AlignmentType.CENTER,size:18,after:0})]});
  }
  function documentFrom(children, footerLabel='', opts={}){
    const d=deps();
    const mm=d.convertMillimetersToTwip;
    const landscape=!!opts.landscape;
    return new d.Document({
      creator:'',lastModifiedBy:'',title:'',subject:'',
      styles:{default:{document:{run:{font:{ascii:EN_FONT,hAnsi:EN_FONT,eastAsia:CN_FONT,cs:EN_FONT},size:22},paragraph:{spacing:{after:80,line:240}}}}},
      sections:[{properties:{page:{size:{width:mm(210),height:mm(297),orientation:landscape?d.PageOrientation.LANDSCAPE:d.PageOrientation.PORTRAIT},margin:{top:mm(opts.margin??22),bottom:mm(opts.margin??22),left:mm(opts.marginX??24),right:mm(opts.marginX??24),footer:mm(8)}}},footers:footerLabel?{default:footer(footerLabel)}:undefined,children}],
    });
  }
  function repeatPages(count, builder){const children=[];for(let i=0;i<count;i++){if(i)children.push(pageBreak());children.push(...builder(i));}return children;}
  function gridBorders(color='808080'){
    const d=deps(); const edge={style:d.BorderStyle.SINGLE,size:4,color};
    return {top:edge,bottom:edge,left:edge,right:edge,insideHorizontal:edge,insideVertical:edge};
  }
  function cell(children, opts={}){
    const d=deps();
    const content=(Array.isArray(children)?children:[children]).map(value=>value instanceof d.Paragraph?value:para(value,{alignment:opts.alignment||d.AlignmentType.LEFT,size:opts.size||18,after:0}));
    return new d.TableCell({children:content,verticalAlign:d.VerticalAlign.CENTER,columnSpan:opts.columnSpan,width:opts.width?{size:opts.width,type:d.WidthType.DXA}:undefined,shading:opts.fill?{fill:opts.fill,type:d.ShadingType.CLEAR,color:'auto'}:undefined,margins:{top:80,bottom:80,left:90,right:90}});
  }
  function table(rows, widths){
    const d=deps();
    return new d.Table({rows,width:{size:widths.reduce((a,b)=>a+b,0),type:d.WidthType.DXA},columnWidths:widths,layout:d.TableLayoutType.FIXED,borders:gridBorders()});
  }
  async function documentBlob(document){return deps().Packer.toBlob(document);}
  function saveBlob(blob, filename){
    const anchor=document.createElement('a'); const url=URL.createObjectURL(blob); anchor.href=url;anchor.download=filename;document.body.append(anchor);anchor.click();anchor.remove();setTimeout(()=>URL.revokeObjectURL(url),1500);
  }

  function mergeTitles(values, separator){
    const merged=[];
    values.map(value=>String(value||'').trim().replace(/\s+/g,' ')).filter(Boolean).forEach(value=>{
      const lower=value.toLowerCase(); let handled=false;
      for(let i=0;i<merged.length;i++){
        const existing=merged[i].toLowerCase();
        if(lower===existing||existing.includes(lower)){handled=true;break;}
        if(lower.includes(existing)){merged[i]=value;handled=true;break;}
      }
      if(!handled)merged.push(value);
    });
    return merged.join(separator);
  }
  function personTitles(person, capacity){
    if(capacity.role==='controlling_shareholder_representative')return [capacity.title_en_override||person.title_en||'',capacity.title_cn_override||person.title_cn||''];
    const issuerCaps=(person.capacities||[]).filter(item=>item.role!=='controlling_shareholder_representative');
    return [mergeTitles([person.title_en,...issuerCaps.map(item=>item.title_en_override)],'; '),mergeTitles([person.title_cn,...issuerCaps.map(item=>item.title_cn_override)],'；')];
  }
  function isDirector(person){return (person.capacities||[]).some(capacity=>DIRECTOR_ROLES.has(capacity.role));}
  function isSenior(person){return (person.capacities||[]).some(capacity=>capacity.role==='senior_management');}
  function effectiveCapacities(person){const director=isDirector(person);return (person.capacities||[]).map((capacity,index)=>({capacity,index})).filter(item=>!(director&&item.capacity.role==='senior_management'));}
  function docsForCapacity(project, person, capacity){
    if(capacity.role==='senior_management'&&isDirector(person))return [];
    let keys=[...(ROLE_DOCS[capacity.role]||[])];
    if(DIRECTOR_ROLES.has(capacity.role)&&isSenior(person))keys=keys.map(key=>key==='director_ddq'?'director_senior_ddq':key);
    if(capacity.role==='senior_management'&&project.options?.include_senior_management_training){
      keys=['training_attendance','training_test',...keys];
      if(project.options?.include_optional_senior_management_training_confirmation)keys.splice(1,0,'senior_training_confirmation_optional');
    }
    return keys.map(key=>A1_RULES[key]);
  }
  function a1Items(project){
    const entityMap=new Map((project.entities||[]).map(entity=>[entity.id,entity])); const items=[];
    (project.people||[]).forEach((person,personIndex)=>{
      let itemNumber=0;
      effectiveCapacities(person).forEach(({capacity,index:capacityIndex})=>{
        let entity=null;
        if(capacity.role==='issuer_representative')entity=entityMap.get(project.issuer_entity_id)||null;
        if(capacity.role==='controlling_shareholder_representative')entity=entityMap.get(capacity.represented_entity_id)||null;
        docsForCapacity(project,person,capacity).forEach((document,documentIndex)=>{
          itemNumber+=1;items.push({personIndex,capacityIndex,documentIndex,personLabel:alpha(personIndex),itemNumber,reference:`${alpha(personIndex)}${itemNumber}`,person,capacity,entity,document});
        });
      });
    });
    return items;
  }
  function counselAbbr(project,side){const c=side==='issuer'?project.issuer_counsel:project.sponsor_counsel;return c?.abbreviation||(side==='issuer'?'Issuer Counsel':'Sponsor Counsel');}
  function displayPersonName(person){return `${person.salutation?`${person.salutation} `:''}${person.name_en||''}${person.name_cn?` (${person.name_cn})`:''}`.trim();}
  function a1PreviewRows(project){return a1Items(project).map(item=>({checklist_ref:item.reference,person_name_en:item.person.name_en||'',person_name_cn:item.person.name_cn||'',role:item.capacity.role,entity_name_en:item.entity?.name_en||'',entity_name_cn:item.entity?.name_cn||'',document_name_cn:item.document.name_cn,document_name_en:item.document.name_en,responsible_side:item.document.responsible_side,copies:item.document.copies,scope:item.document.scope,note_cn:item.document.note_cn||''}));}

  function corporatePage(entity,person,capacity,variant='bi'){
    const [titleEn,titleCn]=personTitles(person,capacity); const children=[];
    if(variant!=='cn'){children.push(para('For and on behalf of'),para([{text:entity?.name_en||'',bold:true}]));}
    if(variant!=='en'){children.push(para('代表'),para([{text:entity?.name_cn||entity?.name_en||'',bold:true}]));}
    children.push(para('',{after:240}),signatureLine());
    if(variant!=='cn')children.push(para([{text:'Name: '},{text:person.name_en||'',bold:true},...(variant==='en'&&person.name_cn?[{text:' ('},{text:person.name_cn,bold:true},{text:')'}]:[])]));
    if(variant!=='en')children.push(para([{text:'姓名：'},{text:person.name_cn||'',bold:true}]));
    if(variant!=='cn'&&titleEn)children.push(para([{text:'Title: '},{text:titleEn,bold:true}]));
    if(variant!=='en'&&titleCn)children.push(para([{text:'职位：'},{text:titleCn,bold:true}]));
    return children;
  }
  function individualPage(person,capacity,variant='bi',withTitle=true){
    const [titleEn,titleCn]=personTitles(person,capacity);const children=[signatureLine()];
    if(variant!=='cn')children.push(para([{text:'Name: '},{text:person.name_en||'',bold:true},...(variant==='en'&&person.name_cn?[{text:' ('},{text:person.name_cn,bold:true},{text:')'}]:[])]));
    if(variant!=='en')children.push(para([{text:'姓名：'},{text:person.name_cn||'',bold:true}]));
    if(withTitle&&variant!=='cn'&&titleEn)children.push(para([{text:'Title: '},{text:titleEn,bold:true}]));
    if(withTitle&&variant!=='en'&&titleCn)children.push(para([{text:'职位：'},{text:titleCn,bold:true}]));
    return children;
  }
  function a1SigningDocument(project,item){
    const {document:rule,person,capacity}=item;if(rule.scope==='checklist_only')return null;
    const entity=item.entity||{};let children=[];
    if(rule.template_family==='corporate_general_variants'||rule.template_family==='corporate_general_variants_one_each'||rule.template_family==='corporate_general'){
      const variants=rule.copies===6?['en','en','cn','cn','bi','bi']:Array.from({length:rule.copies},(_,i)=>['en','cn','bi'][i%3]);children=repeatPages(variants.length,i=>corporatePage(entity,person,capacity,variants[i]));
    }else if(rule.template_family==='individual_general_variants'){
      const variants=[['en',true],['cn',true],['bi',true],['en',false],['cn',false]];children=repeatPages(rule.copies,i=>individualPage(person,capacity,...variants[i%variants.length]));
    }else if(rule.template_family==='corporate_zlhk')children=repeatPages(rule.copies,()=>corporatePage(entity,person,capacity,'bi'));
    else if(rule.template_family==='individual_zlhk')children=repeatPages(rule.copies,()=>individualPage(person,capacity,'bi',true));
    else if(rule.template_family==='individual_zlhk_no_title')children=repeatPages(rule.copies,()=>individualPage(person,capacity,'bi',false));
    else if(rule.template_family==='individual_questionnaire_cn')children=repeatPages(rule.copies,()=>[para([{text:'姓名：'},{text:person.name_cn||'',bold:true}])]);
    else if(rule.template_family==='corporate_questionnaire_cn')children=repeatPages(rule.copies,()=>[para('代表'),para([{text:entity.name_cn||'',bold:true}]),...individualPage(person,capacity,'cn',true)]);
    else if(rule.template_family==='corporate_cover_cn')children=[para('为及代表'),para([{text:entity.name_cn||'',bold:true}]),para('',{after:220}),...individualPage(person,capacity,'cn',true)];
    else if(rule.template_family==='training_test_bilingual')children=repeatPages(rule.copies,()=>individualPage(person,capacity,'bi',true));
    else if(rule.template_family==='director_training_confirmation_cn'||rule.template_family==='senior_training_confirmation_cn'){
      const issuer=(project.entities||[]).find(e=>e.id===project.issuer_entity_id)||{};const director=rule.template_family==='director_training_confirmation_cn';
      const roleCn=director?({executive_director:'执行董事',non_executive_director:'非执行董事',independent_non_executive_director:'独立非执行董事'}[capacity.role]||'董事'):'高级管理人员';
      children=[para(director?'董事确认函':'高级管理人员培训确认函',{alignment:deps().AlignmentType.CENTER,bold:true,size:28,after:180}),para([{text:'本人为 '},{text:issuer.name_en||'',bold:true},{text:'（'},{text:issuer.name_cn||'',bold:true},{text:`）之${roleCn}，本人谨此确认，已接受有关香港上市规则及上市发行人持续合规要求的培训。`}],{after:180}),para('本人特此确认已知晓并明白培训中所说明的相关要求。',{after:300}),para('签署：____________________________',{after:160}),para([{text:'姓名：'},{text:person.name_cn||'',bold:true}],{after:160}),para('日期：')];
    }else if(rule.template_family==='ddq_current'||rule.template_family==='former_director_ddq'){
      const former=rule.template_family==='former_director_ddq';const roleCn={executive_director:'执行董事',non_executive_director:'非执行董事',independent_non_executive_director:'独立非执行董事',senior_management:'高级管理人员',former_director:'离任董事'}[capacity.role]||'相关人员';
      children=repeatPages(rule.copies,()=>former?individualPage(person,capacity,'bi',false):[para(project.project_name,{alignment:deps().AlignmentType.CENTER,bold:true}),para(`尽职调查问卷  ${roleCn}`,{alignment:deps().AlignmentType.CENTER,bold:true,after:180}),para('确认书',{alignment:deps().AlignmentType.CENTER,bold:true,after:160}),para(`本人是拟上市公司之${roleCn}，在此确认就本问卷所提供的回答是真实并完整的。本人了解并同意保荐人将会依赖本人在本问卷提供的答案及日后提供的额外信息，并在本人发现已提供的答案有任何变更时尽快作出书面通知。`,{after:260}),para([{text:'姓名（中英文正楷）：'},{text:person.name_cn||'',bold:true},{text:' '},{text:person.name_en||'',bold:true}],{after:160}),para('签名：____________________________',{after:160}),para('日期：')]);
    }else if(rule.template_family==='training_attendance')children=trainingAttendanceChildren(project);
    if(!children.length)return null;
    return documentFrom(children,rule.footer_label_cn||rule.name_cn);
  }
  function trainingAttendanceChildren(project){
    const d=deps();const issuer=(project.entities||[]).find(e=>e.id===project.issuer_entity_id)||{};const directors=(project.people||[]).filter(isDirector);const senior=project.options?.include_senior_management_training?(project.people||[]).filter(p=>isSenior(p)&&!isDirector(p)):[];
    const children=[para([{text:issuer.name_en||'',bold:true}],{alignment:d.AlignmentType.CENTER,size:24}),para([{text:issuer.name_cn||'',bold:true}],{alignment:d.AlignmentType.CENTER,size:24}),para('Attendance Sheet for Directors and Senior Management Training on Rules Governing the Listing of Securities on The Stock Exchange of Hong Kong Limited',{alignment:d.AlignmentType.CENTER,bold:true}),para('香港上市规则董事及高级管理人员培训签到表',{alignment:d.AlignmentType.CENTER,bold:true,after:180})];
    const addGroup=(en,cn,people)=>{children.push(para(`${en} ${cn}`,{bold:true}));const widths=[5200,4200];const rows=[new d.TableRow({tableHeader:true,cantSplit:true,children:[cell(para('Name／姓名',{alignment:d.AlignmentType.CENTER,bold:true,after:0}),{width:widths[0],fill:DARK_BLUE}),cell(para('Signature／签名',{alignment:d.AlignmentType.CENTER,bold:true,after:0}),{width:widths[1],fill:DARK_BLUE})]})];people.forEach(p=>rows.push(new d.TableRow({cantSplit:true,children:[cell(para([{text:nameLabel(p),bold:true}],{after:0}),{width:widths[0]}),cell('',{width:widths[1]})]})));children.push(table(rows,widths),para('',{after:120}));};
    addGroup('Directors','董事',directors);if(senior.length)addGroup('Senior Management','高级管理人员',senior);return children;
  }
  function a1Checklist(project){
    const d=deps();const children=[];if(project.project_name)children.push(para(project.project_name,{alignment:d.AlignmentType.CENTER,bold:true,size:28}));children.push(para(project.options?.checklist_title_en||'Signing Master Checklist for A1 Submission',{alignment:d.AlignmentType.CENTER,bold:true,size:24}),para(project.options?.checklist_title_cn||'提交 A1 申请签字控制表',{alignment:d.AlignmentType.CENTER,bold:true,size:24,after:200}));
    const all=a1Items(project);(project.people||[]).forEach((person,personIndex)=>{
      const items=all.filter(item=>item.personIndex===personIndex);const label=items[0]?.personLabel||alpha(personIndex);const widths=[700,5500,1500,1600];
      const titleEn=mergeTitles([person.title_en,...(person.capacities||[]).filter(c=>c.role!=='controlling_shareholder_representative').map(c=>c.title_en_override)],'; ');const titleCn=mergeTitles([person.title_cn,...(person.capacities||[]).filter(c=>c.role!=='controlling_shareholder_representative').map(c=>c.title_cn_override)],'；');
      const headerText=[displayPersonName(person),titleEn,titleCn].filter(Boolean).join('\n');
      const header=new d.TableRow({tableHeader:true,cantSplit:true,children:[cell(para(`${label}.`,{alignment:d.AlignmentType.CENTER,bold:true,color:'FFFFFF',after:0}),{width:widths[0],fill:DARK_BLUE}),cell(headerText.split('\n').map(x=>para([{text:x,bold:true}],{color:'FFFFFF',after:0})),{width:widths[1],fill:DARK_BLUE}),cell(para('负责方\nResponsible Party',{alignment:d.AlignmentType.CENTER,bold:true,color:'FFFFFF',after:0}),{width:widths[2],fill:DARK_BLUE}),cell(para('需签署的数量\nNo. of Copies',{alignment:d.AlignmentType.CENTER,bold:true,color:'FFFFFF',after:0}),{width:widths[3],fill:DARK_BLUE})]});
      const rows=[header];effectiveCapacities(person).forEach(({capacity,index})=>{
        const capItems=items.filter(item=>item.capacityIndex===index);if(!capItems.length)return;let role=ROLE_LABEL_CN[capacity.role]||capacity.role;if(capItems[0].entity)role+=`，代表 ${nameLabel(capItems[0].entity)}`;
        rows.push(new d.TableRow({cantSplit:true,children:[cell(para([{text:role,bold:true}],{after:0}),{columnSpan:4,fill:LIGHT_BLUE})]}));
        capItems.forEach(item=>{let copies=String(item.document.copies);if(item.document.key==='company_general')copies+='\n(中、英、中英文各 x2)';else if(item.document.key==='cs_general')copies+='\n(中、英、中英文各 x1)';else if(['individual_general','jcs_general'].includes(item.document.key))copies+='\n(含／不含职位共五页)';else if(item.document.scope==='checklist_only')copies+='\n(电子系统生成)';rows.push(new d.TableRow({cantSplit:true,children:[cell(para(`${item.itemNumber}.`,{alignment:d.AlignmentType.CENTER,after:0}),{width:widths[0]}),cell([para(item.document.name_cn,{after:0}),para(`(${item.document.name_en})`,{after:0})],{width:widths[1]}),cell(para(counselAbbr(project,item.document.responsible_side),{alignment:d.AlignmentType.CENTER,after:0}),{width:widths[2]}),cell(copies.split('\n').map(x=>para(x,{alignment:d.AlignmentType.CENTER,after:0})),{width:widths[3]})]}));});
      });children.push(table(rows,widths),para('',{after:100}));
    });return documentFrom(children,'',{margin:16,marginX:16});
  }
  function a1ChecklistFilename(project,date=new Date()){return `${safeFilename(`${project.project_name} - A1 Signing Master Checklist (${dateParts(date).ymd})`,120)}.docx`;}
  function a1PackRoot(project,side,date=new Date()){const label=side==='all'?'ALL':counselAbbr(project,side);return safeFilename(`${project.project_name} - A1 signing pages - ${label} ${dateParts(date).md}`);}
  function a1ItemFilename(project,item){const label=FILENAME_LABELS[item.document.key]||item.document.name_en;let subject=item.document.scope==='project'?project.project_name:item.document.scope==='entity'&&item.entity?nameLabel(item.entity):nameLabel(item.person);let stem=item.document.key==='training_attendance'?`${subject} - ${label}`:`${label}${subject?` - ${subject}`:''}`;if(item.document.key==='cs_general')stem+=' (CS)';return `${item.reference}. ${safeFilename(stem,120)}.docx`;}
  async function a1PackBlob(project,side='all'){
    deps();const zip=new root.JSZip();const date=new Date();const rootName=a1PackRoot(project,side,date);zip.file(`${rootName}/${a1ChecklistFilename(project,date)}`,await (await documentBlob(a1Checklist(project))).arrayBuffer());
    for(const item of a1Items(project)){if(item.document.scope==='checklist_only'||(side!=='all'&&item.document.responsible_side!==side))continue;const doc=a1SigningDocument(project,item);if(!doc)continue;const folder=safeFilename(`${item.personLabel}. ${displayPersonName(item.person)}`);zip.file(`${rootName}/${folder}/${a1ItemFilename(project,item)}`,await (await documentBlob(doc)).arrayBuffer());}
    return zip.generateAsync({type:'blob',compression:'DEFLATE',compressionOptions:{level:6}});
  }

  function longSubjectMatches(document,subject){
    const roles=new Set(subject.roles||[]);const scope=document.scope;
    if(scope==='selected')return (document.selected_subject_ids||[]).includes(subject.id);if(scope==='issuer')return roles.has('issuer');if(scope==='directors')return ['executive_director','non_executive_director','independent_non_executive_director'].some(r=>roles.has(r));if(scope==='executive_directors')return roles.has('executive_director');if(scope==='non_executive_directors')return roles.has('non_executive_director');if(scope==='independent_non_executive_directors')return roles.has('independent_non_executive_director');if(['chief_executive_officer','chief_financial_officer','senior_management'].includes(scope))return roles.has(scope);if(scope==='company_secretaries')return roles.has('company_secretary');if(scope==='controlling_shareholders')return roles.has('controlling_shareholder');if(scope==='all_individuals')return subject.subject_type==='individual';return false;
  }
  function longItems(project,enabledOnly=true){const items=[];(project.documents||[]).forEach((document,index)=>{if(enabledOnly&&document.enabled===false)return;const reference=String(document.number||index+1).trim();(project.subjects||[]).forEach(subject=>{if(longSubjectMatches(document,subject))items.push({document,subject,reference});});});return items;}
  function partyDisplay(project,party){const i=project.intermediaries||{};return {issuer_counsel:i.issuer_counsel_abbreviation||i.issuer_counsel,sponsor_counsel:i.sponsor_counsel_abbreviation||i.sponsor_counsel,auditor:i.auditor,overseas_counsel:i.overseas_counsel,share_registrar:i.share_registrar,receiving_bank:i.receiving_bank,company:'公司',other:i.other}[party]||({issuer_counsel:'公司律师',sponsor_counsel:'保荐人律师',auditor:'审计师',overseas_counsel:'公司境外律师',share_registrar:'股份登记处',receiving_bank:'收款银行',other:'其他'}[party]||party);}
  function longPreviewRows(project){return longItems(project).map(item=>({reference:item.reference,section:item.document.section,document_id:item.document.id,document_name_cn:item.document.name_cn,document_name_en:item.document.name_en,subject_id:item.subject.id,subject_name:nameLabel(item.subject),copies:item.document.copies,responsible_party:item.document.responsible_party,responsible_party_display:partyDisplay(project,item.document.responsible_party),scope:item.document.scope,generate_document:item.document.generate_document,note:item.document.note||''}));}
  function subjectNameLines(subject){return [subject.name_en?para([{text:subject.name_en,bold:true}]):null,subject.name_cn?para([{text:subject.name_cn,bold:true}]):null].filter(Boolean);}
  function signerName(subject){return {name_en:subject.signer_name_en||(subject.subject_type==='individual'?subject.name_en:''),name_cn:subject.signer_name_cn||(subject.subject_type==='individual'?subject.name_cn:'')};}
  function longSignatureBlock(subject,corporate=subject.subject_type==='corporate'){
    const signer=signerName(subject);const children=[];if(corporate){children.push(para('For and on behalf of'),...subjectNameLines(subject),para('',{after:140}));}children.push(signatureLine());if(signer.name_en)children.push(para([{text:'Name: '},{text:signer.name_en,bold:true}]));if(signer.name_cn)children.push(para([{text:'姓名：'},{text:signer.name_cn,bold:true}]));if(subject.title_en)children.push(para([{text:'Title: '},{text:subject.title_en,bold:true}]));if(subject.title_cn)children.push(para([{text:'职位：'},{text:subject.title_cn,bold:true}]));return children;
  }
  function longPage(document,subject){
    const family=document.template_family;
    if(family==='corporate_hkua')return [para('IN WITNESS WHEREOF this signature page has been executed on the date stated in the agreement.',{after:260}),...longSignatureBlock(subject),para('in the presence of:',{after:180}),signatureLine(),para('Witness name:')];
    if(family==='corporate_iua')return [para('Very truly yours,',{after:220}),...longSignatureBlock(subject)];
    if(family==='profit_board')return [para('Approved on behalf of the Board of Directors of'),...subjectNameLines(subject),para('',{after:140}),signatureLine(),...longSignatureBlock(subject,false).slice(1)];
    if(family==='pricing_acceptance')return [para('CONFIRMED AND ACCEPTED',{bold:true}),para('As of __________________________',{after:260}),...longSignatureBlock(subject)];
    if(family==='specimen_signatures'){
      const d=deps();const signer=signerName(subject);const widths=[3000,3000,3400];const rows=[new d.TableRow({tableHeader:true,cantSplit:true,children:['Name','Title','Specimen signature'].map((x,i)=>cell(para(x,{alignment:d.AlignmentType.CENTER,bold:true,after:0}),{width:widths[i]}))}),new d.TableRow({cantSplit:true,children:[cell(para([{text:nameLabel(signer),bold:true}],{alignment:d.AlignmentType.CENTER,after:0}),{width:widths[0]}),cell(para([{text:[subject.title_en,subject.title_cn].filter(Boolean).join(' / '),bold:true}],{alignment:d.AlignmentType.CENTER,after:0}),{width:widths[1]}),cell('',{width:widths[2]})]})];return [para('SCHEDULE 1: SPECIMEN SIGNATURES',{alignment:d.AlignmentType.CENTER,bold:true,size:24,after:260}),para([{text:nameLabel(subject),bold:true}],{alignment:d.AlignmentType.CENTER,after:240}),table(rows,widths)];
    }
    if(family==='individual_witness')return [para('Signed by'),...subjectNameLines(subject),...longSignatureBlock(subject,false),para('in the presence of:',{after:220}),signatureLine(),para('Witness name:')];
    if(family==='certificate')return [para('IN WITNESS whereof the undersigned has executed this certificate.',{after:260}),para('Dated: __________________________',{after:260}),...longSignatureBlock(subject,false)];
    return longSignatureBlock(subject,family==='corporate_general'||subject.subject_type==='corporate');
  }
  function longSigningDocument(document,subject){if(document.enabled===false||!document.generate_document||document.template_family==='none')return null;return documentFrom(repeatPages(document.copies,()=>longPage(document,subject)),document.name_cn||document.name_en||document.purpose);}
  function longChecklist(project){
    const d=deps();const children=[para(project.project_name,{alignment:d.AlignmentType.CENTER,bold:true,size:28}),para('长董事会签署文件清单',{alignment:d.AlignmentType.CENTER,bold:true,size:26}),para('Long Board Signature Page Checklist',{alignment:d.AlignmentType.CENTER,bold:true,size:22,after:200})];const widths=[700,3100,2100,900,2500,1700,2600];const headers=['序号','文件名','适用主体／签署人','份数','文件用途','负责方','备注'];const rows=[new d.TableRow({tableHeader:true,cantSplit:true,children:headers.map((h,i)=>cell(para(h,{alignment:d.AlignmentType.CENTER,bold:true,color:'FFFFFF',size:18,after:0}),{width:widths[i],fill:DARK_BLUE}))})];let lastSection=null;const items=longItems(project);(project.documents||[]).filter(x=>x.enabled!==false).forEach((document,index)=>{if(document.section!==lastSection){rows.push(new d.TableRow({cantSplit:true,children:[cell(para([{text:document.section,bold:true}],{color:'FFFFFF',size:18,after:0}),{columnSpan:7,fill:BURGUNDY})]}));lastSection=document.section;}const names=items.filter(x=>x.document.id===document.id).map(x=>nameLabel(x.subject));const subjectText=names.length?names:[`（未录入适用主体）`];const note=[document.note,!document.generate_document?'仅列入 Checklist，不生成 Word。':''].filter(Boolean).join(' ');const values=[String(document.number||index+1),[document.name_cn,document.name_en].filter(Boolean),subjectText,String(document.copies),document.purpose||document.name_cn||document.name_en,partyDisplay(project,document.responsible_party),note];rows.push(new d.TableRow({cantSplit:true,children:values.map((value,i)=>cell((Array.isArray(value)?value:[value]).map(x=>para(i===2?[{text:x,bold:true}]:x,{alignment:[0,3,5].includes(i)?d.AlignmentType.CENTER:d.AlignmentType.LEFT,size:17,after:0})),{width:widths[i],fill:i===5?PARTY_FILLS[document.responsible_party]:undefined}))}));});children.push(table(rows,widths));return documentFrom(children,'',{landscape:true,margin:12.7,marginX:12.7});
  }
  function longChecklistFilename(project,date=new Date()){return `${safeFilename(`${project.project_name} - Long Board Signature Page Checklist (${dateParts(date).ymd})`)}.docx`;}
  function longPackRoot(project,date=new Date()){return safeFilename(`${project.project_name} - Long Board signing pages - ${dateParts(date).md}`);}
  function longSubjectFolder(subject,indexMap){const roles=new Set(subject.roles||[]);if(roles.has('issuer'))return 'A. 公司';const section=roles.has('controlling_shareholder')?'C. 控股股东':'B. 董事、高管及公司秘书';return `${section}/${alpha(indexMap.get(subject.id)||0)}. ${safeFilename(nameLabel(subject))}`;}
  function longItemFilename(project,item){const label=item.document.name_en||item.document.name_cn||'Signing page';return `${safeFilename(`${item.reference}. ${project.project_name} - ${label} - ${nameLabel(item.subject)} (${item.document.copies}份)`,150)}.docx`;}
  async function longPackBlob(project){deps();const zip=new root.JSZip();const date=new Date();const rootName=longPackRoot(project,date);zip.file(`${rootName}/${longChecklistFilename(project,date)}`,await (await documentBlob(longChecklist(project))).arrayBuffer());const items=longItems(project).filter(item=>item.document.generate_document&&item.document.template_family!=='none');const ids=[];items.forEach(item=>{if(!(item.subject.roles||[]).includes('issuer')&&!ids.includes(item.subject.id))ids.push(item.subject.id);});const indexMap=new Map(ids.map((id,index)=>[id,index]));for(const item of items){const doc=longSigningDocument(item.document,item.subject);if(doc)zip.file(`${rootName}/${longSubjectFolder(item.subject,indexMap)}/${longItemFilename(project,item)}`,await (await documentBlob(doc)).arrayBuffer());}return zip.generateAsync({type:'blob',compression:'DEFLATE',compressionOptions:{level:6}});}

  root.BrowserDocgen = Object.freeze({
    A1_RULES, a1Items, a1PreviewRows, a1Checklist, a1SigningDocument, a1ChecklistFilename, a1PackRoot, a1PackBlob,
    longItems, longPreviewRows, longChecklist, longSigningDocument, longChecklistFilename, longPackRoot, longPackBlob,
    documentBlob, saveBlob, safeFilename, nameLabel, partyDisplay,
  });
})(typeof window !== 'undefined' ? window : global);
