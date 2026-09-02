const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

global.docx = require('docx');
global.JSZip = require('jszip');
global.window = global;
require('../docs/longboard-catalogue.js');
require('../docs/browser-docgen.js');

const outputDir = process.argv[2] || '/private/tmp/a1-browser-generation-smoke';
fs.mkdirSync(outputDir, { recursive: true });

const a1Project = {
  project_name: 'Project Browser QA',
  issuer_entity_id: 'issuer',
  issuer_counsel: { name: 'Jingtian & Gongcheng LLP', abbreviation: 'JTHK' },
  sponsor_counsel: { name: 'Sponsor Counsel', abbreviation: 'SCH' },
  represented_side: 'issuer',
  entities: [
    { id: 'issuer', name_en: 'Browser Holdings Limited', name_cn: '浏览器控股有限公司', entity_type: 'issuer' },
    { id: 'cs', name_en: 'Browser Parent Limited', name_cn: '浏览器母公司', entity_type: 'controlling_shareholder' },
  ],
  people: [
    {
      id: 'alex', salutation: 'Mr.', name_en: 'Alex Chan', name_cn: '陈安', current_status: 'current',
      title_en: 'Executive Director; Chief Executive Officer (CEO); Chief Financial Officer (CFO)',
      title_cn: '执行董事；首席执行官；首席财务官',
      capacities: [
        { role: 'issuer_representative', represented_entity_id: null, title_en_override: null, title_cn_override: null },
        { role: 'executive_director', represented_entity_id: null, title_en_override: null, title_cn_override: null },
        { role: 'senior_management', represented_entity_id: null, title_en_override: null, title_cn_override: null },
        { role: 'controlling_shareholder_representative', represented_entity_id: 'cs', title_en_override: 'Director', title_cn_override: '董事' },
      ],
    },
    { id: 'jordan', salutation: 'Ms.', name_en: 'Jordan Lee', name_cn: '李明', current_status: 'current', title_en: 'Chief Operating Officer (COO)', title_cn: '首席运营官', capacities: [{ role: 'senior_management' }] },
    { id: 'casey', salutation: 'Ms.', name_en: 'Casey Wong', name_cn: '王凯西', current_status: 'current', title_en: 'Joint Company Secretary', title_cn: '联席公司秘书', capacities: [{ role: 'joint_company_secretary' }] },
    { id: 'taylor', salutation: 'Mr.', name_en: 'Taylor Lam', name_cn: '林泰', current_status: 'former', title_en: 'Former Director', title_cn: '离任董事', capacities: [{ role: 'former_director' }] },
  ],
  options: {
    include_senior_management_training: false,
    include_optional_senior_management_training_confirmation: false,
    checklist_title_en: 'Signing Master Checklist for A1 Submission',
    checklist_title_cn: '提交 A1 申请签字控制表',
  },
};

const a1Items = BrowserDocgen.a1Items(a1Project);
assert.equal(a1Items.some(item => item.person.id === 'alex' && item.capacity.role === 'senior_management'), false, '董事兼高管不应重复出现');
assert.equal(a1Items.some(item => item.person.id === 'alex' && item.document.key === 'director_senior_ddq'), true, '董事兼高管应使用合并 DDQ');
assert.equal(a1Items.some(item => item.person.id === 'jordan' && item.document.key === 'senior_ddq'), true, '纯高管仍应使用高管问卷');
assert.equal(a1Items.some(item => item.person.id === 'casey' && item.document.key === 'jcs_general'), true, '联席公司秘书规则应保留');
assert.equal(a1Items.some(item => item.person.id === 'taylor' && item.document.key === 'former_litigation'), true, '离任董事应包含背景及诉讼确认函');

const longDocuments = window.LONG_BOARD_DOCUMENTS.filter(item =>
  item.enabled !== false && item.generate_document && item.template_family !== 'none'
).slice(0, 4);
const longProject = {
  project_name: 'Project Browser QA',
  intermediaries: {
    issuer_counsel: 'Issuer Counsel', issuer_counsel_abbreviation: 'IC',
    sponsor_counsel: 'Jingtian & Gongcheng LLP', sponsor_counsel_abbreviation: 'JTHK',
    auditor: 'EY', overseas_counsel: '达维', share_registrar: 'Computershare', receiving_bank: '', other: '',
  },
  subjects: [
    { id: 'issuer', subject_type: 'corporate', name_en: 'Browser Holdings Limited', name_cn: '浏览器控股有限公司', signer_name_en: 'Alex Chan', signer_name_cn: '陈安', title_en: 'Director', title_cn: '董事', roles: ['issuer'] },
    { id: 'alex', subject_type: 'individual', name_en: 'Alex Chan', name_cn: '陈安', salutation: 'Mr.', signer_name_en: '', signer_name_cn: '', title_en: 'Executive Director and CEO', title_cn: '执行董事及首席执行官', roles: ['executive_director', 'chief_executive_officer', 'senior_management'] },
  ],
  documents: longDocuments,
};

async function main() {
  const a1ChecklistPath = path.join(outputDir, 'a1-checklist.docx');
  fs.writeFileSync(a1ChecklistPath, await docx.Packer.toBuffer(BrowserDocgen.a1Checklist(a1Project)));
  const a1Signing = a1Items.find(item => item.document.key === 'individual_litigation');
  const a1SigningPath = path.join(outputDir, 'a1-signing-page.docx');
  const a1SigningBuffer = await docx.Packer.toBuffer(BrowserDocgen.a1SigningDocument(a1Project, a1Signing));
  fs.writeFileSync(a1SigningPath, a1SigningBuffer);
  const a1SigningArchive = await JSZip.loadAsync(a1SigningBuffer);
  const a1BodyXml = await a1SigningArchive.file('word/document.xml').async('string');
  const a1FooterXml = await a1SigningArchive.file('word/footer1.xml').async('string');
  assert.match(a1FooterXml, /诉讼调查结果确认函/, '每页应在页脚标明用途');
  assert.equal(a1BodyXml.includes('签字页（'), false, '签字页用途不应在正文重复出现');
  assert.match(a1BodyXml, /Chief Financial Officer/, '签字页应包含完整职位');

  const a1ZipBlob = await BrowserDocgen.a1PackBlob(a1Project, 'all');
  const a1ZipBuffer = Buffer.from(await a1ZipBlob.arrayBuffer());
  const a1ZipPath = path.join(outputDir, 'a1-pack.zip');
  fs.writeFileSync(a1ZipPath, a1ZipBuffer);
  const a1Zip = await JSZip.loadAsync(a1ZipBuffer);
  const a1Names = Object.keys(a1Zip.files);
  assert.equal(a1Names.some(name => name.endsWith('Generation Manifest.txt')), false, '不应生成 Generation Manifest');
  assert.equal(a1Names.some(name => name.includes('Alex Chan 陈安')), true, '文件夹或文件名应包含签署人姓名');

  const longChecklistPath = path.join(outputDir, 'long-board-checklist.docx');
  const longChecklistBuffer = await docx.Packer.toBuffer(BrowserDocgen.longChecklist(longProject));
  fs.writeFileSync(longChecklistPath, longChecklistBuffer);
  const longChecklistArchive = await JSZip.loadAsync(longChecklistBuffer);
  const longChecklistXml = await longChecklistArchive.file('word/document.xml').async('string');
  assert.match(longChecklistXml, /w:orient="landscape"/, '长董事会 Checklist 应使用横向 A4');
  const longSigningItem = BrowserDocgen.longItems(longProject).find(item => item.document.generate_document);
  const longSigningPath = path.join(outputDir, 'long-board-signing-page.docx');
  const longSigningBuffer = await docx.Packer.toBuffer(BrowserDocgen.longSigningDocument(longSigningItem.document, longSigningItem.subject));
  fs.writeFileSync(longSigningPath, longSigningBuffer);
  const longSigningArchive = await JSZip.loadAsync(longSigningBuffer);
  const longFooterXml = await longSigningArchive.file('word/footer1.xml').async('string');
  assert.match(longFooterXml, /验证笔记签字页/, '长董事会签字页应标明用途');

  const templateFamilies = ['corporate_general','corporate_hkua','corporate_iua','profit_board','pricing_acceptance','specimen_signatures','individual_signature','individual_witness','certificate'];
  for (const family of templateFamilies) {
    const individual = family.startsWith('individual') || family === 'certificate';
    const subject = individual ? longProject.subjects[1] : longProject.subjects[0];
    const document = { enabled: true, generate_document: true, template_family: family, copies: 1, name_cn: `模板测试 ${family}`, name_en: family };
    const buffer = await docx.Packer.toBuffer(BrowserDocgen.longSigningDocument(document, subject));
    assert.ok(buffer.length > 5000, `${family} 应生成有效 Word 文件`);
  }

  const longZipBlob = await BrowserDocgen.longPackBlob(longProject);
  const longZipBuffer = Buffer.from(await longZipBlob.arrayBuffer());
  const longZipPath = path.join(outputDir, 'long-board-pack.zip');
  fs.writeFileSync(longZipPath, longZipBuffer);
  const longZip = await JSZip.loadAsync(longZipBuffer);
  const longNames = Object.keys(longZip.files);
  assert.equal(longNames.some(name => name.endsWith('.docx')), true, '长董事会签字包应包含 Word 文件');
  assert.equal(longNames.some(name => name.includes('Project Browser QA')), true, '文件名应包含项目名');

  console.log(JSON.stringify({ outputDir, a1Items: a1Items.length, a1ZipEntries: a1Names.length, longDocuments: longDocuments.length, longZipEntries: longNames.length }, null, 2));
}

main().catch(error => { console.error(error); process.exitCode = 1; });
