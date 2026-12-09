/* Steady Path Careers: Intake 2.0 (preview). One question per card, five stops on a path, a branching module per field.
   Keeps every field the current intake sends (same keys, same meanings) so the backend and the Sheet columns stay as they are;
   everything new rides along in b.v2. Backend v1.27 stores b.v2 in new columns plus one JSON column; v1.26 (live today) ignores it.
   PREVIEW mode never makes a network call to the backend (no intake, no draft save or load, no funnel events): the last step shows
   exactly what would be sent. Answers autosave on this device only. All backend calls go through post(), which refuses in PREVIEW. */
(function () {
  'use strict';
  var ROOT = document.getElementById('i2');
  if (!ROOT) return;
  var PREVIEW = ROOT.getAttribute('data-preview') !== 'off';
  /* assets/backend.js (loaded just before this file on /start/ and /start/v2/), read once through the callers' check: '' sends nothing */
  var BACKEND = (function (w) { var d = w && Object.getOwnPropertyDescriptor(w, 'SP_BACKEND'), v = d && d.value, no = Object.freeze({ url: '', kind: '' }); if (!d || !('value' in d) || d.writable !== false || d.configurable !== false || Object.prototype.hasOwnProperty.call(w, 'SP_BACKEND_REFUSED') || !v || typeof v !== 'object' || !Object.isFrozen(v)) return no; var du = Object.getOwnPropertyDescriptor(v, 'url'), dk = Object.getOwnPropertyDescriptor(v, 'kind'), u = du && du.value, k = dk && dk.value; if (typeof u !== 'string' || typeof k !== 'string') return no; if (k === 'apps-script' && /^https:\/\/script\.google\.com\/macros\/s\/[\w-]{20,}\/exec$/.test(u)) return Object.freeze({ url: u, kind: k }); if (k === 'supabase' && /^https:\/\/[a-z]{20}\.supabase\.co\/functions\/v1\/api$/.test(u)) return Object.freeze({ url: u, kind: k }); return no; })(window), API = BACKEND.url;
  var KEY = PREVIEW ? 'sp_intake2_preview' : 'sp_intake2';
  var TERMS_VERSION = '2026-11-12';
  var BOOK = 'https://calendar.app.google/8wyFoDK5k6k1iamT9';
  var MARK = '/assets/favicon.svg';

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function arr(v) { return Array.isArray(v) ? v : []; }
  function uniq(a) { var o = []; a.forEach(function (x) { if (x && o.indexOf(x) < 0) o.push(x); }); return o; }
  var mq = null; try { mq = window.matchMedia('(prefers-reduced-motion: reduce)'); } catch (e) {}
  function RM() { return mq ? mq.matches : true; }
  function buzz() { try { if (!RM() && navigator.vibrate) navigator.vibrate(8); } catch (e) {} }

  /* ---------------- options ---------------- */
  var O = {
    contactBy: ['Text', 'Call', 'Email', 'WhatsApp'], times: ['Mornings', 'Afternoons', 'Evenings', 'Weekends'],
    relocating: ['No, I already live here', 'Yes, to New Jersey', 'Yes, to New York', 'Yes, either one'],
    situation: ['Laid off or downsized', 'Employed, but looking', 'Returning to work', 'New graduate', 'Changing careers', 'Relocating to NY or NJ'],
    urgency: ['I need something as soon as possible', 'Soon, within a month or two', 'Steady, a few months is fine', 'Taking my time to find the right fit'],
    start: ['Immediately', 'Within 2 weeks', 'Within a month', '1 to 3 months'],
    workAuth: ['Yes', 'No'], sponsorship: ['Yes', 'No', 'Not sure'], yesno: ['Yes', 'No'],
    education: ['High school or GED', 'Some college', "Associate's degree", "Bachelor's degree", "Master's or higher", 'Doctorate', 'Trade or certificate program', 'Prefer not to show'],
    seniority: ['Entry level', 'Some experience (2 to 5 years)', 'Experienced (5 to 10 years)', 'Senior or lead', 'Manager or director'],
    settings: ['On site', 'Hybrid', 'Remote', 'Open to all'],
    travel: ['No travel', 'Occasional', 'Up to 25%', 'Up to 50%', 'Heavy travel is fine', 'Open to all'],
    nycHybrid: ['Yes', 'Maybe', 'No'], getThere: ['Driving', 'Public transit', 'Either'],
    empTypes: ['Full-time', 'Part-time', 'Contract', 'Temp-to-hire', 'Per diem'],
    shifts: ['Weekday days', 'Evenings', 'Overnights', 'Weekends', 'Rotating shifts'],
    standOut: ['Health insurance', 'Dental and vision coverage', 'Retirement plan or 401(k) match', 'Generous paid time off', 'Flexible hours', 'Ability to work remote', 'Hybrid schedule', 'One location (not split across offices)', 'Guaranteed base pay (not commission or production only)', 'Signing bonus', 'Paid training or continuing education', 'Clear path to promotion', 'Tuition help', 'Short commute', 'Weekends off', 'Stable, established employer', 'Mission-driven organization'],
    companyTypes: ['Startup', 'Mid-size company', 'Large corporation', 'Government', 'Nonprofit', 'Healthcare system', 'Private practice', 'No preference'],
    software: ['Microsoft Office (Word, Excel, Outlook)', 'Google Workspace', 'Workday', 'ADP', 'UKG', 'SAP', 'Oracle', 'Dayforce', 'NetSuite', 'QuickBooks', 'Salesforce or another CRM', 'Epic or another medical records system', 'Zendesk or another help desk tool', 'Point of sale (POS)', 'Power BI, Tableau or SQL', 'None of these'],
    privateSearch: ['Yes', 'No'],
    resumeStyle: ['Modern', 'Classic', 'No preference'], coverTone: ['Warm', 'Confident', 'Formal', 'No preference']
  };
  var DEAL = [
    { k: 'Heavy travel', d: 'Away from home often' }, { k: 'Night shifts', d: 'Overnight hours' },
    { k: 'Commission-only pay', d: 'No base salary', old: 'Commission-only pay' }, { k: 'Cold calling', d: 'Calling strangers to sell', old: 'Door-to-door or cold-call sales' },
    { k: 'Weekend work', d: 'Regular Saturdays or Sundays' }, { k: 'Long commute', d: 'Over an hour each way' },
    { k: 'On-call duty', d: 'Reachable after hours' }, { k: 'Physically demanding work', d: 'Lifting, standing all day' },
    { k: 'Door-to-door sales', d: 'Selling in person, house to house', old: 'Door-to-door or cold-call sales' }, { k: 'Call center work', d: 'Phones all day in a queue', old: 'Call center' }
  ];
  var STYLE = [['Working on a team', 'Working on my own'], ['Fast-paced', 'Steady pace'], ['Clear structure', 'Flexible and open'], ['Facing people', 'Behind the scenes']];
  var OWN_MAX = 10;
  var WHY_MAX = 300; /* the reason for looking used in the client's own applications and interview prep: the screen, drafts and the payload all keep at most this */
  var STRENGTHS = ['Communication', 'Problem solving', 'Teamwork', 'Leadership', 'Training others', 'Organization', 'Customer care', 'Attention to detail', 'Adapting to change', 'Time management', 'Calm under pressure', 'Learning new systems fast'];

  /* Fields: tile, the old "Type of work" values it stands for, suggested titles, skills, extra strengths, and its module screens.
     A module screen is a list of questions: [key, label, kind ('one' | 'many' | 'text' | 'area'), options, help]. */
  var F = {
    clinical: { t: 'Healthcare, clinical', s: 'Dentists, doctors, PAs, therapists', ic: 'tooth', old: ['Dental'],
      titles: ['General Dentist', 'Associate Dentist', 'Lead Dentist', 'Dental Director', 'Physician Assistant', 'Physical Therapist', 'Primary Care Physician'],
      skills: ['Treatment planning', 'Restorative care', 'Endodontics', 'Oral surgery', 'Implants', 'Invisalign or clear aligners', 'Pediatric patients', 'Patients with special needs', 'Infection control', 'Digital imaging'],
      str: ['Patient education', 'Chairside manner'],
      mod: [
        [['specialty', 'Your specialty', 'one', ['General dentistry', 'Pediatric dentistry', 'Orthodontics', 'Oral surgery', 'Endodontics', 'Periodontics', 'Prosthodontics', 'Primary care', 'Internal medicine', 'Pediatrics', 'Emergency medicine', 'Physician assistant', 'Physical therapy', 'Occupational therapy', 'Speech therapy', 'Pharmacy', 'Something else']]],
        [['licStates', 'States where you hold a license', 'many', ['New York', 'New Jersey', 'Connecticut', 'Pennsylvania', 'Another state']], ['licStatus', 'License status', 'one', ['Active', 'Pending', 'Expired']], ['board', 'Board certified?', 'one', ['Yes', 'In progress', 'No', 'Not applicable']]],
        [['practice', 'Where would you like to work?', 'many', ['Private practice', 'Group practice', 'Hospital', 'DSO or corporate group', 'Community health center', 'Academic or teaching']], ['volume', 'Patient volume you prefer', 'one', ['Lighter', 'Moderate', 'High volume', 'No preference']]],
        [['ownership', 'Interested in an ownership or partnership track?', 'one', ['Yes', 'Maybe later', 'No']], ['call', 'On-call schedule', 'one', ['None, please', 'Occasional is fine', 'Regular call is fine']], ['ehr', 'Records systems you have used', 'many', ['Dentrix', 'Eaglesoft', 'Open Dental', 'Axium', 'Epic', 'Cerner', 'athenahealth', 'eClinicalWorks', 'Something else']]]
      ] },
    nursing: { t: 'Nursing and allied health', s: 'RN, LPN, NP, CNA, MA, techs', ic: 'cross', old: ['Nursing (RN or LPN)', 'Healthcare support (CNA, medical assistant, techs, aides)'],
      titles: ['Registered Nurse', 'Licensed Practical Nurse', 'Nurse Practitioner', 'Certified Nursing Assistant', 'Medical Assistant', 'Patient Care Technician'],
      skills: ['Patient assessment', 'Medication administration', 'IV therapy', 'Wound care', 'Charting in an EHR', 'Triage', 'Care planning', 'Patient education'],
      str: ['Bedside manner', 'Calm in emergencies'],
      mod: [
        [['license', 'Your license or role', 'many', ['RN', 'LPN', 'NP', 'CNA', 'Medical assistant', 'Technician', 'Something else']], ['compact', 'Do you hold a compact (multistate) license?', 'one', ['Yes', 'No', 'Not sure']]],
        [['unit', 'Units or specialties', 'many', ['Med-surg', 'ICU', 'Emergency', 'Operating room', 'Labor and delivery', 'Pediatrics', 'Home health', 'Long-term care', 'Outpatient or clinic', 'School nurse', 'Something else']]],
        [['shiftPref', 'Shift preferences', 'many', ['Days', 'Nights', '12-hour shifts', '8-hour shifts', 'Weekends are fine']], ['certs', 'Certifications', 'many', ['BLS', 'ACLS', 'PALS', 'NRP', 'TNCC', 'CCRN', 'None yet']]]
      ] },
    it: { t: 'IT and tech', s: 'Support, network, cloud, security, dev, data', ic: 'chip', old: ['IT and tech'],
      titles: ['IT Support Specialist', 'Help Desk Technician', 'Network Administrator', 'Systems Administrator', 'Cloud Engineer', 'Security Analyst', 'Data Analyst', 'Software Developer'],
      skills: ['Troubleshooting', 'Active Directory', 'Microsoft 365 admin', 'Networking (TCP/IP, DNS)', 'Cloud (AWS or Azure)', 'Scripting', 'SQL', 'Ticketing systems', 'Security tools', 'Documentation'],
      str: ['Explaining tech simply', 'Curiosity'],
      mod: [
        [['family', 'Which kind of tech work?', 'many', ['Help desk and support', 'Network', 'Cloud', 'Security', 'Software development', 'Data and analytics', 'Systems admin', 'Project or product']]],
        [['stack', 'Tools and tech you know', 'many', ['Windows', 'Linux', 'Mac', 'Microsoft 365', 'Azure', 'AWS', 'Google Cloud', 'Active Directory', 'Cisco', 'Python', 'SQL', 'JavaScript', 'Java', 'ServiceNow', 'Jira']]],
        [['certs', 'Certifications', 'many', ['A+', 'Network+', 'Security+', 'CCNA', 'AWS', 'Azure', 'Google Cloud', 'CISSP', 'ITIL', 'In progress', 'None yet']], ['oncall', 'On-call rotations', 'one', ['No, please', 'Occasional is fine', 'Fine with it']], ['clearance', 'Security clearance', 'one', ['None', 'Public trust', 'Secret', 'Top secret', 'Could obtain one']]]
      ] },
    finance: { t: 'Finance and accounting', s: 'Accounting, payroll, AP/AR, analysts', ic: 'chart', old: ['Payroll, HR or finance'],
      titles: ['Staff Accountant', 'Senior Accountant', 'Payroll Specialist', 'Accounts Payable Specialist', 'Financial Analyst', 'Bookkeeper', 'Controller'],
      skills: ['Month-end close', 'Reconciliations', 'Payroll processing', 'Accounts payable', 'Accounts receivable', 'Financial reporting', 'Budgeting', 'Audit support', 'Tax compliance', 'Excel modeling'],
      str: ['Accuracy', 'Meeting deadlines'],
      mod: [
        [['cred', 'Credentials', 'many', ['CPA (licensed)', 'CPA (in progress)', 'CMA', 'EA', 'None']], ['industry', 'Where have you worked?', 'many', ['Public accounting', 'Corporate', 'Nonprofit', 'Government', 'Healthcare', 'Banking or financial services']]],
        [['fsoft', 'Finance software', 'many', ['QuickBooks', 'NetSuite', 'SAP', 'Oracle', 'Workday', 'ADP', 'Sage', 'Bill.com', 'Excel (advanced)', 'Excel (basic)']], ['busy', 'Busy season with long hours', 'one', ['Fine', 'I would rather not', 'No']]]
      ] },
    sales: { t: 'Sales and customer success', s: 'Account management, CSM, business development', ic: 'handshake', old: ['Sales', 'Customer service'],
      titles: ['Account Executive', 'Account Manager', 'Customer Success Manager', 'Sales Representative', 'Business Development Representative', 'Sales Manager'],
      skills: ['Prospecting', 'Closing', 'Account management', 'Renewals', 'Upselling', 'Pipeline management', 'Presentations', 'Negotiation', 'Onboarding customers', 'CRM hygiene'],
      str: ['Building relationships', 'Resilience'],
      mod: [
        [['market', 'Who have you sold to?', 'many', ['Businesses (B2B)', 'Consumers (B2C)']], ['motion', 'Inside or outside sales', 'one', ['Inside', 'Outside (field)', 'Either']], ['deal', 'Typical deal size', 'one', ['Under $1,000', '$1,000 to $10,000', '$10,000 to $100,000', 'Over $100,000', 'Not sure']]],
        [['comp', 'Pay mix you are comfortable with', 'one', ['Base salary only', 'Base plus commission', 'Mostly commission is fine']], ['quota', 'Quota results, if you want to share (optional)', 'text', null, 'For example: 112% of quota in 2025']],
        [['crm', 'CRM tools', 'many', ['Salesforce', 'HubSpot', 'Microsoft Dynamics', 'Zoho', 'Something else', 'None']], ['industries', 'Industries you have sold into (optional)', 'text', null, 'For example: payroll software, insurance, telecom']]
      ] },
    insurance: { t: 'Insurance', s: 'Producers, account managers, underwriting, claims', ic: 'shield', old: ['Insurance'],
      titles: ['Commercial Lines Account Manager', 'Personal Lines Account Manager', 'Insurance Producer', 'Client Executive', 'Underwriter', 'Claims Adjuster', 'Customer Service Representative'],
      skills: ['Renewals', 'Endorsements', 'Certificates of insurance', 'Coverage reviews', 'Marketing to carriers', 'New business', 'Cross-selling', 'Claims handling', 'Agency management systems'],
      str: ['Explaining coverage clearly', 'Client retention'],
      mod: [
        [['lines', 'Lines of business', 'many', ['Personal P&C', 'Commercial P&C', 'Life', 'Health', 'Employee benefits', 'Specialty']], ['role', 'Kind of role', 'many', ['Producer', 'Account manager', 'Customer service', 'Underwriter', 'Claims', 'Agency operations']]],
        [['licStates', 'Where are you licensed?', 'many', ['New Jersey', 'New York', 'Pennsylvania', 'Connecticut', 'Other states', 'Not licensed yet']], ['book', 'Book of business', 'one', ['No book', 'A small book', 'An established book']]]
      ] },
    office: { t: 'Office, admin and HR', s: 'Reception, admin, HR, payroll support', ic: 'clip', old: ['Office and admin'],
      titles: ['Administrative Assistant', 'Office Manager', 'Executive Assistant', 'Receptionist', 'HR Generalist', 'HR Coordinator', 'Data Entry Specialist'],
      skills: ['Scheduling', 'Data entry', 'Phones and front desk', 'Record keeping', 'Onboarding new hires', 'Benefits administration', 'Recruiting coordination', 'Invoicing', 'Event planning'],
      str: ['Keeping things organized', 'Discretion'],
      mod: [
        [['role', 'Kind of role', 'many', ['Front desk or reception', 'Admin assistant', 'Office manager', 'Executive assistant', 'Data entry', 'HR generalist', 'Recruiting', 'Payroll']], ['side', 'Front desk or back office', 'one', ['Front desk', 'Back office', 'Either']]],
        [['typing', 'Typing and data entry', 'one', ['Basic', 'Comfortable', 'Fast and accurate']], ['hrCerts', 'HR certifications', 'many', ['SHRM-CP', 'SHRM-SCP', 'PHR', 'SPHR', 'None']]]
      ] },
    trades: { t: 'Skilled trades and construction', s: 'Electrical, plumbing, HVAC, maintenance', ic: 'wrench', old: ['Construction and skilled trades', 'Facilities and maintenance'],
      titles: ['Electrician', 'Plumber', 'HVAC Technician', 'Maintenance Technician', 'Carpenter', 'Welder', 'Construction Laborer', 'Foreman'],
      skills: ['Reading blueprints', 'Preventive maintenance', 'Troubleshooting', 'Code compliance', 'Power tools', 'Safety practices', 'Estimating', 'Leading a crew'],
      str: ['Safety first', 'Working with my hands'],
      mod: [
        [['trade', 'Your trade', 'many', ['Electrician', 'Plumber', 'HVAC', 'Carpenter', 'Welder', 'General construction', 'Maintenance', 'Painter', 'Something else']], ['status', 'License or union status', 'many', ['Licensed', 'Apprentice', 'Union member', 'None yet']]],
        [['tools', 'Your own tools', 'one', ['Full set', 'Some tools', 'None']], ['vehicle', "Valid driver's license and your own vehicle?", 'one', ['Yes', 'License only', 'No']], ['osha', 'OSHA training', 'many', ['OSHA 10', 'OSHA 30', 'None']], ['radius', 'How far will you go for job sites?', 'one', ['Local only', 'Up to 30 miles', 'Up to 60 miles', 'Anywhere in NJ or NY']]]
      ] },
    education: { t: 'Education', s: 'Teachers, aides, school staff', ic: 'book', old: ['Education and school jobs'],
      titles: ['Teacher', 'Special Education Teacher', 'Teacher Assistant', 'Paraprofessional', 'Substitute Teacher', 'School Counselor'],
      skills: ['Lesson planning', 'Classroom management', 'IEPs', 'Differentiated instruction', 'Parent communication', 'Assessment', 'Google Classroom'],
      str: ['Patience', 'Encouraging others'],
      mod: [
        [['role', 'Kind of role', 'many', ['Teacher', 'Paraprofessional or aide', 'Substitute', 'Special education', 'Counselor', 'Administrator', 'College or university']], ['cert', 'Teaching certification', 'one', ['Certified', 'In progress', 'Not certified']]],
        [['grades', 'Grade levels', 'many', ['Pre-K', 'Elementary', 'Middle school', 'High school', 'College']], ['subjects', 'Subjects (optional)', 'text', null, 'For example: math, ESL, special education'], ['schoolType', 'School type', 'many', ['Public', 'Private', 'Charter']], ['calendar', 'Schedule', 'one', ['School year', 'Year-round', 'Either']]]
      ] },
    retail: { t: 'Retail, hospitality and service', s: 'Stores, restaurants, hotels, service', ic: 'bag', old: ['Retail', 'Hospitality and food service'],
      titles: ['Store Manager', 'Assistant Store Manager', 'Sales Associate', 'Shift Supervisor', 'Restaurant Manager', 'Front Desk Agent'],
      skills: ['Customer service', 'Cash handling', 'Opening and closing', 'Inventory', 'Visual merchandising', 'Scheduling staff', 'Hitting sales goals'],
      str: ['Friendly under pressure', 'Reliability'],
      mod: [
        [['area', 'Where would you like to work?', 'many', ['Retail store', 'Restaurant or food service', 'Hotel', 'Customer service desk', 'Personal services']], ['level', 'Management or floor', 'one', ['Management', 'Floor or staff', 'Either']]],
        [['weekends', 'Weekends and holidays', 'one', ['Fine', 'Some are fine', 'No']], ['physical', 'On your feet all day', 'one', ['Fine', 'Light duty preferred']]]
      ] },
    logistics: { t: 'Logistics, warehouse and drivers', s: 'Warehouse, forklift, CDL, delivery', ic: 'truck', old: ['Warehouse and logistics', 'Driving (CDL or delivery)'],
      titles: ['Warehouse Associate', 'Forklift Operator', 'CDL Driver', 'Delivery Driver', 'Dispatcher', 'Inventory Specialist', 'Warehouse Supervisor'],
      skills: ['Picking and packing', 'Shipping and receiving', 'Inventory counts', 'Forklift', 'Pallet jack', 'Route planning', 'Safety rules', 'Scanners and WMS'],
      str: ['Dependable', 'Safety first'],
      mod: [
        [['role', 'Kind of role', 'many', ['Warehouse associate', 'Forklift operator', 'CDL driver', 'Delivery driver (non-CDL)', 'Dispatcher', 'Inventory or supply chain', 'Supervisor']]],
        [['cdl', 'CDL', 'one', ['Class A', 'Class B', 'None']], ['endorse', 'Endorsements (if any)', 'many', ['Hazmat', 'Tanker', 'Doubles or triples', 'Passenger', 'None']], ['forklift', 'Forklift certified?', 'one', ['Yes', 'No']], ['lifting', 'Lifting comfort', 'one', ['Up to 25 lb', 'Up to 50 lb', 'Over 50 lb']]]
      ] },
    legal: { t: 'Legal', s: 'Attorneys, paralegals, legal assistants', ic: 'scale', old: ['Other'],
      titles: ['Paralegal', 'Legal Assistant', 'Associate Attorney', 'Compliance Specialist', 'Contracts Administrator', 'Litigation Paralegal'],
      skills: ['Legal research', 'Drafting', 'E-filing', 'Discovery', 'Case management software', 'Contract review', 'Client intake', 'Calendaring deadlines'],
      str: ['Precise writing', 'Confidentiality'],
      mod: [
        [['role', 'Kind of role', 'many', ['Attorney', 'Paralegal', 'Legal assistant', 'Compliance', 'Contracts administration']], ['bar', 'Bar admissions', 'many', ['New York', 'New Jersey', 'Another state', 'None']]],
        [['areas', 'Practice areas', 'many', ['Litigation', 'Corporate', 'Real estate', 'Family', 'Immigration', 'Employment', 'Intellectual property', 'Personal injury', 'Something else']], ['where', 'Firm or in-house', 'one', ['Law firm', 'In-house', 'Government', 'Either']]]
      ] },
    other: { t: 'Something else', s: 'Tell us in your own words', ic: 'spark', old: ['Other'],
      titles: [], skills: [], str: [],
      mod: [
        [['describe', 'Describe the work you do or want', 'area', null, 'For example: security officer, social services caseworker, government clerk. We may text you a quick question.']]
      ] }
  };
  var FIELDS = ['clinical', 'nursing', 'it', 'finance', 'sales', 'insurance', 'office', 'trades', 'education', 'retail', 'logistics', 'legal', 'other'];

  /* ---------------- icons (inline SVG, 24 box) ---------------- */
  var IC = {
    tooth: '<path d="M7 3c-2.2 0-4 1.8-4 4.2 0 2.4 1 4 1.6 6 .6 2.2.8 7.8 2.6 7.8s1.8-4.5 3-5.2c.6-.4 1-.4 1.6 0 1.2.7 1.2 5.2 3 5.2s2-5.6 2.6-7.8c.6-2 1.6-3.6 1.6-6C19 4.8 17.2 3 15 3c-1.6 0-2.4 1-3 1S8.6 3 7 3z"/>',
    cross: '<path d="M9 3h6v6h6v6h-6v6H9v-6H3V9h6z"/>',
    chip: '<rect x="6" y="6" width="12" height="12" rx="2"/><path d="M9 2v4M15 2v4M9 18v4M15 18v4M2 9h4M2 15h4M18 9h4M18 15h4"/>',
    chart: '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',
    handshake: '<path d="M2 12l4-4 4 2 4-3 4 1 4 4-6 6-3-2-3 2-4-3z"/>',
    shield: '<path d="M12 2l8 3v6c0 5-3.4 9.4-8 11-4.6-1.6-8-6-8-11V5z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    clip: '<rect x="5" y="4" width="14" height="18" rx="2"/><rect x="9" y="2" width="6" height="4" rx="1"/><path d="M8 11h8M8 15h8M8 19h5"/>',
    wrench: '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4z"/>',
    book: '<path d="M4 4h7a3 3 0 0 1 3 3v13a2 2 0 0 0-2-2H4zM20 4h-5a3 3 0 0 0-3 3"/><path d="M20 4v14h-6"/>',
    bag: '<path d="M5 8h14l-1 13H6zM9 8V6a3 3 0 0 1 6 0v2"/>',
    truck: '<path d="M2 6h11v10H2zM13 10h4l3 3v3h-7z"/><circle cx="6" cy="18" r="2"/><circle cx="17" cy="18" r="2"/>',
    scale: '<path d="M12 3v18M7 21h10M4 7h16M4 7l-2 6a3 3 0 0 0 6 0zM20 7l-2 6a3 3 0 0 0 6 0z"/>',
    spark: '<path d="M12 2c.6 4.6 2.4 6.4 7 7-4.6.6-6.4 2.4-7 7-.6-4.6-2.4-6.4-7-7 4.6-.6 6.4-2.4 7-7z"/>'
  };
  function icon(n, cls) { return '<svg class="' + (cls || 'ic') + '" viewBox="0 0 24 24" aria-hidden="true" focusable="false">' + (IC[n] || IC.spark) + '</svg>'; }

  /* ---------------- state ---------------- */
  /* Saved answers (this device or an emailed draft) are untrusted. cleanState() builds a brand-new state from an allow-list of
     known keys, read with hasOwnProperty, each checked for its type. __proto__, constructor and prototype are never copied, and
     the agreement boxes, signature, honeypot, text-message consent and any file are never restored. The backend (app.draft_clean in
     Supabase) applies the same list before it stores a draft and again when it hands one back: a key it does not list (such as
     v2.whyShare, until the backend lists it) is dropped from finish-later links, and the form then simply asks for that answer again. */
  function blankState() { return { times: [], v2: { alsoOpen: [], titles: [], skills: {}, mod: {}, settingsPick: [], empTypes: [], standOut: [], rank: [], companyTypes: [], dream: [], avoid: [], deal: {}, style: {}, strengths: [], strengthsOwn: [], shifts: [], software: [] } }; }
  var NOSAVE = ['agreeAdult', 'agreeTrue', 'agreeTrial', 'signature', 'website', 'resume', 'textOk'];
  var BADKEY = ['__proto__', 'constructor', 'prototype'];
  var ST = {
    str: ['referred', 'name', 'email', 'phone', 'contactBy', 'city', 'relocating', 'moveWhen', 'resumeName', 'jobNowTitle', 'jobNowEmployer', 'stillThere', 'endedOn', 'years', 'licenses', 'history', 'education', 'school', 'linkedin', 'start', 'workAuth', 'sponsorship', 'softwareOther', 'standOutOther', 'notWantOther', 'numbers', 'gaps', 'gapWords', 'neverMention', 'privateSearch', 'anythingElse', 'nycHybrid'],
    list: ['times'],
    v2str: ['situation', 'urgency', 'field', 'seniority', 'payUnit', 'payFloor', 'payTarget', 'currentPay', 'travel', 'getThere', 'relocateAreas', 'proudestWin', 'whyShare', 'whyLooking', 'accommodations', 'resumeStyle', 'coverTone'],
    v2num: ['commuteMin'], v2bool: ['noResume', 'linkedinMakeover'],
    v2list: ['alsoOpen', 'titles', 'settingsPick', 'empTypes', 'standOut', 'rank', 'companyTypes', 'dream', 'avoid', 'strengths', 'strengthsOwn', 'shifts', 'software']
  };
  function own(o, k) { return !!o && typeof o === 'object' && Object.prototype.hasOwnProperty.call(o, k); }
  function okKey(k) { return typeof k === 'string' && k.length > 0 && k.length <= 200 && BADKEY.indexOf(k) < 0 && NOSAVE.indexOf(k) < 0; }
  function cStr(v, max) { return typeof v === 'string' ? v.slice(0, max || 4000) : undefined; }
  function cList(v) { if (!Array.isArray(v)) return undefined; var o = []; for (var i = 0; i < v.length && o.length < 40; i++) if (typeof v[i] === 'string' && v[i].trim() && o.indexOf(v[i].slice(0, 300)) < 0) o.push(v[i].slice(0, 300)); return o; }
  function cMap(v, val) { var o = {}; if (!v || typeof v !== 'object' || Array.isArray(v)) return o; var ks = Object.keys(v); for (var i = 0, n = 0; i < ks.length && n < 60; i++) { var k = ks[i]; if (!okKey(k) || !own(v, k)) continue; var x = val(v[k], k); if (x !== undefined) { o[k] = x; n++; } } return o; }
  function cleanState(src, keepMeta) {
    var out = blankState(), v = own(src, 'v2') && src.v2 && typeof src.v2 === 'object' && !Array.isArray(src.v2) ? src.v2 : {}, w = out.v2, x;
    if (!src || typeof src !== 'object' || Array.isArray(src)) return out;
    ST.str.forEach(function (k) { if (own(src, k) && (x = cStr(src[k])) !== undefined) out[k] = x; });
    ST.list.forEach(function (k) { if (own(src, k) && (x = cList(src[k]))) out[k] = x; });
    out.times = out.times.filter(function (t) { return O.times.indexOf(t) >= 0; });
    if (own(src, '_at') && typeof src._at === 'number' && isFinite(src._at)) out._at = Math.max(0, Math.min(200, Math.floor(src._at)));
    if (keepMeta && own(src, '_saved') && typeof src._saved === 'number') out._saved = src._saved;
    ST.v2str.forEach(function (k) { if (own(v, k) && (x = cStr(v[k])) !== undefined) w[k] = x; });
    ST.v2num.forEach(function (k) { if (own(v, k) && typeof v[k] === 'number' && isFinite(v[k])) w[k] = v[k]; });
    ST.v2bool.forEach(function (k) { if (own(v, k) && typeof v[k] === 'boolean') w[k] = v[k]; });
    ST.v2list.forEach(function (k) { if (own(v, k) && (x = cList(v[k]))) w[k] = x; });
    if (w.field && FIELDS.indexOf(w.field) < 0) delete w.field;
    w.alsoOpen = w.alsoOpen.filter(function (k) { return FIELDS.indexOf(k) >= 0 && k !== 'other' && k !== w.field; }).slice(0, 2);
    /* on-screen limits: picks from a fixed list keep only real options; free text lists keep the screen's maximum */
    var only = { settingsPick: O.settings, empTypes: O.empTypes, standOut: O.standOut, companyTypes: O.companyTypes, shifts: O.shifts, software: O.software };
    Object.keys(only).forEach(function (k) { w[k] = w[k].filter(function (t) { return only[k].indexOf(t) >= 0; }); });
    var CAP = { titles: 5, strengths: 5, rank: 3, dream: 15, avoid: 15 };
    Object.keys(CAP).forEach(function (k) { w[k] = uniq(w[k]).slice(0, CAP[k]); });
    /* own strengths: at most OWN_MAX (the strengths screen shows the same limit); picked ones always stay */
    w.strengthsOwn = uniq(w.strengths.filter(function (t) { return STRENGTHS.indexOf(t) < 0 && !FIELDS.some(function (k) { return F[k].str.indexOf(t) >= 0; }); }).concat(w.strengthsOwn)).slice(0, OWN_MAX);
    w.rank = w.rank.filter(function (t) { return w.standOut.indexOf(t) >= 0; });
    if (w.whyShare) w.whyShare = w.whyShare.slice(0, WHY_MAX);
    if (w.payUnit && w.payUnit !== 'Hourly' && w.payUnit !== 'Yearly') delete w.payUnit;
    if (w.urgency && O.urgency.indexOf(w.urgency) < 0) delete w.urgency;
    if (own(v, 'skills')) w.skills = cMap(v.skills, function (s) { return s === 'nice' || s === 'must' ? s : undefined; });
    if (own(v, 'deal')) w.deal = cMap(v.deal, function (s, k) { return (s === 'no' || s === 'ok') && DEAL.some(function (c) { return c.k === k; }) ? s : undefined; });
    if (own(v, 'style')) w.style = cMap(v.style, function (s, k) { return typeof s === 'string' && /^[0-3]$/.test(k) ? s.slice(0, 100) : undefined; });
    if (own(v, 'mod')) {
      var m = v.mod, ks = m && typeof m === 'object' && !Array.isArray(m) ? Object.keys(m) : [], flat = ks.some(function (k) { return !m[k] || typeof m[k] !== 'object' || Array.isArray(m[k]); });
      var one = function (q) { return cMap(q, function (a) { return typeof a === 'string' ? a.slice(0, 2000) : cList(a); }); };
      if (flat) { if (w.field) w.mod[w.field] = one(m); }
      else ks.forEach(function (k) { if ((FIELDS.indexOf(k) >= 0 || k === '_') && own(m, k)) w.mod[k] = one(m[k]); });
    }
    return out;
  }
  var D = blankState();
  try {
    var saved = JSON.parse(localStorage.getItem(KEY) || 'null');
    if (saved && typeof saved === 'object' && saved.v2 && typeof saved.v2 === 'object') { D = cleanState(saved, true); localStorage.setItem(KEY, JSON.stringify(D)); } /* written back clean */
  } catch (e) {}
  var V = D.v2;
  /* v2.mod holds one answer set per field (finding 3): { insurance: { role: [...] }, office: {...} }. Older saves kept one flat set. */
  function plain(o) { return !!o && typeof o === 'object' && !Array.isArray(o); }
  function fixMod() {
    if (!plain(V.mod)) V.mod = {};
    var ks = Object.keys(V.mod), flat = ks.length && ks.some(function (k) { return !plain(V.mod[k]); });
    if (flat) { var o = {}; o[V.field || '_'] = V.mod; V.mod = o; }
    if (!plain(V.skills)) V.skills = {}; if (!plain(V.deal)) V.deal = {}; if (!plain(V.style)) V.style = {};
  }
  fixMod();
  var cur = 0 /* set from the saved place once the screens exist (atToCur) */, file = null, parsed = null, parsing = false, readOk = false, noFileOk = false, askNoRes = false /* the Send confirm when no resume is attached */, leaving = false, msg = '', msgKind = '', bad = [], busy = false, sent = null, payOk = '';
  var autoT = null, fromReview = false, laterOpen = false, laterBusy = false, laterMsg = '', laterKind = '', dealAnim = false, parseT = null;
  /* Saving (round 6). base is the saved-at stamp of the copy this tab last read or wrote. A save whose base is older than the
     stored copy (another tab or window wrote since) is refused: this tab reloads that newer copy instead, so a stale tab never
     wipes answers another tab saved. force (applying emailed answers the person just chose) writes anyway.
     Returns true only when the saved copy reads back exactly as written. */
  var base = Number(D._saved) || 0, startBase = base;
  function storedCopy() { try { var o = JSON.parse(localStorage.getItem(KEY) || 'null'); return o && typeof o === 'object' && o.v2 && typeof o.v2 === 'object' ? o : null; } catch (e) { return null; } }
  function save(force) {
    try {
      var old = storedCopy(), oldAt = old && typeof old._saved === 'number' ? old._saved : 0;
      if (!force && oldAt > base) { refreshFromStorage(true); return false; }
      var c = cleanState(JSON.parse(JSON.stringify(D))); c._at = curToAt(cur); c._saved = Math.max(Date.now(), oldAt + 1);
      var t = JSON.stringify(c); localStorage.setItem(KEY, t);
      if (localStorage.getItem(KEY) !== t) return false;
      base = c._saved; D._saved = c._saved; return true;
    } catch (e) { return false; }
  }
  /* take the newer copy another tab or window saved; the resume file attached in this tab stays attached */
  var refreshing = false;
  function refreshFromStorage(show) {
    var o = storedCopy(); if (!o || refreshing) return false;
    refreshing = true;
    try {
      D = cleanState(o, true); V = D.v2; fixMod(); base = Number(D._saved) || 0;
      if (typeof S !== 'undefined' && S.length && ROOT.querySelector('[data-screen]') && !ROOT.querySelector('[data-screen="draft"]')) {
        cur = atToCur(D._at); startAt();
        if (show) { msgKind = 'info'; msg = 'Your answers were updated in another tab or window, so this tab now shows them.'; render(false); }
      }
    } finally { refreshing = false; }
    return true;
  }

  /* ---------------- backend calls (never in PREVIEW) ---------------- */
  /* Same request style as the live form's submit() in /start/: POST, JSON body as text/plain (no CORS preflight), follow the redirect. */
  /* Every call gives up after about 15 seconds (AbortController), so a slow or stuck backend never leaves the page waiting.
     The intake itself gets longer, since it can carry a resume file of up to 10 MB. */
  var TIMEOUT = 15000, TEST_TIMEOUT = Math.max(0, Number(ROOT.getAttribute('data-timeout')) || 0); /* data-timeout: tests only */
  function post(body, ms) {
    if (PREVIEW) return Promise.reject(new Error('preview'));
    if (!API) return Promise.reject(new Error('no backend')); /* assets/backend.js did not load: send nothing, anywhere */
    var ac = null, tm = null; try { ac = new AbortController(); } catch (e) {}
    var opts = { method: 'POST', body: JSON.stringify(body), headers: { 'Content-Type': 'text/plain;charset=utf-8' }, redirect: 'follow' };
    if (ac) { opts.signal = ac.signal; tm = setTimeout(function () { ac.abort(); }, TEST_TIMEOUT || ms || TIMEOUT); }
    return fetch(API, opts)
      .then(function (r) { return r.text().then(function (t) { var d = null; try { d = JSON.parse(t); } catch (e) {} return d && typeof d === 'object' && r.ok ? d : { ok: false, error: 'server' }; }); })
      .then(function (d) { clearTimeout(tm); return d; }, function (e) { clearTimeout(tm); throw e; });
  }
  /* funnel: a random id per browser tab, nothing personal */
  var SID = (function () {
    var s = ''; try { s = sessionStorage.getItem('sp_i2_sid') || ''; } catch (e) {}
    if (!/^[a-z0-9]{12,24}$/.test(s)) {
      s = ''; var a = 'abcdefghijklmnopqrstuvwxyz0123456789';
      try { var u = new Uint8Array(16); crypto.getRandomValues(u); for (var i = 0; i < 16; i++) s += a[u[i] % 36]; } catch (e) { for (var j = 0; j < 16; j++) s += a[Math.floor(Math.random() * 36)]; }
      try { sessionStorage.setItem('sp_i2_sid', s); } catch (e) {}
    }
    return s;
  })();
  var lastEv = '';
  function ievent(screen, stop) {
    if (PREVIEW || !/^[a-zA-Z0-9]{1,20}$/.test(screen) || screen === lastEv) return;
    lastEv = screen;
    try { post({ action: 'ievent', sid: SID, screen: screen, stop: Math.max(0, Math.min(4, stop | 0)), field: FIELDS.indexOf(V.field) >= 0 ? V.field : '' }).catch(function () {}); } catch (e) {}
  }
  /* "finish later" draft: everything on this device except the agreement boxes, the signature, the honeypot and any file */
  function draftData() { var c = cleanState(JSON.parse(JSON.stringify(D))); c._at = curToAt(cur); return c; }

  /* ---------------- helpers that read answers ---------------- */
  function field() { return FIELDS.indexOf(V.field) >= 0 ? F[V.field] : null; }
  function fieldsAll() { return uniq([V.field].concat(arr(V.alsoOpen))).filter(function (k) { return FIELDS.indexOf(k) >= 0; }); }
  function remoteOnly() { var s = arr(V.settingsPick); return s.length === 1 && s[0] === 'Remote'; }
  var DESK = ['it', 'finance', 'sales', 'insurance', 'office', 'legal'];
  function settingsOld() { var s = arr(V.settingsPick); return s.indexOf('Open to all') >= 0 ? ['On site', 'Hybrid', 'Remote'] : s.filter(function (x) { return x !== 'Open to all'; }); }
  /* Pay as people type it (r1): "65000", "65k", "$65,000", "65000/yr", "30/hr", "$30 an hour", "30 per hour". A unit typed in the
     box wins over the Yearly/Hourly toggle (and moves the toggle, see the input handler); with none, the toggle decides. */
  var PAY_UNIT = /(?:\/|\bper\b|\ban?\b|\bevery\b)?\s*(?:hrs?|hours?|hourly|yrs?|years?|yearly|annual(?:ly)?|annum|salary)\b\.?|\/[hy]\b/g;
  function payParse(v) {
    var s = String(v == null ? '' : v).toLowerCase().replace(/\s+/g, ' ').trim(); if (!s) return null;
    var unit = /\b(?:hrs?|hours?|hourly)\b|\/h\b/.test(s) ? 'Hourly' : /\b(?:yrs?|years?|yearly|annual(?:ly)?|annum|salary)\b|\/y\b/.test(s) ? 'Yearly' : '';
    var m = s.replace(PAY_UNIT, ' ').replace(/\b(?:usd|dollars?)\b/g, '').replace(/[$,\s]/g, '').match(/^(\d+(?:\.\d+)?)(k)?$/);
    if (!m) return null;
    /* "65k" or a five-figure amount is a yearly salary even with Hourly picked */
    return { n: parseFloat(m[1]) * (m[2] ? 1000 : 1), unit: unit || (m[2] || /^\d{5,}/.test(m[1]) ? 'Yearly' : ''), typed: !!unit };
  }
  function payOf(v) { var p = payParse(v); if (!p || !(p.n > 0)) return null; var u = p.unit || (V.payUnit === 'Hourly' ? 'Hourly' : 'Yearly'); return { n: p.n, unit: u, y: Math.round(u === 'Hourly' ? p.n * 2080 : p.n) }; }
  function payFloorYear() { var p = payOf(V.payFloor); return p && p.y >= 1000 ? p.y : NaN; }
  function payTargetYear() { var p = payOf(V.payTarget); return p ? p.y : NaN; }
  function money(n) { return '$' + Math.round(n).toLocaleString('en-US'); }
  function money2(n) { n = Number(n); return '$' + n.toLocaleString('en-US', n % 1 ? { minimumFractionDigits: 2, maximumFractionDigits: 2 } : {}); }
  function paySaid(p) { return p.unit === 'Hourly' ? money2(p.n) + ' an hour (about ' + money(p.y) + ' a year full-time)' : money(p.n) + ' a year'; }
  function payLine() {
    var f = payOf(V.payFloor), t = payOf(V.payTarget);
    if (f && f.unit === 'Yearly' && f.n < 1000) return 'Did you mean ' + money2(f.n) + ' an hour? If so, tap Hourly.';
    return f && f.y >= 1000 ? 'Understood: ' + paySaid(f) + (t ? '. Aiming for ' + paySaid(t) : '') + '.' : '';
  }

  /* Where they live (r1, after review). The three fields are the truth: whatever is in the town box is the town, the select is
     the state, the ZIP is optional. The town box is read for a state only when it holds a comma ("Edison, NJ", "Edison, New
     Jersey"), and then only the part after the LAST comma, only to fill an empty state select. So "Port Washington", "West New
     York" and "Indiana" stay towns. Kept on this device and in drafts in the one `city` answer as "Town, ST 12345"; sent as
     "Town, ST" or "Town, ST 12345" (a comma inside the town becomes a space, since app.intake reads the state after the first
     comma). A free string is parsed only for old drafts: no comma means town only, except the exact shapes "Town ST" and
     "Town ST 12345" (ST a two-letter code in capitals), which are then shown on the location screen for the person to confirm. */
  var STATES = [['AL', 'Alabama'], ['AK', 'Alaska'], ['AZ', 'Arizona'], ['AR', 'Arkansas'], ['CA', 'California'], ['CO', 'Colorado'], ['CT', 'Connecticut'], ['DE', 'Delaware'], ['DC', 'District of Columbia'], ['FL', 'Florida'], ['GA', 'Georgia'], ['HI', 'Hawaii'], ['ID', 'Idaho'], ['IL', 'Illinois'], ['IN', 'Indiana'], ['IA', 'Iowa'], ['KS', 'Kansas'], ['KY', 'Kentucky'], ['LA', 'Louisiana'], ['ME', 'Maine'], ['MD', 'Maryland'], ['MA', 'Massachusetts'], ['MI', 'Michigan'], ['MN', 'Minnesota'], ['MS', 'Mississippi'], ['MO', 'Missouri'], ['MT', 'Montana'], ['NE', 'Nebraska'], ['NV', 'Nevada'], ['NH', 'New Hampshire'], ['NJ', 'New Jersey'], ['NM', 'New Mexico'], ['NY', 'New York'], ['NC', 'North Carolina'], ['ND', 'North Dakota'], ['OH', 'Ohio'], ['OK', 'Oklahoma'], ['OR', 'Oregon'], ['PA', 'Pennsylvania'], ['RI', 'Rhode Island'], ['SC', 'South Carolina'], ['SD', 'South Dakota'], ['TN', 'Tennessee'], ['TX', 'Texas'], ['UT', 'Utah'], ['VT', 'Vermont'], ['VA', 'Virginia'], ['WA', 'Washington'], ['WV', 'West Virginia'], ['WI', 'Wisconsin'], ['WY', 'Wyoming']];
  var ST_BY = {}; STATES.forEach(function (x) { ST_BY[x[0]] = x[0]; ST_BY[x[1].toLowerCase()] = x[0]; });
  function stCode(x) { x = String(x || '').replace(/\./g, '').replace(/\s+/g, ' ').trim(); return /^[A-Za-z]{2}$/.test(x) ? ST_BY[x.toUpperCase()] || '' : ST_BY[x.toLowerCase()] || ''; }
  var ZIPRE = /^\d{5}(?:-\d{4})?$/;
  /* a place outside the US typed in the town box (a Canadian postal code or province, or a country name) */
  function nonUS(t) { t = String(t || ''); return /\b[A-Za-z]\d[A-Za-z] ?\d[A-Za-z]\d\b/.test(t) || /,\s*(?:ON|BC|QC|AB|MB|SK|NS|NB|NL|PE|YT|NT|NU)\b/.test(t) || /\b(?:canada|mexico|united kingdom|england|scotland|ireland|india|pakistan|philippines|egypt|nigeria|jamaica|australia|germany|france)\b/i.test(t); }
  /* the town box: a state after the last comma (with an optional ZIP after it) is split off; anything else is all town */
  function townSplit(t) {
    t = String(t || ''); var ci = t.lastIndexOf(','); if (ci < 0) return { t: t, s: '', z: '' };
    var last = t.slice(ci + 1).replace(/\s+/g, ' ').trim(), m = last.match(/^(.*?)\s+(\d{5}(?:-\d{4})?)$/), code = stCode(last), z = '';
    if (!code && m && stCode(m[1])) { code = stCode(m[1]); z = m[2]; }
    return code ? { t: t.slice(0, ci).trim(), s: code, z: z } : { t: t, s: '', z: '' };
  }
  /* a saved `city` string (this device, a finish-later link, or an old draft) into the three fields */
  function parseLoc(v) {
    var s = String(v == null ? '' : v).replace(/\s+/g, ' ').trim(), o = { t: '', s: '', z: '' }, m;
    if ((m = s.match(/(?:^|[\s,])(\d{5}(?:-\d{4})?)$/))) { o.z = m[1]; s = s.slice(0, m.index).replace(/[\s,]+$/, ''); }
    if (s.indexOf(',') >= 0) { var sp = townSplit(s); o.t = sp.t; o.s = sp.s; return o; }
    if ((m = s.match(/^(.*\S)\s+([A-Z]{2})$/)) && ST_BY[m[2]]) { o.t = m[1]; o.s = m[2]; return o; }
    o.t = s; return o;
  }
  /* The town (confirmation review spec). cleanTown() is the one place a typed town is read. It removes, from the END only and in
     this order: (a) a ZIP, (b) "USA", "US" or "United States" after a comma, (c) the PICKED state's two-letter code (NJ, N.J., nj)
     after a space or comma, (d) the picked state's full name only after a comma ("Edison, New Jersey"). A full state name with no
     comma before it is never removed ("East New York", "West New York", "New York" stay whole whatever state is picked). Another
     state at the end ("Newark DE" with NJ) is a mismatch, never removed. If cleaning would leave nothing or only a word like
     "East" or "Fort", nothing is removed. Case and punctuation are never changed. What the person sees ("We will search: ...")
     is exactly what is sent. */
  var GENERIC = /^(?:north|south|east|west|new|upper|lower|old|fort|port|mount|saint|st\.?|lake|city|town|township|county)$/i;
  var NOTPLACE = /^(?:remote|remote work|remote only|fully remote|work from home|wfh|anywhere|anywhere in the us|everywhere|nationwide|any|all|any city|any town|n\/?a|none|no|usa|u\.?s\.?a?\.?|united states|united states of america|america|tbd|unknown|online|virtual)$/i;
  var POBOX = /\bp\.?\s*o\.?\s*box\b|\bpost\s+office\s+box\b|\bpobox\b/i;
  /* real towns named exactly like another state (rule 6: never blocked): name -> states where they are; '*' = any state but its own */
  var STATE_TOWNS = { washington: '*', indiana: 'PA', wyoming: 'PA MI MN DE RI IL NY OH', delaware: 'OH NJ', nevada: 'MO IA TX', kansas: 'OK IL', oregon: 'WI OH IL MO', florida: 'NY MA', maine: 'NY', vermont: 'IL', california: 'PA MD MO KY', georgia: 'VT', virginia: 'MN', maryland: 'NY', louisiana: 'MO', iowa: 'LA', alabama: 'NY' };
  function stName(s) { var x = STATES.filter(function (y) { return y[0] === s; })[0]; return x ? x[1] : ''; }
  function codeAtEnd(s) { return new RegExp('(?:,\\s*|\\s+)' + s[0] + '\\.?\\s?' + s[1] + '\\.?$', 'i'); }
  /* another state's code or name at the end: a code after a comma, or in capitals or with dots after a space; a name only after a comma */
  function otherStateAtEnd(c, s) {
    var m = c.match(/(,\s*|\s+)([A-Za-z]\.?\s?[A-Za-z]\.?)$/), code;
    if (m) { code = m[2].replace(/[.\s]/g, '').toUpperCase(); if (ST_BY[code] && code !== s && (/,/.test(m[1]) || /^[A-Z]\.?\s?[A-Z]\.?$/.test(m[2]) && (/[A-Z]{2}/.test(m[2]) || /\./.test(m[2])))) return true; }
    var n = c.match(/,\s*([^,]+)$/); return !!(n && stCode(n[1]) && stCode(n[1]) !== s);
  }
  function notTown(c, s) {
    if (!c || !LETTER.test(c) || /\d/.test(c) || POBOX.test(c) || NOTPLACE.test(c)) return true;
    var code = stCode(c); if (!code || !s) return false;
    if (code === s) return !(s === 'NY' && /^new york$/i.test(c));
    var ok = STATE_TOWNS[c.replace(/\./g, '').toLowerCase()];
    return !(ok && (ok === '*' ? code !== s : ok.split(' ').indexOf(s) >= 0));
  }
  function cleanTown(raw, pick) {
    var o = String(raw == null ? '' : raw).replace(/\s+/g, ' ').trim(), c = o, zip = '', s = pick || '', m;
    if ((m = c.match(/(?:^|,\s*|\s+)(\d{5}(?:-\d{4})?)$/))) { zip = m[1]; c = c.slice(0, m.index); }
    c = c.replace(/,\s*(?:u\.?\s?s\.?(?:\s?a\.?)?|united\s+states(?:\s+of\s+america)?)$/i, '');
    if (!s) s = townSplit(c).s; /* "Edison, NJ" fills an empty state select */
    if (s) c = c.replace(codeAtEnd(s), '').replace(new RegExp(',\\s*' + stName(s).replace(/ /g, '\\s+') + '$', 'i'), '');
    c = c.replace(/[\s,]+$/, '');
    var mis = !!s && otherStateAtEnd(c, s);
    if (!mis && (!c || GENERIC.test(c))) { c = o; zip = ''; } /* rule 4: undo */
    var err = mis ? 'locMismatch' : !c ? 'city' : notTown(c, s) ? 'locBad' : c.indexOf(',') >= 0 ? 'locComma' : '';
    return { t: c, s: s, zip: zip, err: err };
  }
  function locKeep(l) { var z = ZIPRE.test(l.z) ? l.z : ''; return l.t + (l.s ? ', ' + l.s : '') + (z ? (l.t || l.s ? ' ' : '') + z : ''); }
  /* loc: the three fields as they are on screen; read from D.city again whenever D.city changed elsewhere (a reload, a draft).
     A saved value is cleaned as it is read, so an old draft shows the cleaned town (and is stopped on this screen to confirm it). */
  var loc = null, locSrc = null;
  function locRaw() {
    if (!loc || locSrc !== D.city) { loc = parseLoc(D.city); locSrc = D.city; var c0 = cleanTown(loc.t, loc.s); if (!c0.err) { loc.t = c0.t; loc.s = loc.s || c0.s; loc.z = loc.z || c0.zip; } }
    return loc;
  }
  function locNow() { var r = locRaw(), c = cleanTown(r.t, r.s), raw = String(r.t || '').replace(/\s+/g, ' ').trim(); return { t: c.err ? raw : c.t, s: c.s, z: String(r.z || '').trim() || c.zip, err: c.err }; }
  function locStr() { return locKeep(locNow()); }
  function locSend() { var l = locNow(); if (l.err || !l.t || !l.s || (l.z && !ZIPRE.test(l.z))) return ''; return l.t + ', ' + l.s + (l.z ? ' ' + l.z.slice(0, 5) : ''); }
  function locMissing() {
    var l = locNow(), m = [];
    if (l.err) m.push(l.err); if (!l.s) m.push('locState'); if (l.z && !ZIPRE.test(l.z)) m.push('locZip');
    if (!m.length && String(D.city || '') !== locStr()) m.push('locConfirm'); /* an old draft in another shape: shown to confirm */
    return m;
  }
  function locNote(m) {
    for (var i = 0; i < m.length; i++) if (FULLMSG[m[i]]) return FULLMSG[m[i]];
    if (m.indexOf('locState') >= 0) return 'Please add your state so we search in the right place.';
    return m.indexOf('locConfirm') >= 0 ? 'Please check your town, state and ZIP, then tap Continue.' : '';
  }
  /* the line under the fields: exactly what will be sent */
  function locSay() { var v = locSend(); return v ? 'We will search: ' + v : ''; }
  function locWriteBack() {
    var r = locRaw(), c = cleanTown(r.t, r.s), tb = document.getElementById('f_city'), se = document.getElementById('f_locState'), ze = document.getElementById('f_locZip');
    if (!c.err) { r.t = c.t; if (tb) tb.value = c.t; if (!r.s && c.s) { r.s = c.s; if (se) se.value = c.s; clearBad('locState'); } if (c.zip && !String(r.z || '').trim()) { r.z = c.zip; if (ze) ze.value = c.zip; } D.city = locStr(); locSrc = D.city; }
    sayLoc();
  }
  function sayLoc() { var el = document.getElementById('i2locsay'); if (el) el.textContent = locSay(); }
  function locSet(k, v) { var r = locRaw(); r[k] = v; D.city = locStr(); locSrc = D.city; }
  /* answers for one field's module (finding 3: each field keeps its own set, so a field you left never leaks into the payload) */
  function modOf(k) { k = k || V.field || '_'; if (!plain(V.mod[k])) V.mod[k] = {}; return V.mod[k]; }
  /* every skill offered for the main field plus the also-open fields (no cap, so adding a field never cuts one) */
  function skillPool() { return uniq([].concat.apply([], fieldsAll().map(function (k) { return F[k].skills; }))); }
  function skillsPicked(kind) { var pool = skillPool(); return pool.filter(function (s) { return kind ? V.skills[s] === kind : !!V.skills[s]; }); }
  /* commute counts only once the slider was moved (finding 10): the live form left it blank, which the backend reads as 50 miles */
  function commuteSet() { return Number(V.commuteMin) > 0; }
  /* Old "Type of work" values (finding 10). The live form (/start/index.html OPT.types) only accepts:
       Office and admin, Customer service, Sales, Insurance, Payroll HR or finance, Healthcare admin or front desk, Nursing (RN or LPN),
       Healthcare support (CNA, medical assistant, techs, aides), Dental, IT and tech, Construction and skilled trades,
       Facilities and maintenance, Warehouse and logistics, Driving (CDL or delivery), Retail, Hospitality and food service,
       Education and school jobs, Government and civil service, Social and human services, Security, Other.
     Mapping from the new fields:
       clinical -> "Dental" only for a dental specialty (or, with no specialty answered, dental titles); physicians, PAs, therapists,
                   pharmacists and anything else -> "Other", with the specialty written out in the anythingElse summary line.
       legal    -> "Office and admin" for paralegal, legal assistant or contracts administration (the closest live value);
                   attorney or compliance -> "Other". No role answered -> "Office and admin". The role goes in the summary line.
       other    -> "Other", with the client's own description in the summary line.
       every other field -> its F[k].old list, unchanged. */
  var DENTAL = ['General dentistry', 'Pediatric dentistry', 'Orthodontics', 'Oral surgery', 'Endodontics', 'Periodontics', 'Prosthodontics'];
  function typesFor(k) {
    var m = plain(V.mod[k]) ? V.mod[k] : {};
    if (k === 'clinical') { var sp = m.specialty; if (sp) return [DENTAL.indexOf(sp) >= 0 ? 'Dental' : 'Other']; return [titleList().some(function (t) { return /\bdent(al|ist)/i.test(t); }) ? 'Dental' : 'Other']; }
    if (k === 'legal') { var r = arr(m.role); if (!r.length) return ['Office and admin']; var o = []; if (r.some(function (x) { return /Paralegal|Legal assistant|Contracts/.test(x); })) o.push('Office and admin'); if (r.some(function (x) { return /Attorney|Compliance/.test(x); })) o.push('Other'); return o; }
    return F[k].old;
  }
  function typesOld() { return uniq([].concat.apply([], fieldsAll().map(typesFor))); }
  /* words for the summary line, so "Other" never arrives without a description */
  function typesNote() {
    return fieldsAll().map(function (k) {
      var m = plain(V.mod[k]) ? V.mod[k] : {};
      if (k === 'other') return String(m.describe || '').trim() ? 'In their words: ' + String(m.describe).trim() : '';
      if (k === 'clinical' && typesFor(k).indexOf('Other') >= 0) return F[k].t + (m.specialty ? ' (' + m.specialty + ')' : '');
      if (k === 'legal') return F[k].t + (arr(m.role).length ? ' (' + arr(m.role).join(', ') + ')' : '');
      return '';
    }).filter(String).join('; ');
  }
  /* Old "Full-time or part-time" (finding 10). Live values: Full-time only, Part-time only, Either. There is no contract value, so
     Contract or Temp-to-hire with neither Full-time nor Part-time sends "Either" (no hours limit), Per diem alone sends
     "Part-time only", and the summary line spells out the exact kinds picked. */
  function hoursOld() {
    var et = arr(V.empTypes), ft = et.indexOf('Full-time') >= 0, pt = et.indexOf('Part-time') >= 0;
    if (ft && !pt) return 'Full-time only'; if (pt && !ft) return 'Part-time only';
    if (!ft && !pt && et.length === 1 && et[0] === 'Per diem') return 'Part-time only';
    return 'Either';
  }
  function commuteOld(m) { m = Number(m); if (!m) return ''; if (m <= 15) return 'Up to 15 min'; if (m <= 30) return 'Up to 30 min'; if (m <= 45) return 'Up to 45 min'; if (m <= 60) return 'Up to 1 hour'; if (m < 120) return '1 hour or more'; return 'Any distance'; }
  function payAimOld(y) { if (!(y > 0)) return ''; if (y < 40000) return 'Under $40,000'; if (y < 50000) return '$40,000 to $50,000'; if (y < 60000) return '$50,000 to $60,000'; if (y < 75000) return '$60,000 to $75,000'; if (y < 90000) return '$75,000 to $90,000'; return '$90,000 or more'; }
  function dealList() { return DEAL.filter(function (c) { return V.deal[c.k] === 'no'; }).map(function (c) { return c.k; }); }
  function titleList() { return uniq(arr(V.titles).map(function (s) { return String(s).trim(); }).filter(String)); }

  /* ---------------- resume reading (on this device only): assets/resume-read.js, shared with the portal ---------------- */
  /* review L7: if resume-read.js did not load, the form still works without reading the resume (as when pdf.js failed to load) */
  var RR = window.SPResume || {};
  var fileText = typeof RR.fileText === 'function' ? RR.fileText : function () { return Promise.reject(new Error('reader')); };
  var parseResume = typeof RR.parse === 'function' ? RR.parse : function () { return {}; };
  window.__i2parse = parseResume; /* for tests */

  /* ---------------- screens ---------------- */
  /* r46: the form opens with the search itself (no name, no contact details), then asks where to send matches, then the rest.
     The screens are still defined below in their old order and keep their ids; ORDER (after the last add) puts them in the new
     one and gives each its stop. The five stops are renamed to fit. */
  var STOPS = ['Welcome', 'Your search', 'You', 'The details', 'Your story'], SHORT = ['Start', 'Search', 'You', 'Details', 'Story'];
  var CHEER = ['', 'That is the search itself. Next, where to send your matches.', 'Thank you. Next, the details of the work you want.', 'Last part: your story.', ''];
  /* A screen: id, stop (0-4), show() (optional), html(), need() returns missing keys, auto (single-tap screens move on by themselves). */
  var S = [];
  function add(s) { S.push(s); }

  add({ id: 'welcome', stop: 0, bare: 1, html: function () {
    var resume = D._saved && D.name ? '<p class="i2-note">Welcome back, ' + esc(String(D.name).split(' ')[0]) + '. Your answers are saved on this device, so you can pick up where you left off.</p>' : '';
    return '<div class="i2-hi"><img class="i2-face i2-mark" src="' + esc(MARK) + '" alt="" width="88" height="88" decoding="async"><div><p class="i2-k">Steady Path Careers</p><h2 class="i2-h">Hi, welcome.</h2><p class="i2-p">About 15 minutes. Most of it is tapping. You can stop anytime and pick up later.</p></div></div>' +
      '<ul class="i2-facts"><li>' + icon('spark', 'ic sm') + '<span>Free for 14 days. No card. Then $99 a month only if you choose to continue.</span></li><li>' + icon('shield', 'ic sm') + '<span>We never apply for you, log in as you, or contact employers.</span></li><li>' + icon('shield', 'ic sm') + '<span>We never sell your answers. Nothing goes to an employer unless you send it yourself.</span></li><li>' + icon('clip', 'ic sm') + '<span>What happens next: we go through your answers within 2 business days and email you. Matches show up in your portal.</span></li></ul>' +
      '<p class="i2-note i2-saves">Your answers save on this phone or computer as you go. Until you tap Send or ask for a finish-later link, the only things this form sends to Steady Path are which screen you are on and the kind of work you pick, with a random ID and no name. Visits to this page are counted as our Privacy page describes.</p>' + resume +
      (PREVIEW ? '<p class="i2-warn"><b>Preview.</b> This version sends nothing. At the end you will see exactly what it would send.</p>' : '');
  }, next: "Let's go", after: '<p class="i2-talk">Want to talk to a person first? Call or text <a href="tel:+17327590008">(732) 759-0008</a>.</p>' });
  add({ id: 'referred', stop: 0, html: function () { return h('Did someone send you our way?', 'Optional. It helps us thank them.') + inp('referred', 'Their name', 'text', { ph: 'First and last name', ac: 'off', cap: 'words' }); }, skip: 1 });

  add({ id: 'contact', stop: 1, need: ['name', 'email', 'phone'], html: function () {
    /* r46: the phone stays required, because the live API (v1.45 writeIntake_) refuses a submission without one */
    return h('Where should we send your matches?', 'Your email is how you sign in. We call or text only about your search. We never sell your details. Nothing goes to an employer unless you send it yourself.') +
      inp('name', 'First and last name, as it should appear on your resume', 'text', { ac: 'name', req: 1, cap: 'words' }) +
      inp('email', 'Email you check daily', 'email', { ac: 'email', req: 1, im: 'email' }) +
      inp('phone', 'Phone', 'tel', { ac: 'tel', req: 1, im: 'tel', ph: '732-555-0123', help: 'Why we ask: so a person can reach you if a question about your search needs a quick answer.' });
  } });
  add({ id: 'reach', stop: 1, need: ['contactBy'], html: function () { return h('Best way to reach you?', '') + chips('contactBy', '', O.contactBy, { one: 1 }) + chips('times', 'Best times (optional)', O.times, {}); } });
  add({ id: 'where', stop: 1, need: ['city', 'locBad', 'locMismatch', 'locComma', 'locState', 'locZip', 'locConfirm'], html: function () {
    var l = locRaw();
    return h('Where do you live?', 'Your town and state. We search for jobs near here.') +
      '<div class="i2-loc"><div class="q i2-loct" id="q_f_city"><label class="lab" for="f_city">Town or city <span class="req" aria-hidden="true">*</span></label><input id="f_city" data-loc="t" type="text" aria-required="true" autocomplete="address-level2" autocapitalize="words" spellcheck="false" value="' + esc(l.t) + '"></div>' +
      '<div class="q" id="q_f_locState"><label class="lab" for="f_locState">State <span class="req" aria-hidden="true">*</span></label><select id="f_locState" data-loc="s" aria-required="true" autocomplete="address-level1"><option value="">Pick one</option>' + STATES.map(function (x) { return '<option value="' + x[0] + '"' + (l.s === x[0] ? ' selected' : '') + '>' + esc(x[1]) + '</option>'; }).join('') + '</select></div>' +
      '<div class="q" id="q_f_locZip"><label class="lab" for="f_locZip">ZIP (optional)</label><input id="f_locZip" data-loc="z" type="text" inputmode="numeric" autocomplete="postal-code" autocapitalize="off" maxlength="10" value="' + esc(l.z) + '"></div></div>' +
      '<p class="i2-note" id="i2locsay" aria-live="polite">' + esc(locSay()) + '</p>' +
      '<p class="i2-note" id="i2nonus"' + (nonUS(l.t) ? '' : ' hidden') + '>Steady Path Careers works with job seekers in the United States right now.</p>' +
      chips('relocating', 'Moving to New Jersey or New York?', O.relocating, { one: 1 }) + (/^Yes/.test(D.relocating || '') ? inp('moveWhen', 'When, and to what town or area?', 'text', { ph: 'March 2027, Jersey City or Hoboken' }) : '');
  } });
  add({ id: 'resume', stop: 1, html: function () {
    var st = parsing ? '<p class="i2-reading" role="status"><span class="i2-dots" aria-hidden="true"><i></i><i></i><i></i></span>Reading your resume…</p>' :
      file && parsed && readOk ? '<p class="i2-okline" role="status">' + icon('shield', 'ic sm') + 'Read it. Next, you will check what we found.</p>' :
      file && parsed ? '<p class="i2-okline" role="status">' + icon('clip', 'ic sm') + 'Your file is attached. We could not read it on this device, so next you will fill in a few details yourself.</p>' : '';
    return h('Your resume (we need it to start your search)', 'PDF, Word (.docx or .doc), .rtf or .txt, up to 10 MB. It is read right here on your device to fill in the next screen. Any version is fine.') +
      '<label class="i2-drop" id="i2drop"><input type="file" id="i2file" accept=".pdf,.doc,.docx,.rtf,.txt"><span class="i2-dropin">' + icon('clip', 'ic') +
      '<b>' + (file ? esc(file.name) : D.resumeName ? 'Attach ' + esc(D.resumeName) + ' again' : 'Tap to choose a file') + '</b><span>' + (file ? 'Tap to change it' : 'or drag it here') + '</span></span></label>' + st +
      '<button type="button" class="i2-link" data-act="noresume">No resume? No problem. Answer a few questions instead.</button>';
  }, nextLabel: function () { return file ? 'Continue' : 'Skip for now'; } });
  /* shown after a file, after "No resume", and after a reload that lost the file but kept the answers (finding 8) */
  add({ id: 'confirm', stop: 1, show: function () { return !!(file || V.noResume || D.resumeName); }, need: function () {
    /* r41 (m9): with no resume, we need at least a most recent job title or one line of work history to build from */
    return V.noResume && !String(D.jobNowTitle || '').trim() && !String(D.history || '').trim() ? ['jobNowTitle'] : [];
  }, html: function () {
    var p = parsed || {};
    var lead = V.noResume ? h('A few quick questions instead', 'We will build your resume from these. Please give us at least your most recent job title or one line of work history. You can add more later.') :
      parsing ? h('Still reading your resume', 'This takes a few seconds. The boxes below fill in when it finishes. Anything you type stays as you typed it.') +
        '<p class="i2-reading" role="status"><span class="i2-dots" aria-hidden="true"><i></i><i></i><i></i></span>Still reading your resume…</p>' :
      lostResume() ? h('Check your work details', 'Your answers are saved, but your resume file did not carry over when this page was reloaded or reopened. Tap Back to attach it again, or keep going. Before you send, we will ask you to attach it again or to send without it.') :
      h('Here is what we found', p.title || p.employer || D.jobNowTitle ? 'Check each one. Change anything we got wrong.' : 'We could not read much from that file. Please fill these in.');
    return lead + '<div class="i2-two">' + inp('jobNowTitle', 'Current or most recent job title', 'text', { ph: 'Business Operations Analyst', ac: 'organization-title', cap: 'words' }) + inp('jobNowEmployer', 'Employer', 'text', { ph: 'AT&T', ac: 'organization', cap: 'words' }) + '</div>' +
      chips('stillThere', 'Still in that job?', O.yesno, { one: 1 }) + (D.stillThere === 'No' ? inp('endedOn', 'Month and year it ended', 'text', { ph: 'September 2026' }) : '') +
      inp('years', 'Years of work experience', 'text', { im: 'numeric', ac: 'off', ph: '8' }) +
      inp('licenses', 'Licenses and certifications: exact name, state, active or expired', 'area', { help: 'Only ones you hold, written exactly as issued.' }) +
      (V.noResume ? inp('history', 'Your work history: employer, title, dates, what you did', 'area', { ph: 'Comfort Dental, General Dentist, Nov 2024 to Mar 2025…' }) : '');
  } });
  add({ id: 'edu', stop: 1, need: ['education'], html: function () { return h('Highest education to show', 'We use this on your resume and to skip jobs that need a degree you do not want shown.') + chips('education', 'Your highest education', O.education, { one: 1, req: 1 }) + inp('school', 'School or program, and years if you want them shown (optional)', 'text', { cap: 'words' }); } });
  add({ id: 'linkedin', stop: 1, html: function () {
    return h('Your LinkedIn', 'Optional. Recruiters check it, so it should match your resume.') + inp('linkedin', 'LinkedIn profile link', 'url', { ph: 'https://www.linkedin.com/in/…', im: 'url', ac: 'url' }) +
      toggle('linkedinMakeover', 'I am interested in a LinkedIn makeover too', 'Just tells us you are interested. Nothing is added or charged.');
  } });
  add({ id: 'situation', stop: 1, auto: 1, need: ['v2.situation'], html: function () { return h('Which fits you best right now?', 'No judgment. It helps us pitch you the right way.') + cards('v2.situation', O.situation); } });
  add({ id: 'urgency', stop: 1, html: function () {
    var set0 = O.urgency.indexOf(V.urgency) >= 0, u = set0 ? O.urgency.indexOf(V.urgency) : 1;
    return h('How soon do you need something?', 'Both questions are optional.') +
      '<div class="q"><label class="lab" for="i2urg">' + esc(set0 ? O.urgency[u] : 'Slide to choose') + '</label><input type="range" id="i2urg" min="0" max="3" step="1" value="' + u + '" data-range="urgency" aria-valuetext="' + esc(set0 ? O.urgency[u] : 'Not chosen') + '"><div class="i2-ends"><span>As soon as possible</span><span>Taking my time</span></div></div>' +
      chips('start', 'Earliest start date (optional)', O.start, { one: 1 });
  } });
  add({ id: 'auth', stop: 1, need: ['workAuth', 'sponsorship'], html: function () {
    return h('Two questions employers always ask', 'Your answers help us pick jobs that fit.') + chips('workAuth', 'Are you legally authorized to work in the United States?', O.workAuth, { one: 1, req: 1 }) +
      chips('sponsorship', 'Will you now or in the future need visa sponsorship?', O.sponsorship, { one: 1, req: 1 });
  } });

  add({ id: 'field', stop: 2, need: ['v2.field'], html: function () {
    return h('What field are you in?', 'Pick your main field. Then, if you like, up to two more you are open to.') +
      '<div class="i2-tiles" id="g_f_v2_field" role="radiogroup" aria-label="Main field">' + FIELDS.map(function (k) { var f = F[k], on = V.field === k; return '<button type="button" class="i2-tile' + (on ? ' on' : '') + '" role="radio" aria-checked="' + on + '" data-tile="' + k + '">' + icon(f.ic, 'ic lg') + '<b>' + esc(f.t) + '</b><span>' + esc(f.s) + '</span></button>'; }).join('') + '</div>' +
      (V.field ? '<div class="q"><div class="lab" id="l_also">Also open to (up to two, optional)</div><div class="chips" role="group" aria-labelledby="l_also">' + FIELDS.filter(function (k) { return k !== V.field && k !== 'other'; }).map(function (k) { var on = arr(V.alsoOpen).indexOf(k) >= 0, full = !on && arr(V.alsoOpen).length >= 2; return '<label' + (full ? ' class="off"' : '') + '><input type="checkbox" data-also="' + k + '"' + (on ? ' checked' : '') + (full ? ' disabled' : '') + '>' + esc(F[k].t) + '</label>'; }).join('') + '</div></div>' : '');
  } });
  /* module screens: up to 4 per field; only the main field's module runs */
  for (var mi = 0; mi < 4; mi++) (function (mi) {
    add({ id: 'mod' + mi, stop: 2, show: function () { var f = field(); return !!(f && f.mod[mi]); }, need: function () {
      var f = field(); if (!f || !f.mod[mi]) return [];
      return V.field === 'other' ? (String(modOf().describe || '').trim() ? [] : ['v2.mod.describe']) : [];
    }, html: function () {
      var f = field(), qs = f.mod[mi];
      return h(mi === 0 ? f.t : f.t + ', continued', mi === 0 ? 'A few questions just for your field.' : '') + qs.map(function (q) {
        var k = 'v2.mod.' + q[0];
        if (q[2] === 'text' || q[2] === 'area') return inp(k, q[1], q[2] === 'area' ? 'area' : 'text', { help: q[4] });
        return chips(k, q[1], q[3], { one: q[2] === 'one' });
      }).join('');
    } });
  })(mi);
  add({ id: 'titles', stop: 2, need: ['v2.titles'], html: function () {
    var sug = uniq([].concat.apply([], fieldsAll().map(function (k) { return F[k].titles; }))).slice(0, 14);
    var on = titleList();
    return h('Job titles to search for', 'Pick at least 2, up to 5. Add your own if they are missing.') +
      '<div class="chips" id="g_f_v2_titles" role="group" aria-label="Suggested titles">' + uniq(sug.concat(on)).map(function (t) { var c = on.indexOf(t) >= 0, full = !c && on.length >= 5; return '<label' + (full ? ' class="off"' : '') + '><input type="checkbox" data-title="' + esc(t) + '"' + (c ? ' checked' : '') + (full ? ' disabled' : '') + '>' + esc(t) + '</label>'; }).join('') + '</div>' +
      addOwn('title', 'Add a title', 'Payroll Analyst') + '<p class="i2-count" aria-live="polite">' + on.length + ' of 5 picked' + (on.length < 2 ? ', pick at least 2' : '') + '</p>';
  } });
  add({ id: 'seniority', stop: 2, auto: 1, need: ['v2.seniority'], html: function () { return h('What level are you aiming for?', '') + cards('v2.seniority', O.seniority); } });
  add({ id: 'skills', stop: 2, show: function () { return fieldsAll().some(function (k) { return F[k].skills.length; }); }, html: function () {
    var sk = skillPool();
    return h('Your skills', 'Tap once for a skill you have and want to use. Tap again if it is a must-have in your next job. A third tap clears it.') +
      '<div class="i2-skills">' + sk.map(function (s) { var st = V.skills[s] || ''; return '<button type="button" class="i2-skill ' + st + '" data-skill="' + esc(s) + '" aria-pressed="' + (st ? 'true' : 'false') + '">' + esc(s) + '<em>' + (st === 'must' ? 'Must-have' : st === 'nice' ? 'Have it' : '') + '</em></button>'; }).join('') + '</div>';
  } });
  add({ id: 'software', stop: 2, html: function () { return h('Software you have really used', 'Not just seen. These go on your resume only if you pick them.') + chips('v2.software', '', O.software, {}) + inp('softwareOther', 'Other software (optional)', 'text'); } });

  add({ id: 'pay', stop: 3, need: ['v2.payFloor'], html: function () {
    var hr = V.payUnit === 'Hourly';
    return h('Pay', 'We skip jobs whose posted pay tops out below your floor. If a job doesn\'t post pay, we don\'t send it.') +
      '<div class="i2-seg" role="radiogroup" aria-label="Pay type">' + ['Yearly', 'Hourly'].map(function (u) { var on = (V.payUnit || 'Yearly') === u; return '<button type="button" role="radio" aria-checked="' + on + '" class="' + (on ? 'on' : '') + '" data-unit="' + u + '">' + u + '</button>'; }).join('') + '</div>' +
      '<div class="i2-two">' + inp('v2.payFloor', hr ? 'Lowest hourly pay you would accept' : 'Lowest yearly pay you would accept', 'text', { req: 1, im: 'text', ac: 'off', cap: 'off', help: hr ? 'Like 28 or 28/hr.' : 'Like 65000, 65k or 30/hr.' }) +
        inp('v2.payTarget', hr ? 'Hourly pay you are aiming for' : 'Pay you are aiming for', 'text', { im: 'text', ac: 'off', cap: 'off' }) + '</div>' +
      '<p class="i2-note" id="i2payok" aria-live="polite">' + esc(payLine()) + '</p>' +
      '<p class="i2-why"><b>Why we ask:</b> We use this to filter jobs, never to share. Employers do not see it.</p>' +
      inp('v2.currentPay', 'Current or last pay (optional, for negotiation prep)', 'text', { im: 'text', ac: 'off', cap: 'off', ph: hr ? '25 an hour' : '72000' });
  } });
  add({ id: 'setting', stop: 3, need: ['v2.settingsPick'], html: function () {
    return h('Where do you want to work?', 'Pick any that work for you.') + cards('v2.settingsPick', O.settings, { many: 1 }) +
      chips('v2.travel', 'Travel', O.travel, { one: 1 }) + (remoteOnly() ? '' : chips('nycHybrid', 'Open to a hybrid job in New York City, 2 to 3 days a week?', O.nycHybrid, { one: 1 }));
  } });
  add({ id: 'commute', stop: 3, show: function () { return !remoteOnly(); }, html: function () {
    var on = commuteSet(), m = on ? Number(V.commuteMin) : 45, lab = !on ? 'Slide to choose your longest commute' : m >= 120 ? 'Any distance' : m + ' minutes each way';
    /* h() escapes, so the city goes in raw (finding 12: it was escaped twice) */
    return h('Your commute', 'From ' + (D.city || 'home') + '. Optional. If you skip it, we use about 50 miles.') +
      '<div class="q"><label class="lab" for="i2com">' + esc(lab) + '</label><input type="range" id="i2com" min="15" max="120" step="15" value="' + m + '" data-range="commuteMin" aria-valuetext="' + esc(on ? lab : 'Not chosen') + '"><div class="i2-ends"><span>15 min</span><span>Any distance</span></div></div>' +
      chips('v2.getThere', 'How do you get to work?', O.getThere, { one: 1 }) +
      (/^Yes/.test(D.relocating || '') ? inp('v2.relocateAreas', 'Areas you are moving to', 'text', { ph: 'Jersey City, Hoboken' }) : '');
  } });
  add({ id: 'schedule', stop: 3, need: ['v2.empTypes'], html: function () {
    var hideShifts = remoteOnly() && DESK.indexOf(V.field) >= 0;
    return h('Your schedule', '') + chips('v2.empTypes', 'Kinds of work', O.empTypes, {}) + (hideShifts ? '' : chips('v2.shifts', 'Shifts you CAN work', O.shifts, {}));
  } });
  add({ id: 'standout', stop: 3, html: function () { return h('What makes a job stand out?', 'Select all that apply. Pay is covered already.') + chips('v2.standOut', '', O.standOut, {}) + inp('standOutOther', 'Anything else? (optional)', 'text', { ph: 'A mentor, free parking, a guaranteed daily rate' }); } });
  add({ id: 'rank', stop: 3, show: function () { return arr(V.standOut).length >= 2; }, html: function () {
    syncRank(); var r = V.rank;
    return h('Rank your top ' + Math.min(3, r.length), 'Drag to reorder, or use the arrows. The top one counts most when we rank your matches.') +
      '<ol class="i2-rank" id="i2rank">' + r.map(function (x, i) { return '<li draggable="true" data-r="' + i + '"><span class="i2-n">' + (i + 1) + '</span><span class="i2-rt">' + esc(x) + '</span><span class="i2-rb"><button type="button" data-up="' + i + '" aria-label="Move ' + esc(x) + ' up"' + (i ? '' : ' disabled') + '>&uarr;</button><button type="button" data-down="' + i + '" aria-label="Move ' + esc(x) + ' down"' + (i < r.length - 1 ? '' : ' disabled') + '>&darr;</button></span></li>'; }).join('') + '</ol>' +
      (arr(V.standOut).length > 3 ? '<p class="i2-note">Want a different top 3? Tap one below to swap it in.</p><div class="chips">' + arr(V.standOut).filter(function (x) { return r.indexOf(x) < 0; }).map(function (x) { return '<button type="button" class="i2-chipbtn" data-swap="' + esc(x) + '">' + esc(x) + '</button>'; }).join('') + '</div>' : '');
  } });
  add({ id: 'companies', stop: 3, html: function () {
    return h('Kinds of employers', 'Pick any you like.') + chips('v2.companyTypes', '', O.companyTypes, {}) +
      '<div class="q"><div class="lab">Dream employers (optional)</div>' + tags('dream') + addOwn('dream', 'Add an employer', 'Northwell Health') + '</div>' +
      '<div class="q"><div class="lab">Employers to skip (optional)</div><div class="help">A past employer, or anywhere you would rather not go. <b>Why we ask:</b> We never send you their jobs or contact them.</div>' + tags('avoid') + addOwn('avoid', 'Add an employer to skip', 'Company name') + '</div>';
  } });
  add({ id: 'deal', stop: 3, html: function () {
    var left = DEAL.filter(function (c) { return !V.deal[c.k]; }), c = left[0];
    var done = DEAL.length - left.length;
    return h('Deal-breakers', 'Swipe left on anything that rules a job out. Swipe right if it is fine. Or use the buttons.') +
      '<div class="i2-deck" aria-live="polite">' + (c ? '<div class="i2-card" id="i2card" data-deal="' + esc(c.k) + '" tabindex="0" aria-label="' + esc(c.k) + '. Press the left arrow for deal-breaker, right arrow for fine."><b>' + esc(c.k) + '</b><span>' + esc(c.d) + '</span><i class="i2-stamp no">Deal-breaker</i><i class="i2-stamp ok">Fine</i></div>' :
        '<div class="i2-card done" id="i2done" tabindex="-1"><b>All sorted</b><span>' + (dealList().length ? 'Ruled out: ' + esc(dealList().join(', ')) : 'Nothing ruled out.') + '</span></div>') + '</div>' +
      (c ? '<div class="i2-deckbtns"><button type="button" class="btn ghost" data-deal-ans="no" aria-label="Deal-breaker">&larr; Rules it out</button><span class="i2-count">' + (done + 1) + ' of ' + DEAL.length + '</span><button type="button" class="btn ghost" data-deal-ans="ok" aria-label="Fine">Fine &rarr;</button></div>' :
        '<button type="button" class="i2-link" data-act="dealreset">Start the cards over</button>') +
      (done ? '<button type="button" class="i2-link" data-act="dealundo">Undo last card</button>' : '') +
      inp('notWantOther', 'Anything else that rules a job out? (optional)', 'text');
  } });
  add({ id: 'style', stop: 3, html: function () {
    return h('This or that?', 'One tap each. Pick the one that sounds more like you, or skip.') + STYLE.map(function (p, i) {
      return '<div class="i2-pair" role="radiogroup" aria-label="' + esc(p[0] + ' or ' + p[1]) + '">' + p.map(function (x) { var on = V.style[i] === x; return '<button type="button" role="radio" aria-checked="' + on + '" class="' + (on ? 'on' : '') + '" data-style="' + i + '" data-v="' + esc(x) + '">' + esc(x) + '</button>'; }).join('<span>or</span>') + '</div>';
    }).join('');
  } });

  add({ id: 'strengths', stop: 4, html: function () {
    var pool = uniq(STRENGTHS.concat.apply(STRENGTHS, fieldsAll().map(function (k) { return F[k].str; })).concat(arr(V.strengthsOwn)));
    var on = arr(V.strengths), ownN = arr(V.strengthsOwn).length;
    return h('Your top strengths', 'Pick up to five.') + '<div class="chips" role="group" aria-label="Strengths">' + pool.map(function (s) { var c = on.indexOf(s) >= 0, full = !c && on.length >= 5, mine = arr(V.strengthsOwn).indexOf(s) >= 0;
        return '<span class="i2-ownchip"><label' + (full ? ' class="off"' : '') + '><input type="checkbox" data-strength="' + esc(s) + '"' + (c ? ' checked' : '') + (full ? ' disabled' : '') + '>' + esc(s) + '</label>' +
          (mine ? '<button type="button" class="i2-link i2-rm" data-rmown="' + esc(s) + '" aria-label="Remove ' + esc(s) + '">Remove</button>' : '') + '</span>'; }).join('') + '</div>' +
      (ownN >= OWN_MAX ? '<p class="i2-count" id="i2ownfull" aria-live="polite">You have added ' + OWN_MAX + ' of your own, the most this list holds. Tap Remove next to one you added to make room for another.</p>' :
        addOwn('strength', 'Add your own', 'Bilingual: Spanish') + '<p class="i2-count" aria-live="polite">' + ownN + ' of ' + OWN_MAX + ' of your own added</p>');
  } });
  /* a proudest win or numbers: either one is enough */
  add({ id: 'win', stop: 4, need: function () { return blank(V.proudestWin) && blank(D.numbers) ? ['v2.proudestWin'] : []; }, html: function () {
    return h('Your proudest win at work', 'One or two sentences. Numbers help a lot. For example: "Grew my territory 30%" or "Trained 12 new hires." Fill in at least one of the two boxes.') +
      inp('v2.proudestWin', 'Your proudest win', 'area', { voice: 1 }) +
      inp('numbers', 'Any other numbers worth showing? People, accounts, dollars, volume', 'area', { ph: 'Payroll for about 3,000 employees in 6 states, biweekly' });
  } });
  /* the public answer first (used only in application answers and interview prep), then the private box (never used on documents) */
  add({ id: 'why', stop: 4, need: ['v2.whyShare'], html: function () {
    return h('Why are you looking for a new job?', 'Employers often ask this. Write one or two sentences we can use in your applications and interview prep. Keep it short and positive.') +
      inp('v2.whyShare', 'Your answer for applications and interviews', 'area', { req: 1, max: WHY_MAX }) +
      inp('v2.whyLooking', 'Anything else about why you are looking? (private, optional)', 'area', { help: 'Only Steady Path Careers sees this. It is never used on your documents or shared with employers.' });
  } });
  add({ id: 'know', stop: 4, need: function () { return D.gaps === 'Yes' ? ['gapWords'] : []; }, html: function () {
    return h('Anything we should know?', 'All optional, except how to describe a gap if you have one. Each question says who sees your answer.') +
      chips('gaps', 'Any gaps of 3 months or more in your work history?', O.yesno, { one: 1, help: 'Employers do not see this answer.' }) + (D.gaps === 'Yes' ? inp('gapWords', 'How do you want the gap described? (your words)', 'area', { req: 1, help: 'Steady Path Careers uses your words in your documents and suggested answers when a gap comes up. We use your words, not ours.' }) : '') +
      inp('v2.accommodations', 'Anything we should plan around? (private, optional)', 'text', { help: 'Private. Only Steady Path Careers sees this, and it is never used on your documents or shared with employers. For example: schedule needs or a workplace accommodation.' }) +
      inp('neverMention', 'Anything you do NOT want mentioned anywhere', 'area', { help: 'Employers never see this. It is a hard rule: every document is checked against it.' }) +
      chips('privateSearch', 'Should your search stay private?', O.privateSearch, { one: 1, help: 'Private means we search job postings only, never public job-board profiles.' }) +
      inp('anythingElse', 'Anything else (optional)', 'area', { help: 'Steady Path Careers reads this to help with your search.' });
  } });
  add({ id: 'docs', stop: 4, html: function () { return h('How should your documents sound?', '') + chips('v2.resumeStyle', 'Resume style', O.resumeStyle, { one: 1 }) + chips('v2.coverTone', 'Cover letter tone', O.coverTone, { one: 1 }); } });
  add({ id: 'review', stop: 4, html: function () { return h('Check your answers', 'Tap Edit on anything you want to change.') + review(); } });
  add({ id: 'confirmSend', stop: 4, need: ['agreeAdult', 'agreeTrue', 'agreeTrial', 'signature'], html: function () {
    return h('Confirm and send', 'Last step.') + reattach(true) +
      '<label class="i2-agree" id="a_agreeAdult"><input type="checkbox" data-b="agreeAdult"' + (D.agreeAdult ? ' checked' : '') + '>I\'m 18 or older.</label>' +
      '<label class="i2-agree" id="a_agreeTrue"><input type="checkbox" data-b="agreeTrue"' + (D.agreeTrue ? ' checked' : '') + '>Everything I entered is true. I understand nothing goes on a document unless I said it is true, and that I approve every document before it is used.</label>' +
      '<label class="i2-agree" id="a_agreeTrial"><input type="checkbox" data-b="agreeTrial"' + (D.agreeTrial ? ' checked' : '') + '><span>I understand the pilot is free, that I submit all applications myself, and that no job, interview or pay is promised. I agree to the <a href="/terms/" target="_blank" rel="noopener">Terms of Service</a> and <a href="/privacy/" target="_blank" rel="noopener">Privacy Policy</a>.</span></label>' +
      '<label class="i2-agree"><input type="checkbox" data-b2="textOk"' + (V.textOk ? ' checked' : '') + '><span>Optional: you may text me about my search at the number I gave. Message and data rates may apply. Reply STOP anytime.</span></label>' +
      inp('signature', 'Type your name as a signature', 'text', { req: 1, ac: 'off', cap: 'words' }) +
      '<div class="hp" aria-hidden="true"><label>Website<input tabindex="-1" autocomplete="off" data-k="website"></label></div>';
  }, next: function () { return PREVIEW ? 'See what would be sent' : (busy ? 'Sending…' : 'Send my intake'); } });

  /* r46: the order people see. OLD_IDS is the order drafts were saved under before r46 (their _at is an index into it). */
  var OLD_IDS = S.map(function (x) { return x.id; });
  var ORDER = [
    ['welcome', 0],
    ['situation', 1], ['field', 1], ['titles', 1], ['seniority', 1], ['pay', 1], ['setting', 1],
    ['contact', 2], ['reach', 2], ['where', 2], ['commute', 2] /* it says "From <your town>", so it follows the town */, ['resume', 2], ['confirm', 2], ['edu', 2], ['linkedin', 2], ['urgency', 2], ['auth', 2],
    ['mod0', 3], ['mod1', 3], ['mod2', 3], ['mod3', 3], ['skills', 3], ['software', 3], ['schedule', 3], ['standout', 3], ['rank', 3], ['companies', 3], ['deal', 3], ['style', 3],
    ['strengths', 4], ['win', 4], ['why', 4], ['know', 4], ['docs', 4], ['referred', 4], ['review', 4], ['confirmSend', 4]
  ];
  (function () {
    var by = {}; S.forEach(function (x) { by[x.id] = x; });
    if (ORDER.length !== S.length || ORDER.some(function (o) { return !by[o[0]]; })) return; /* a screen was added or renamed without updating ORDER: keep the old order whole */
    S = ORDER.map(function (o) { by[o[0]].stop = o[1]; return by[o[0]]; });
  })();
  /* A saved place (_at) is always written as the screen's index in the OLD order (OLD_IDS), and read back by screen id. So a
     draft saved by this form opens on the same screen in a page still running the older script (a cached copy during an
     update), and a draft saved by the older script opens on the same screen here; the same holds for finish-later links,
     where the backend keeps _at as a plain number. startAt() then stops at the first screen with a missing required answer,
     so an old draft never skips the questions that now come first. (A value of 100 or more is 100 + the new-order index, a
     form this script wrote briefly before release; it is still read.) */
  function atToCur(at) {
    at = Number(at); if (!(at >= 0)) return 0;
    if (at >= 100) return Math.min(S.length - 1, Math.floor(at - 100));
    var id = OLD_IDS[Math.floor(at)]; if (!id) return 0;
    for (var i = 0; i < S.length; i++) if (S[i].id === id) return i;
    return 0;
  }
  function curToAt(i) { var k = S[i] ? OLD_IDS.indexOf(S[i].id) : -1; return k < 0 ? 0 : k; }
  cur = atToCur(D._at);

  /* ---------------- small builders ---------------- */
  function h(t, s) { return '<h2 class="i2-h">' + esc(t) + '</h2>' + (s ? '<p class="i2-p">' + esc(s) + '</p>' : ''); }
  function get(k) { if (k.indexOf('v2.mod.') === 0) return modOf()[k.slice(7)]; if (k.indexOf('v2.') === 0) return V[k.slice(3)]; return D[k]; }
  function set(k, v) { if (k.indexOf('v2.mod.') === 0) modOf()[k.slice(7)] = v; else if (k.indexOf('v2.') === 0) V[k.slice(3)] = v; else D[k] = v; }
  function idOf(k) { return 'f_' + k.replace(/\W/g, '_'); }
  function inp(k, label, type, o) {
    o = o || {}; var id = idOf(k), v = get(k) == null ? '' : get(k);
    var lab = label ? '<label class="lab" for="' + id + '">' + esc(label) + (o.req ? ' <span class="req" aria-hidden="true">*</span>' : '') + '</label>' : '';
    var help = o.help ? '<div class="help" id="' + id + '_h">' + esc(o.help) + '</div>' : '';
    /* o.max: a character limit, shown under the box as "N of max characters" (read with the box, not announced on every key) */
    var cnt = o.max ? '<p class="i2-count" id="' + id + '_n">' + charCount(v, o.max) + '</p>' : '';
    var ds = [o.help ? id + '_h' : '', o.max ? id + '_n' : ''].filter(String).join(' '), desc = ds ? ' aria-describedby="' + ds + '"' : '';
    var lim = o.max ? ' maxlength="' + o.max + '" data-max="' + o.max + '"' : '';
    var field = type === 'area' ? '<textarea id="' + id + '" data-k="' + k + '"' + desc + lim + (o.req ? ' aria-required="true"' : '') + (o.ph ? ' placeholder="' + esc(o.ph) + '"' : '') + '>' + esc(v) + '</textarea>'
      : '<input id="' + id + '" data-k="' + k + '" type="' + type + '"' + desc + (o.req ? ' aria-required="true"' : '') + (o.im ? ' inputmode="' + o.im + '"' : '') + (o.ac ? ' autocomplete="' + o.ac + '"' : '') + ' autocapitalize="' + (o.cap || (type === 'text' ? 'sentences' : 'off')) + '"' + (type !== 'text' || o.cap === 'words' || o.cap === 'off' ? ' spellcheck="false"' : '') + ' value="' + esc(v) + '"' + (o.ph ? ' placeholder="' + esc(o.ph) + '"' : '') + '>';
    var mic = o.voice && SR ? '<button type="button" class="i2-mic" data-mic="' + k + '" aria-label="Speak instead of typing">' + MIC + '<span>Speak</span></button>' : '';
    return '<div class="q" id="q_' + id + '">' + lab + help + field + cnt + mic + '</div>';
  }
  /* never "350 of 300": a longer value is shown whole and the person is asked to shorten it */
  function charCount(v, max) { var n = String(v == null ? '' : v).length; return n > max ? 'This is ' + (n - max) + ' characters over the limit of ' + max + '. Please shorten it before sending.' : n + ' of ' + max + ' characters'; }
  function blank(v) { return !String(v == null ? '' : v).trim(); }
  function chips(k, label, opts, o) {
    o = o || {}; var v = get(k), id = idOf(k), one = !!o.one;
    return '<div class="q" id="q_' + id + '">' + (label ? '<div class="lab" id="l_' + id + '">' + esc(label) + (o.req ? ' <span class="req" aria-hidden="true">*</span>' : '') + '</div>' : '') + (o.help ? '<div class="help">' + esc(o.help) + '</div>' : '') +
      '<div class="chips" id="g_' + id + '" role="' + (one ? 'radiogroup' : 'group') + '"' + (label ? ' aria-labelledby="l_' + id + '"' : '') + '>' +
      opts.map(function (x) { var on = one ? v === x : arr(v).indexOf(x) >= 0; return '<label><input type="' + (one ? 'radio' : 'checkbox') + '" name="' + id + '" data-c="' + k + '" value="' + esc(x) + '"' + (on ? ' checked' : '') + '>' + esc(x) + '</label>'; }).join('') + '</div></div>';
  }
  function cards(k, opts, o) {
    o = o || {}; var v = get(k), many = !!o.many;
    return '<div class="i2-cards" id="g_' + idOf(k) + '" role="' + (many ? 'group' : 'radiogroup') + '">' + opts.map(function (x) { var on = many ? arr(v).indexOf(x) >= 0 : v === x; return '<button type="button" class="i2-opt' + (on ? ' on' : '') + '" role="' + (many ? 'checkbox' : 'radio') + '" aria-checked="' + on + '" data-card="' + k + '" data-v="' + esc(x) + '"' + (many ? ' data-many="1"' : '') + '>' + esc(x) + '</button>'; }).join('') + '</div>';
  }
  function toggle(k, label, help) { var on = !!V[k]; return '<button type="button" class="i2-toggle' + (on ? ' on' : '') + '" role="switch" aria-checked="' + on + '" data-toggle="' + k + '"><span class="i2-sw" aria-hidden="true"></span><span><b>' + esc(label) + '</b>' + (help ? '<em>' + esc(help) + '</em>' : '') + '</span></button>'; }
  function addOwn(kind, label, ph) { var id = 'own_' + kind; return '<div class="i2-own"><label class="vh" for="' + id + '">' + esc(label) + '</label><input id="' + id + '" type="text" placeholder="' + esc(label + (ph ? ', like ' + ph : '')) + '" data-own="' + kind + '" maxlength="80"><button type="button" class="btn ghost" data-add="' + kind + '">Add</button></div>'; }
  function tags(k) { var a = arr(V[k]); return a.length ? '<div class="chips">' + a.map(function (x, i) { return '<button type="button" class="i2-chipbtn on" data-untag="' + k + '" data-i="' + i + '" aria-label="Remove ' + esc(x) + '">' + esc(x) + ' &times;</button>'; }).join('') + '</div>' : ''; }
  function syncRank() { var s = arr(V.standOut); V.rank = arr(V.rank).filter(function (x) { return s.indexOf(x) >= 0; }); s.forEach(function (x) { if (V.rank.length < 3 && V.rank.indexOf(x) < 0) V.rank.push(x); }); V.rank = V.rank.slice(0, 3); }

  /* voice to text (optional; only where the browser has it) */
  var SR = window.SpeechRecognition || window.webkitSpeechRecognition || null;
  var MIC = '<svg viewBox="0 0 24 24" class="ic sm" aria-hidden="true" focusable="false"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/></svg>';

  /* ---------------- profile strength ---------------- */
  /* r1: no longer shown to the client (it counted optional extras, so a complete intake read as 40%). Still sent as
     v2.profileStrength, which app.intake stores, so the operator keeps the same number. */
  function strength() {
    var checks = [!!file || !!String(D.history || '').trim(), !!String(D.linkedin || '').trim(), titleList().length >= 2, skillsPicked().length > 0,
      !!String(V.proudestWin || '').trim(), !!String(D.numbers || '').trim(), arr(V.strengths).length >= 3, arr(V.rank).length > 0,
      !!String(D.licenses || '').trim() || !!D.education, DEAL.every(function (c) { return V.deal[c.k]; })];
    return Math.round(100 * checks.filter(Boolean).length / checks.length);
  }

  /* ---------------- review ---------------- */
  function review() {
    var f = field(), rows = [
      [1, 'You', [D.name, D.email, D.phone, D.city, 'Reach by ' + (D.contactBy || '?'), V.situation, 'Start: ' + (D.start || '?'), 'Work authorization: ' + (D.workAuth || '?') + '; sponsorship: ' + (D.sponsorship || '?')]],
      [1, 'Your work so far', [(file ? 'Resume: ' + file.name : V.noResume ? 'No resume (we will build one)' : noFileOk ? 'No resume yet (you chose to send without it and upload it from your portal)' : lostResume() ? 'Resume: ' + D.resumeName + ' is NOT attached' : 'No resume attached yet. We need it to start your search.'), [D.jobNowTitle, D.jobNowEmployer].filter(Boolean).join(', '), D.years ? D.years + ' years of experience' : '', D.education]],
      [2, 'Your field', [f ? f.t : '?', arr(V.alsoOpen).length ? 'Also open to: ' + V.alsoOpen.map(function (k) { return F[k].t; }).join(', ') : '', 'Titles: ' + (titleList().join(', ') || '?'), V.seniority]],
      [3, 'Your ideal job', ['Pay floor: ' + (payFloorYear() ? money(payFloorYear()) + ' a year' : '?'), 'Settings: ' + (settingsOld().join(', ') || '?'), remoteOnly() ? '' : 'Commute: ' + (commuteSet() ? commuteOld(V.commuteMin) : 'not set (we use about 50 miles)'), 'Kinds of work: ' + (arr(V.empTypes).join(', ') || '?'), arr(V.rank).length ? 'Top priorities: ' + V.rank.join(', ') : '', dealList().length ? 'Deal-breakers: ' + dealList().join(', ') : '']],
      [4, 'Your story', [arr(V.strengths).length ? 'Strengths: ' + V.strengths.join(', ') : '', V.proudestWin ? 'Proudest win: ' + V.proudestWin : '', V.whyShare ? 'Why you are looking: ' + V.whyShare : '', V.resumeStyle ? 'Resume style: ' + V.resumeStyle : '']]
    ];
    var jump = { 'You': idx('contact'), 'Your work so far': idx('resume'), 'Your field': idx('field'), 'Your ideal job': idx('pay'), 'Your story': idx('strengths') };
    return reattach(false) + rows.map(function (r) { return '<div class="i2-rev"><div class="i2-revh"><b>' + esc(r[1]) + '</b><button type="button" class="i2-link" data-jump="' + jump[r[1]] + '" aria-label="Edit ' + esc(r[1]) + '">Edit</button></div><p>' + r[2].filter(Boolean).map(esc).join('<br>') + '</p></div>'; }).join('');
  }
  /* finding 8: the file itself never survives a reload (only its name does), so say so where it matters */
  function lostResume() { return !file && !!D.resumeName && !V.noResume; }
  /* One gate for sending without a resume file (it replaces the r41 lost-resume gate). "No resume? No problem" (V.noResume) is a
     separate path and never sees it. A resume that was named but is no longer in this page is never sent and never reported as
     attached: Review and Confirm say so. On Send with no file, the inline confirm below shows; "Submit without it" sends, "Add my
     resume" goes back to the resume screen. The form can always be sent: a lost intake is worse than a late resume. */
  function reattach(atSend) {
    if (file || V.noResume) return '';
    var add = '<button type="button" class="btn ' + (atSend ? 'gold' : 'ghost') + '" data-jump="' + idx('resume') + '">Add my resume</button>';
    if (noFileOk) return '<div class="i2-info" id="i2nores"><b>You chose to send without your resume.</b> We can\'t start your search until we have it. Upload it from your portal any time. <button type="button" class="i2-link" data-jump="' + idx('resume') + '">Add my resume now</button></div>';
    if (!lostResume() && !(atSend && askNoRes)) return '';
    return '<div class="i2-err" id="i2nores">' + (lostResume() ? '<b>Your resume is not attached.</b> ' + esc(D.resumeName) + ' did not carry over when this page was reloaded or reopened, so it will not be sent. ' : '') +
      'We can\'t start your search until we have your resume. You can submit now and upload it from your portal any time.' +
      '<div class="i2-ctas" style="margin-top:10px">' + (atSend ? '<button type="button" class="btn ghost" data-act="sendnoresume">Submit without it</button>' : '') + add + '</div></div>';
  }
  function idx(id) { for (var i = 0; i < S.length; i++) if (S[i].id === id) return i; return 0; }

  /* ---------------- flow ---------------- */
  function visible(i) { var s = S[i]; return s && (!s.show || s.show()); }
  function nextIdx(i, dir) { var j = i + dir; while (j >= 0 && j < S.length && !visible(j)) j += dir; return j; }
  function needOf(s) { var n = typeof s.need === 'function' ? s.need() : (s.need || []); return n.filter(function (k) { return missingKey(k); }); }
  function missingKey(k) {
    var v = get(k);
    if (k === 'email') return !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(String(v || '').trim());
    if (k === 'phone') return String(v || '').replace(/\D/g, '').length < 10;
    if (k === 'v2.titles') return titleList().length < 2;
    if (k === 'v2.payFloor') return !payFloorYear();
    if (k === 'city' || k === 'locState' || k === 'locZip' || k === 'locConfirm' || k === 'locComma' || k === 'locBad' || k === 'locMismatch') return locMissing().indexOf(k) >= 0;
    /* r41 (m6): a full name is two words; a signature is at least 2 characters with a letter in it. Nothing stricter. */
    if (k === 'name') return String(v || '').trim().split(/\s+/).filter(String).length < 2;
    if (k === 'signature') { var sg = String(v || '').trim(); return sg.length < 2 || !LETTER.test(sg); }
    if (k === 'v2.whyShare' || k === 'gapWords' || k === 'v2.proudestWin') return blank(v);
    if (k === 'education') return O.education.indexOf(v) < 0;
    return Array.isArray(v) ? !v.length : !v;
  }
  var LETTER = /[A-Za-z\u00C0-\u024F\u0370-\u03FF\u0400-\u04FF\u0590-\u06FF\u3040-\u30FF\u4E00-\u9FFF\uAC00-\uD7AF]/;
  var LABEL = { name: 'your first and last name', jobNowTitle: 'your most recent job title, or one line of work history', email: 'an email that works', phone: 'a phone number (10 digits)', contactBy: 'the best way to reach you', locState: 'your state, so we search in the right place', locZip: 'a 5-digit ZIP, or leave it blank', locConfirm: 'a check of your town, state and ZIP (tap Continue on that screen if they are right)', workAuth: 'work authorization', sponsorship: 'visa sponsorship', 'v2.situation': 'what fits you best', 'v2.field': 'your main field', 'v2.titles': 'at least 2 job titles', 'v2.seniority': 'a level', 'v2.settingsPick': 'at least one work setting', 'v2.empTypes': 'at least one kind of work', agreeAdult: 'a tick in the box that says "I\'m 18 or older"', agreeTrue: 'a tick in the box that starts "Everything I entered is true"', agreeTrial: 'a tick in the box that starts "I understand the pilot is free"', signature: 'your typed name as a signature (at least 2 characters, with a letter)', 'v2.mod.describe': 'a short description of your field', education: 'your highest education (if you would rather not show it, pick "Prefer not to show")', 'v2.proudestWin': 'a proudest win or a few numbers from your work (either one is fine)', 'v2.whyShare': 'a sentence or two on why you are looking, for your applications and interviews', gapWords: 'how you want the gap described, in your own words' };

  /* answers that need their own sentence, not "Please add ..." */
  var FULLMSG = { city: 'Type the town or city you live in or want to work near.', locBad: 'Type the town or city you live in or want to work near.', locMismatch: 'That looks like a different state. Check the town and state.', locComma: 'Please type just the town or city name.' };
  function msgFor(m) { var full = uniq(m.filter(function (k) { return FULLMSG[k]; }).map(function (k) { return FULLMSG[k]; })), rest = m.filter(function (k) { return !FULLMSG[k]; }); return full.concat(rest.length ? ['Please add ' + rest.map(labelOf).join(', ') + '.'] : []).join(' '); }
  /* pay that was typed but cannot be read gets an example, not "please add" */
  function labelOf(k) {
    if (k !== 'v2.payFloor') return LABEL[k] || k;
    var f = payOf(V.payFloor);
    return blank(V.payFloor) ? 'the lowest pay you would accept' : f && f.unit === 'Yearly' && f.n < 1000 ? 'a yearly pay, or tap Hourly if ' + money2(f.n) + ' is your hourly rate' : 'a pay we can read, like 65000, 65k or 30/hr';
  }
  function stopOf(i) { return S[Math.min(Math.max(i, 0), S.length - 1)].stop; }
  /* Focus (finding 4): after a full render, focus goes to the new question (or to an error); after an in-place render(false),
     it goes back to the control that was used, found again by its data attributes. */
  var FKEYS = [['card', 'v'], ['c', 'value'], ['style', 'v'], ['tile'], ['also'], ['title'], ['strength'], ['unit'], ['toggle'], ['swap'], ['skill'], ['k'], ['own'], ['untag', 'i'], ['dealAns'], ['act'], ['nav'], ['b'], ['b2'], ['loc'], ['range'], ['mic'], ['add'], ['jump']];
  function attrName(k) { return 'data-' + k.replace(/[A-Z]/g, function (c) { return '-' + c.toLowerCase(); }); }
  function focusSel(el) {
    if (!el || el === document.body || !ROOT.contains(el)) return null;
    var d = el.dataset || {};
    for (var i = 0; i < FKEYS.length; i++) {
      var k = FKEYS[i][0]; if (d[k] == null) continue;
      var sel = '[' + attrName(k) + '="' + cssq(d[k]) + '"]';
      var k2 = FKEYS[i][1]; if (k2) { var v2 = k2 === 'value' ? el.value : d[k2]; if (v2 != null) sel += '[' + (k2 === 'value' ? 'value' : attrName(k2)) + '="' + cssq(v2) + '"]'; }
      return sel;
    }
    return el.id ? '#' + cssq(el.id) : null;
  }
  /* r41 (M3): every screen gets its own browser-history entry, so the browser or phone Back button goes to the previous screen
     and Forward comes back. Back on the first entry leaves the page as normal. A reload keeps the screen (saved as _at).
     Someone who comes back to a later screen in a new visit gets one entry for the screen before it, so Back still steps back. */
  var histAt = -1, popping = false;
  function histSync() {
    try {
      if (!window.history || !history.pushState) return;
      var hs = history.state, had = !!hs && typeof hs === 'object' && typeof hs.i2 === 'number';
      if (histAt < 0) {
        if (!had && cur > 0) { var pv = nextIdx(cur, -1); history.replaceState({ i2: pv < 0 ? 0 : pv }, ''); history.pushState({ i2: cur }, ''); }
        else history.replaceState({ i2: cur }, '');
      } else if (cur !== histAt) { if (popping) history.replaceState({ i2: cur }, ''); else history.pushState({ i2: cur }, ''); }
      histAt = cur;
    } catch (e) {}
  }
  window.addEventListener('popstate', function (e) {
    var hs = e.state; if (!hs || typeof hs !== 'object' || typeof hs.i2 !== 'number' || histAt < 0) return;
    if (busy || sent || ROOT.querySelector('[data-screen="draft"]')) return;
    if (autoT) { clearTimeout(autoT); autoT = null; }
    flushDeal();
    var t = Math.max(0, Math.min(S.length - 1, Math.floor(hs.i2)));
    /* Forward can never pass a screen with a missing required answer */
    for (var i = 0; i < t; i++) if (visible(i) && needOf(S[i]).length) { t = i; break; }
    while (t > 0 && !visible(t)) t--;
    cur = t; msg = ''; bad = []; laterOpen = false; laterMsg = '';
    if (S[cur].id === 'review' || S[cur].id === 'confirmSend') fromReview = false;
    save(); popping = true; try { render(); } finally { popping = false; }
  });
  /* a warning before leaving the page, only when there are answers and the form has not been sent */
  function hasAnswers() { return !!(String(D.name || '').trim() || String(D.email || '').trim() || String(D.phone || '').trim() || String(D.city || '').trim() || String(D.referred || '').trim() || V.field || V.situation || D.contactBy || file || D.resumeName); }
  window.addEventListener('beforeunload', function (e) { if (sent || leaving || !hasAnswers()) return; e.preventDefault(); e.returnValue = ''; });
  function render(focus) {
    histSync();
    var s = S[cur], st = s.stop, ae = document.activeElement, keep = focus === false ? focusSel(ae) : null, had = focus === false && ae && ROOT.contains(ae) && ae !== ROOT;
    var caret = null; try { if (keep && ae.selectionStart != null) caret = [ae.selectionStart, ae.selectionEnd]; } catch (e) {}
    var cls = msgKind === 'err' ? 'i2-err' : 'i2-info', role = msgKind === 'err' ? 'alert' : 'status';
    if (addedAt !== cur) addedAt = -1; /* the line shows only on the screen the draft opened at, until the person moves on */
    /* r1: no "Question N of M" (its total grew as answers opened screens); the five named stops never change */
    var html = pathbar(st) + '<div class="i2-card-wrap"><section class="i2-sheet' + (s.bare ? ' bare' : '') + '" data-screen="' + s.id + '" aria-labelledby="i2title i2q">' +
      '<p class="i2-step" id="i2title">' + (s.bare ? 'Welcome' : 'Stop ' + (st + 1) + ' of 5: ' + esc(STOPS[st])) + '</p>' +
      (msg ? '<div class="' + cls + '" id="i2msg" role="' + role + '" tabindex="-1">' + msg + '</div>' : '') +
      (addedAt === cur ? '<p class="i2-note i2-added">' + esc(addedText) + '</p>' : '') +
      s.html() + nav(s) + (s.after || '') + '</section></div>';
    ROOT.innerHTML = html;
    var q = ROOT.querySelector('.i2-sheet .i2-h'); if (q) { q.id = 'i2q'; q.setAttribute('tabindex', '-1'); }
    markBad(); keyHints();
    if (focus !== false) focusFirst();
    else if (had) {
      var n = null; try { n = keep ? ROOT.querySelector(keep) : null; } catch (e) { n = null; }
      if (n && !n.disabled) { try { n.focus({ preventScroll: true }); if (caret && n.setSelectionRange) n.setSelectionRange(caret[0], caret[1]); } catch (e) {} }
      else { var f = document.getElementById('i2done') || q || document.getElementById('i2title'); try { f.focus({ preventScroll: true }); } catch (e) {} }
    }
    var deck = document.getElementById('i2card'); if (deck) bindDeck(deck);
    var rank = document.getElementById('i2rank'); if (rank) bindRank(rank);
    ievent(s.id, st);
  }
  /* the one-line fields of this screen in order (r1): Enter moves to the next; the last one says Go (Send on the last screen) */
  function typeFields() { return [].slice.call(ROOT.querySelectorAll('.i2-sheet input[data-k], .i2-sheet input[data-loc], .i2-sheet select[data-loc]')).filter(function (el) { return !el.closest('.hp') && el.type !== 'checkbox' && el.type !== 'radio' && el.type !== 'range'; }); }
  function keyHints() {
    var fs = typeFields().filter(function (el) { return el.tagName === 'INPUT'; }), all = typeFields();
    fs.forEach(function (el) { el.setAttribute('enterkeyhint', all.indexOf(el) < all.length - 1 ? 'next' : S[cur].id === 'confirmSend' ? 'send' : 'go'); });
    [].slice.call(ROOT.querySelectorAll('[data-own]')).forEach(function (el) { el.setAttribute('enterkeyhint', 'done'); el.setAttribute('autocapitalize', 'words'); });
    var le = document.getElementById('i2lateremail'); if (le) { le.setAttribute('enterkeyhint', 'send'); le.setAttribute('autocapitalize', 'off'); }
  }
  function nav(s) {
    var back = nextIdx(cur, -1) >= 0 ? '<button type="button" class="btn ghost" data-nav="back">Back</button>' : '<span></span>';
    var label = typeof s.next === 'function' ? s.next() : s.next || (s.nextLabel ? s.nextLabel() : 'Continue');
    var fwd = s.auto && !needOf(s).length ? '<button type="button" class="btn gold" data-nav="next">Continue</button>' : '<button type="button" class="btn gold" data-nav="next"' + (busy ? ' disabled' : '') + '>' + esc(label) + '</button>';
    /* finding 15: after Edit on the review, one tap goes straight back */
    var toRev = fromReview && s.id !== 'review' && s.id !== 'confirmSend' ? '<p class="i2-torev"><button type="button" class="btn ghost" data-act="toreview">Back to review</button></p>' : '';
    var later = cur > 0 ? '<div class="i2-later"><p>Your answers save on this device. <button type="button" class="i2-link" data-act="later" aria-expanded="' + laterOpen + '" aria-controls="i2laterbox">Email me a link to finish later</button></p><p id="i2latersay">This sends your answers so far to Steady Path so the link can bring them back.</p>' + (laterOpen ? laterBox() : '') + '</div>' : '';
    return '<div class="i2-nav">' + back + (s.skip ? '<button type="button" class="i2-link" data-nav="next">Skip</button>' : '') + fwd + '</div>' + toRev + later;
  }
  function laterBox() {
    var lm = laterMsg ? '<div class="' + (laterKind === 'err' ? 'i2-err' : 'i2-info') + '" id="i2latermsg" role="' + (laterKind === 'err' ? 'alert' : 'status') + '" tabindex="-1">' + laterMsg + '</div>' : '';
    return '<div class="i2-laterbox" id="i2laterbox"><p class="i2-note">We will email you a private link that opens this form where you left off. This link works for 30 days. Once you open it and pick up where you left off, it stops working. Your agreement boxes, signature and resume file are not saved in it.</p>' +
      '<div class="i2-own"><label class="vh" for="i2lateremail">Email for the link</label><input id="i2lateremail" type="email" inputmode="email" autocomplete="email" placeholder="you@example.com" value="' + esc(D.email || '') + '"><button type="button" class="btn ghost" data-act="latersend"' + (laterBusy ? ' disabled' : '') + '>' + (laterBusy ? 'Sending…' : 'Send me the link') + '</button></div>' + lm + '</div>';
  }
  function pathbar(st) {
    var pts = [[20, 34], [110, 18], [200, 30], [290, 14], [380, 26]];
    var d = 'M20 34 C 60 34 70 18 110 18 S 170 30 200 30 S 250 14 290 14 S 350 26 380 26';
    var prog = S.length > 1 ? cur / (S.length - 1) : 0;
    return '<div class="i2-path" role="img" aria-label="Stop ' + (st + 1) + ' of 5, ' + esc(STOPS[st]) + '"><svg viewBox="0 0 400 52" preserveAspectRatio="xMidYMid meet" aria-hidden="true" focusable="false"><path class="i2-track" d="' + d + '"/><path class="i2-fill" pathLength="1" d="' + d + '" style="stroke-dashoffset:' + (1 - prog).toFixed(3) + '"/>' +
      pts.map(function (p, i) { return '<circle class="i2-dot' + (i < st ? ' on' : i === st ? ' now' : '') + '" cx="' + p[0] + '" cy="' + p[1] + '" r="' + (i === st ? 8 : 6) + '"/>'; }).join('') + '</svg>' +
      '<ol class="i2-stops" aria-hidden="true">' + SHORT.map(function (n, i) { return '<li class="' + (i < st ? 'on' : i === st ? 'now' : '') + '">' + esc(n) + '</li>'; }).join('') + '</ol></div>';
  }
  /* finding 11: an error or a question about the answer takes focus; the cheer between stops does not (it is a status, read out
     on its own), so focus lands on the new question */
  function focusFirst() {
    var t = (msg && msgKind !== 'cheer' && document.getElementById('i2msg')) || document.getElementById('i2q') || document.getElementById('i2title');
    try { t.focus({ preventScroll: true }); } catch (e) {}
    var top = ROOT.getBoundingClientRect().top + (window.pageYOffset || 0) - 12;
    if (Math.abs((window.pageYOffset || 0) - top) > 40) window.scrollTo({ top: top, behavior: RM() ? 'auto' : 'smooth' });
  }
  /* finding 11: inputs, chip groups, cards, tiles and title groups all carry an id the error can point at */
  function markBad() { bad.forEach(function (k) { var id = idOf(/^loc(?:Bad|Mismatch|Comma)$/.test(k) ? 'city' : k), el = document.getElementById(id) || document.getElementById('g_' + id) || document.getElementById('a_' + k); if (el) { el.setAttribute('aria-invalid', 'true'); el.setAttribute('aria-describedby', 'i2msg'); el.classList.add('bad'); } }); }
  /* finding 2 and 15: question pay that looks typed in the wrong box, with words that fit the box the person is in */
  function payQuestion() {
    var f = payOf(V.payFloor), g = payOf(V.payTarget); if (!f) return '';
    var hr = f.unit === 'Hourly', n = f.n, y = f.y, t = g && g.unit === 'Hourly' ? g.n : NaN, ty = g ? g.y : NaN;
    if (hr && n > 200) return 'Is ' + money2(n) + ' an hour right? That works out to about ' + money(y) + ' a year. If you meant yearly pay, tap Yearly. If it is right, tap Continue again.';
    if (!hr && y > 1000000) return 'Is ' + money(y) + ' a year right? That is over a million dollars a year. If it is right, tap Continue again.';
    if (y < 20000) return hr ? 'Is ' + money2(n) + ' an hour right? That is about ' + money(y) + ' a year full-time. If it is right, tap Continue again.' : 'Is ' + money(y) + ' a year right? If you meant hourly pay, tap Hourly. If it is right, tap Continue again.';
    if (t > 200) return 'Is ' + money2(t) + ' an hour right for the pay you are aiming for? That is about ' + money(ty) + ' a year. If it is right, tap Continue again.';
    if (!hr && ty > 1000000) return 'Is ' + money(ty) + ' a year right for the pay you are aiming for? If it is right, tap Continue again.';
    return '';
  }
  function go(dir) {
    if (autoT) { clearTimeout(autoT); autoT = null; }
    flushDeal();
    if (dir > 0) {
      /* r41 (M4): text typed in an "add your own" box counts. Continue adds it first instead of throwing it away. */
      var typed = ROOT.querySelectorAll('[data-own]');
      for (var ti = 0; ti < typed.length; ti++) { var tv = typed[ti].value.replace(/\s+/g, ' ').trim().slice(0, 80); if (tv && ownAdd(typed[ti].getAttribute('data-own'), tv) === 'full' && typed[ti].getAttribute('data-own') === 'title') { msgKind = 'info'; msg = 'You already have 5 titles. Remove one to add another.'; render(); return; } }
      if (typed.length) save();
      /* Send checks every screen before it, the same way "Back to review" does, so answers saved before a question became
         required (an older draft or finish-later link) are asked for instead of being sent without them */
      if (S[cur].id === 'confirmSend' && backToMissing(0, cur)) return;
      var s = S[cur];
      if (s.id === 'where') { var ln0 = locNow(); loc = { t: ln0.t, s: ln0.s, z: ln0.z }; D.city = locStr(); locSrc = D.city; } /* the box is redrawn with this, and the line above it already showed it */
      var m = needOf(s);
      if (m.length) { bad = m; msgKind = 'err'; msg = msgFor(m); render(); return; }
      if (s.id === 'pay') { var pq = payQuestion(), pk = (V.payUnit || 'Yearly') + '|' + V.payFloor + '|' + V.payTarget; if (pq && payOk !== pk) { payOk = pk; bad = []; msgKind = 'info'; msg = esc(pq); render(); return; } }
      if (s.id === 'confirm' && parsing) { msgKind = 'info'; msg = 'Still reading your resume. One moment, and the boxes fill in.'; render(); return; }
      /* the one resume gate: after the required answers are checked, so "Submit without it" really sends */
      if (s.id === 'confirmSend' && !file && !V.noResume && !noFileOk) { askNoRes = true; bad = []; msg = ''; render(); var ng = document.getElementById('i2nores'); if (ng) { ng.setAttribute('tabindex', '-1'); try { ng.focus({ preventScroll: true }); } catch (e) {} if (ng.scrollIntoView) try { ng.scrollIntoView({ block: 'nearest' }); } catch (e) {} } return; }
      if (s.id === 'confirmSend') { submit(); return; }
    }
    var j = nextIdx(cur, dir); if (j < 0 || j >= S.length) return;
    var was = stopOf(cur); cur = j; msg = ''; bad = []; laterOpen = false; laterMsg = '';
    if (S[cur].id === 'review' || S[cur].id === 'confirmSend') fromReview = false;
    save();
    if (dir > 0 && stopOf(cur) > was && CHEER[was]) { cheer(CHEER[was]); }
    render();
  }
  /* Takes the person to the first visible screen from `from` up to (not including) `to` that is missing a required answer, with
     the usual message, and returns true; returns false when nothing is missing. */
  function backToMissing(from, to) {
    for (var i = from; i < to; i++) {
      if (!visible(i)) continue;
      var m = needOf(S[i]);
      if (m.length) { cur = i; bad = m; msgKind = 'err'; msg = msgFor(m); laterOpen = false; laterMsg = ''; save(); render(); return true; }
    }
    return false;
  }
  /* "Back to review": check every screen up to the review first, so a changed field cannot skip a required answer */
  function toReview() {
    var r = idx('review');
    for (var i = cur; i < r; i++) {
      if (!visible(i)) continue;
      if (backToMissing(i, i + 1)) return;
      if (S[i].id === 'pay' && payQuestion() && payOk !== (V.payUnit || 'Yearly') + '|' + V.payFloor + '|' + V.payTarget) { cur = i; go(1); return; }
    }
    cur = r; fromReview = false; msg = ''; bad = []; save(); render();
  }
  function cheer(t) { msgKind = 'cheer'; msg = esc(t); try { if (window.SPFX && window.SPFX.burst && !RM()) { var r = ROOT.getBoundingClientRect(); window.SPFX.burst(r.left + r.width / 2, r.top + 40, { n: 10 }); } } catch (e) {} }

  /* ---------------- payload: every old key, plus v2 ---------------- */
  function payload() {
    var f = fieldsAll(), y = payFloorYear(), tgt = payTargetYear(), pf = payOf(V.payFloor);
    var oldNotWant = uniq(DEAL.filter(function (c) { return V.deal[c.k] === 'no' && c.old; }).map(function (c) { return c.old; }));
    var otherDeal = DEAL.filter(function (c) { return V.deal[c.k] === 'no' && !c.old; }).map(function (c) { return c.k.toLowerCase(); });
    var et = arr(V.empTypes);
    /* finding 3: only skills offered for the fields picked now */
    var mustSkills = skillsPicked('must'), haveSkills = skillsPicked();
    var b = {
      action: 'intake', website: D.website || '',
      name: String(D.name || '').trim(), phone: String(D.phone || '').trim(), email: String(D.email || '').trim(), city: locSend(),
      relocating: D.relocating || '', moveWhen: [D.moveWhen, V.relocateAreas].filter(Boolean).join('; '),
      workAuth: D.workAuth || '', sponsorship: D.sponsorship || '', linkedin: String(D.linkedin || '').trim(), contactBy: D.contactBy || '', times: arr(D.times),
      types: typesOld(), titles: titleList().join('\n'),
      notWant: oldNotWant, notWantOther: [otherDeal.join(', '), D.notWantOther].filter(Boolean).join('; '),
      settings: settingsOld(), commute: remoteOnly() || !commuteSet() ? '' : commuteOld(V.commuteMin), getThere: { Driving: 'Car', 'Public transit': 'Public transit', Either: 'Either' }[V.getThere] || '',
      nycHybrid: remoteOnly() ? '' : (D.nycHybrid || ''), payFloor: y ? String(y) : '', payAim: payAimOld(tgt), start: D.start || '',
      hours: hoursOld(), shifts: arr(V.shifts),
      standOut: arr(V.standOut).join(', '), standOutTop: arr(V.rank)[0] || '', standOutOther: D.standOutOther || '',
      history: D.history || '', jobNow: [D.jobNowEmployer, D.jobNowTitle].filter(Boolean).join(', '), stillThere: D.stillThere || '', endedOn: D.stillThere === 'No' ? (D.endedOn || '') : '',
      numbers: D.numbers || '', software: arr(V.software), softwareOther: D.softwareOther || '', education: D.education || '', school: D.school || '', licenses: D.licenses || '',
      gaps: D.gaps || '', gapWords: D.gaps === 'Yes' ? (D.gapWords || '') : '', neverMention: D.neverMention || '', excludeEmployers: arr(V.avoid).join('\n'),
      privateSearch: D.privateSearch || '', referred: D.referred || '',
      agreeAdult: !!D.agreeAdult, agreeTrue: !!D.agreeTrue, agreeTrial: !!D.agreeTrial, signature: String(D.signature || '').trim(), termsVersion: TERMS_VERSION
    };
    /* same summary lines the current form adds, so nothing is lost before the backend learns the new columns */
    var tn = typesNote();
    var extra = [tn ? 'Type of work: ' + tn : '', 'Full-time or part-time: ' + b.hours + (et.length ? ' (kinds of work picked: ' + et.join(', ') + ')' : ''), 'What makes a job stand out: ' + (b.standOut || 'none picked') + (b.standOutTop ? ' (most important: ' + b.standOutTop + ')' : '') + (b.standOutOther ? '; also: ' + b.standOutOther : '')].filter(String).join('\n');
    b.anythingElse = (D.anythingElse ? D.anythingElse + '\n\n' : '') + extra;
    b.v2 = {
      version: '3', situation: V.situation || '', urgency: V.urgency || '', field: V.field ? F[V.field].t : '', alsoOpen: arr(V.alsoOpen).map(function (k) { return F[k].t; }),
      seniority: V.seniority || '', yearsExperience: String(D.years || ''), mustSkills: mustSkills, skills: haveSkills,
      payType: pf ? pf.unit : V.payUnit || 'Yearly', payFloorEntered: String(V.payFloor || ''), payTarget: tgt ? String(tgt) : '', currentPay: String(V.currentPay || ''),
      travel: V.travel || '', commuteMinutes: remoteOnly() || !commuteSet() ? '' : String(V.commuteMin), employmentTypes: et, topPriorities: arr(V.rank), companyTypes: arr(V.companyTypes),
      dreamCompanies: arr(V.dream), dealBreakers: dealList(), workStyle: STYLE.map(function (p, i) { return V.style[i] || ''; }).filter(Boolean),
      strengths: arr(V.strengths), proudestWin: V.proudestWin || '', whyShare: String(V.whyShare || '').trim().slice(0, WHY_MAX), whyLooking: V.whyLooking || '', accommodations: V.accommodations || '',
      resumeStyle: V.resumeStyle || '', coverTone: V.coverTone || '', textOk: !!V.textOk, linkedinMakeover: !!V.linkedinMakeover, resumePlan: file ? 'attached' : V.noResume ? 'build' : 'later', needsResumeBuild: !file && !!V.noResume, resumeAttached: !!file, /* r41 (B1): true only when a file is really in this page to send; a name alone is not a resume. v1.48: resumePlan tells "No resume? No problem" (build: we build it) from Skip for now or Submit without it (later: they upload it from the portal) */
      profileStrength: strength(), fieldAnswers: modAnswers()
    };
    return b;
  }
  function modAnswers() { var f = field(), o = {}, m = modOf(); if (!f) return o; f.mod.forEach(function (sc) { sc.forEach(function (q) { var v = m[q[0]]; if (v != null && (Array.isArray(v) ? v.length : String(v).trim())) o[q[1]] = v; }); }); return o; }
  window.__i2payload = payload; /* for tests */
  window.__i2go = function (id) { cur = idx(id); msg = ''; bad = []; render(); }; /* for tests: open one screen */

  function toB64(f) { return new Promise(function (ok, no) { var r = new FileReader(); r.onload = function () { ok(String(r.result).split(',')[1]); }; r.onerror = no; r.readAsDataURL(f); }); }
  function submit() {
    var b = payload();
    if (PREVIEW) { sent = b; finish(true); return; }
    busy = true; msg = ''; render(false);
    (file ? toB64(file) : Promise.resolve(null)).then(function (data) {
      if (data) b.resume = { name: file.name, type: file.type, data: data };
      else { b.v2.resumeAttached = false; if (b.v2.resumePlan === 'attached') b.v2.resumePlan = 'later'; b.v2.needsResumeBuild = b.v2.resumePlan === 'build'; } /* r41 (B1): never say attached without a resume object */
      return post(b, 120000);
    }).then(function (d) {
      busy = false;
      if (d.ok) {
        /* release review: app.intake answers clientId '' for an email already on file, and sends that person no email. Ask for
           the usual sign-in link for them (requestLink answers the same whatever the email), so the done screen's "Check your
           email" is true for everyone and never says whether an email is already a client's. */
        if (BACKEND.kind === 'supabase' && own(d, 'clientId') && d.clientId === '' && b.email) post({ action: 'requestLink', email: b.email }).catch(function () {});
        sent = d; ievent('sent', 4); try { localStorage.removeItem(KEY); if (d.token) localStorage.setItem('sp_token', d.token); } catch (e) {} finish(false); return; }
      msgKind = d.error === 'recent' ? 'info' : 'err';
      msg = d.error === 'recent' ? 'An intake from this email came in a few minutes ago, so this one was not saved twice. You can <a href="/portal/">sign in to your portal</a> anytime.' :
        d.error === 'missing' ? 'A few required answers are missing: ' + esc((d.fields || []).join(', ')) + '.' :
        d.error === 'file too large' ? 'That resume file is over 10 MB. Try a PDF, or go back and choose "No resume".' : 'Something went wrong on our side. Please try again in a few minutes, or email hello@steadypathcareers.com.';
      render();
    }).catch(function () { busy = false; msgKind = 'err'; msg = 'Your intake did not send. Please check your connection and try again. Your answers are saved on this device.'; render(); });
  }
  function finish(preview) {
    var token = !preview && sent && sent.token ? sent.token : '';
    /* Supabase (C1-B): the session is already saved on this device, so "Open my portal" carries no token in its address; the ?t=
       link stays only where the device could not keep it. Apps Script: unchanged. */
    var tokenUrl = token && !(BACKEND.kind === 'supabase' && (function () { try { return localStorage.getItem('sp_token') === token; } catch (e) { return false; } })()) ? token : '';
    var noRes = !file && !V.noResume; /* sent without a resume file (not the "No resume? No problem" path) */
    ROOT.innerHTML = pathbar(4).replace('class="i2-path"', 'class="i2-path done"') + '<div class="i2-card-wrap"><section class="i2-sheet i2-done" aria-labelledby="i2title"><h2 class="i2-h" id="i2title" tabindex="-1">You are in.</h2><p class="i2-p">We will email you when your first matches are ready. If you already have an account, we sent a sign-in link to your email. Links are limited to 5 a day.</p>' +
      (noRes ? '<div class="i2-info" id="i2upl"><b>Your search starts once you upload your resume.</b> Open your portal and tap Upload my resume on the Home screen. You can also find it in Your search settings, under Your resume.' + (token ? '' : ' If the portal asks you to sign in, use the email you gave on this form.') + '</div>' : '') +
      /* r46: true while the backend property FIT is on (the portal shows Find Your Fit to every client then). It was on when this shipped. */
      '<p class="i2-note i2-wait" id="i2wait">While you wait: take Find Your Fit in your portal.</p>' +
      '<div class="i2-ctas">' + (preview ? '' : '<a class="btn gold" href="/portal/' + (tokenUrl ? '?t=' + encodeURIComponent(tokenUrl) : '') + '">Open my portal</a>') + '<a class="btn ghost" href="' + BOOK + '" target="_blank" rel="noopener">Book an optional intro call</a></div>' +
      (preview ? '<details class="i2-sent" open><summary>Preview: what this would send</summary><p class="i2-note">Every field the current form sends is here with the same name. The new answers are under "v2". The resume file itself is attached only when it is really sent.</p><pre>' + esc(JSON.stringify(sent, null, 2)) + '</pre><button type="button" class="btn ghost" data-act="restart">Start the preview over</button></details>' : '') +
      '</section></div>';
    try { document.getElementById('i2title').focus({ preventScroll: true }); } catch (e) {}
    try { if (window.SPFX && window.SPFX.burst && !RM()) { var r = ROOT.getBoundingClientRect(); window.SPFX.burst(r.left + r.width / 2, Math.max(60, r.top + 60), { n: 22 }); } } catch (e) {}
    window.scrollTo({ top: ROOT.getBoundingClientRect().top + (window.pageYOffset || 0) - 12, behavior: RM() ? 'auto' : 'smooth' });
  }

  /* ---------------- events ---------------- */
  function onFile(f) {
    if (!f) return;
    /* r41 (m8): only resume file types are taken */
    if (!/\.(pdf|docx|doc|txt|rtf)$/i.test(String(f.name || ''))) { msgKind = 'err'; msg = 'That kind of file will not work here. Please choose a PDF, a Word file (.docx or .doc), or a .rtf or .txt file. Or tap "No resume".'; render(); return; }
    if (f.size > 10 * 1024 * 1024) { msgKind = 'err'; msg = 'That file is over 10 MB. Please choose a smaller file, or tap "No resume".'; render(); return; }
    file = f; D.resumeName = f.name; V.noResume = false; noFileOk = false; parsed = null; readOk = false; parsing = true; msg = ''; save(); render(false);
    var mine = f, done = false;
    var fin = function (p, read) {
      if (done || file !== mine) return; done = true; clearTimeout(parseT);
      parsing = false; parsed = p || {}; readOk = !!read; /* "Read it" is said only after the text really was read */
      /* fill only blanks: never overwrite something the client already typed */
      if (!D.jobNowTitle && p.title) D.jobNowTitle = p.title; if (!D.jobNowEmployer && p.employer) D.jobNowEmployer = p.employer;
      if (!D.stillThere && p.current) D.stillThere = p.current; if (!D.years && p.years) D.years = p.years;
      if (!D.education && p.education) D.education = p.education; if (!D.school && p.school) D.school = p.school;
      if (!D.licenses && p.certs && p.certs.length) D.licenses = p.certs.join('\n'); if (!D.linkedin && p.linkedin) D.linkedin = p.linkedin;
      save();
      /* finding 7: the check screen shows "Still reading" until now, then redraws with what was found */
      var id = S[cur].id;
      if (id === 'confirm' && msgKind === 'info' && /^Still reading/.test(msg)) msg = '';
      if (id === 'resume' || id === 'confirm') render(false);
    };
    /* a file that takes too long counts as unreadable, so nobody waits forever */
    clearTimeout(parseT); parseT = setTimeout(function () { fin({}); }, 20000);
    fileText(f).then(function (t) { fin(parseResume(t), !!String(t || '').trim()); }).catch(function () { fin({}); });
  }
  ROOT.addEventListener('change', function (e) {
    var t = e.target;
    if (t.id === 'i2file') { onFile(t.files && t.files[0]); return; }
    if (t.dataset.loc) {
      /* leaving the town box or picking a state: the cleaned town, the state it named and its ZIP are written back into the
         fields in place (not redrawn, so a tap on Continue that caused this change still lands), so the box shows what is sent */
      if (t.dataset.loc === 's') { locSet('s', t.value); clearBad('locState'); }
      locWriteBack();
      save(); return;
    }
    if (t.dataset.c) {
      var k = t.dataset.c; if (t.type === 'checkbox') { var a = arr(get(k)).slice(); if (t.checked) { if (a.indexOf(t.value) < 0) a.push(t.value); } else a = a.filter(function (x) { return x !== t.value; }); set(k, a); } else set(k, t.value);
      buzz(); clearBad(k); save();
      if (k === 'v2.standOut') syncRank();
      if (['relocating', 'stillThere', 'gaps', 'v2.software'].indexOf(k) >= 0) { if (k === 'v2.software' && t.value === 'None of these' && t.checked) set(k, ['None of these']); else if (k === 'v2.software' && t.checked) set(k, arr(get(k)).filter(function (x) { return x !== 'None of these'; })); render(false); }
      return;
    }
    if (t.dataset.b) { D[t.dataset.b] = t.checked; clearBad(t.dataset.b); save(); return; }
    if (t.dataset.b2) { V[t.dataset.b2] = t.checked; save(); return; }
    if (t.dataset.also) { var al = arr(V.alsoOpen).filter(function (x) { return x !== t.dataset.also; }); if (t.checked && al.length < 2) al.push(t.dataset.also); V.alsoOpen = al; save(); render(false); return; }
    if (t.dataset.title != null) { var tl = titleList().filter(function (x) { return x !== t.dataset.title; }); if (t.checked && tl.length < 5) tl.push(t.dataset.title); V.titles = tl; clearBad('v2.titles'); save(); render(false); return; }
    if (t.dataset.strength != null) { var sl = arr(V.strengths).filter(function (x) { return x !== t.dataset.strength; }); if (t.checked && sl.length < 5) sl.push(t.dataset.strength); V.strengths = sl; save(); render(false); return; }
  });
  ROOT.addEventListener('input', function (e) {
    var t = e.target;
    if (t.dataset.loc) {
      var lk = t.dataset.loc; locSet(lk, t.value); /* the non-US line changes while typing, never on leaving the box, so a tap on Continue never moves under the finger */
      if (lk === 't') { ['city', 'locBad', 'locMismatch', 'locComma'].forEach(clearBad); var nu = document.getElementById('i2nonus'); if (nu) nu.hidden = !nonUS(t.value); } else clearBad(lk === 'z' ? 'locZip' : 'locState'); sayLoc();
      save(); return;
    }
    if (t.dataset.k) { set(t.dataset.k, t.value); clearBad(t.dataset.k); if (t.dataset.max) { var cn = document.getElementById(t.id + '_n'); if (cn) cn.textContent = charCount(t.value, +t.dataset.max); }
      if (t.dataset.k === 'v2.payFloor' || t.dataset.k === 'v2.payTarget') {
        payOk = '';
        /* a unit typed in the lowest-pay box ("30/hr", "65000/yr") moves the Yearly/Hourly toggle to match */
        var pp = t.dataset.k === 'v2.payFloor' ? payParse(t.value) : null;
        if (pp && pp.unit && pp.unit !== (V.payUnit || 'Yearly')) { V.payUnit = pp.unit; save(); render(false); return; }
        var pl = document.getElementById('i2payok'); if (pl) pl.textContent = payLine();
      }
      save(); return; }
    if (t.dataset.range) { var v = +t.value; if (t.dataset.range === 'urgency') V.urgency = O.urgency[v]; else V.commuteMin = v; save();
      var lab = t.dataset.range === 'urgency' ? O.urgency[v] : (v >= 120 ? 'Any distance' : v + ' minutes each way'); t.setAttribute('aria-valuetext', lab); var l = ROOT.querySelector('label[for="' + t.id + '"]'); if (l) l.textContent = lab; }
  });
  ROOT.addEventListener('keydown', function (e) {
    var t = e.target;
    if (t.id === 'i2lateremail' && e.key === 'Enter') { e.preventDefault(); sendLater(); return; }
    if (t.dataset && t.dataset.own != null && e.key === 'Enter') { e.preventDefault(); addOwnVal(t.dataset.own); return; }
    if (t.id === 'i2card' && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) { e.preventDefault(); answerDeal(e.key === 'ArrowLeft' ? 'no' : 'ok'); return; }
    if (e.key === 'Enter' && t.tagName === 'INPUT' && t.type !== 'checkbox' && t.type !== 'radio' && t.type !== 'file' && !t.dataset.own) {
      e.preventDefault();
      var fs = typeFields(), at = fs.indexOf(t);
      if (at >= 0 && at < fs.length - 1) { try { fs[at + 1].focus(); } catch (er) {} return; }
      go(1);
    }
  });
  ROOT.addEventListener('click', function (e) {
    var b = e.target.closest('button, [data-nav]'); if (!b || !ROOT.contains(b)) return;
    var d = b.dataset;
    /* finding 5: the second click of a double tap never moves on again */
    if (d.nav) { if (e.detail > 1) return; go(d.nav === 'back' ? -1 : 1); return; }
    if (d.card) { var k = d.card; if (d.many) { var a = arr(get(k)).slice(), v = d.v; if (a.indexOf(v) >= 0) a = a.filter(function (x) { return x !== v; }); else { if (v === 'Open to all') a = ['Open to all']; else { a = a.filter(function (x) { return x !== 'Open to all'; }); a.push(v); } } set(k, a); clearBad(k); save(); buzz(); render(false); return; }
      set(k, d.v); clearBad(k); save(); buzz(); render(false);
      /* finding 5: one pending move at a time, and only from the screen that was tapped */
      if (S[cur].auto && !autoT && e.detail < 2) { var sid = S[cur].id; autoT = setTimeout(function () { autoT = null; if (S[cur].id === sid) go(1); }, RM() ? 0 : 260); }
      return; }
    if (d.tile) { V.field = d.tile; V.alsoOpen = arr(V.alsoOpen).filter(function (x) { return x !== d.tile; }); clearBad('v2.field'); save(); buzz(); render(false); return; }
    if (d.unit) { V.payUnit = d.unit; payOk = ''; save(); render(false); return; }
    if (d.toggle) { V[d.toggle] = !V[d.toggle]; save(); buzz(); render(false); return; }
    if (d.skill != null) { var cur2 = V.skills[d.skill] || ''; V.skills[d.skill] = cur2 === '' ? 'nice' : cur2 === 'nice' ? 'must' : ''; if (!V.skills[d.skill]) delete V.skills[d.skill]; save(); buzz(); render(false); var nb = ROOT.querySelector('[data-skill="' + cssq(d.skill) + '"]'); if (nb) nb.focus(); return; }
    if (d.add) { addOwnVal(d.add); return; }
    /* round 5: a strength you added stays (unticked) until you remove it */
    if (d.rmown != null) { var rv = d.rmown; V.strengthsOwn = arr(V.strengthsOwn).filter(function (x) { return x !== rv; }); V.strengths = arr(V.strengths).filter(function (x) { return x !== rv; }); save(); render(false); var nf = ROOT.querySelector('[data-own="strength"]') || ROOT.querySelector('#i2q'); if (nf) nf.focus(); return; }
    if (d.untag) { var ta = arr(V[d.untag]).slice(); ta.splice(+d.i, 1); V[d.untag] = ta; save(); render(false); return; }
    if (d.style != null) { V.style[d.style] = V.style[d.style] === d.v ? '' : d.v; save(); buzz(); render(false); return; }
    if (d.dealAns) { answerDeal(d.dealAns); return; }
    if (d.up != null || d.down != null) { var i = +(d.up != null ? d.up : d.down), j = d.up != null ? i - 1 : i + 1; var r = V.rank.slice(); var tmp = r[i]; r[i] = r[j]; r[j] = tmp; V.rank = r; save(); render(false); var fb = ROOT.querySelector('[data-' + (d.up != null ? 'up' : 'down') + '="' + j + '"]') || ROOT.querySelector('[data-r="' + j + '"] button:not([disabled])'); if (fb) fb.focus(); return; }
    if (d.swap) { syncRank(); var rr = V.rank.slice(); rr[rr.length - 1] = d.swap; V.rank = rr; save(); render(false); var sw = ROOT.querySelector('[data-swap]') || ROOT.querySelector('#i2rank button:not([disabled])'); if (sw) sw.focus(); return; }
    if (d.jump != null) { flushDeal(); fromReview = S[cur].id === 'review' || S[cur].id === 'confirmSend'; cur = +d.jump; msg = ''; bad = []; laterOpen = false; save(); render(); return; }
    if (d.mic) { listen(d.mic, b); return; }
    if (d.act === 'toreview') { flushDeal(); toReview(); return; }
    if (d.act === 'sendnoresume') { noFileOk = true; msg = ''; bad = []; if (S[cur].id === 'confirmSend') { go(1); return; } render(false); var nr = document.getElementById('i2nores'); if (nr) { nr.setAttribute('tabindex', '-1'); try { nr.focus({ preventScroll: true }); } catch (er) {} } return; }
    if (d.act === 'noresume') { V.noResume = true; file = null; noFileOk = false; readOk = false; D.resumeName = ''; parsed = null; parsing = false; save(); cur = idx('confirm'); render(); return; }
    if (d.act === 'dealreset') { V.deal = {}; save(); render(false); return; }
    if (d.act === 'dealundo') { flushDeal(); var ks = DEAL.map(function (c) { return c.k; }).filter(function (k2) { return V.deal[k2]; }); if (ks.length) delete V.deal[ks[ks.length - 1]]; save(); render(false); return; }
    if (d.act === 'restart') { leaving = true; try { localStorage.removeItem(KEY); } catch (er) {} location.reload(); return; }
    if (d.act === 'later') { laterOpen = !laterOpen; laterMsg = ''; render(false); var le = document.getElementById('i2lateremail'); if (le) le.focus(); return; }
    if (d.act === 'latersend') { sendLater(); return; }
  });
  /* "Email me a link to finish later" (backend v1.27 intakeDraftSave). In PREVIEW it shows what would be sent and sends nothing. */
  var LATER_ERR = {
    'too large': 'Your answers are too long to save in a link. Try shortening your longest answer, or finish the form now.',
    'bad email': 'That email does not look right. Please check it and try again.',
    'bad draft': 'We could not save your answers in a link. They are still saved on this device.',
    busy: 'Too many links were asked for just now. Please try again later. Your answers are still saved on this device.'
  };
  function sendLater() {
    if (laterBusy) return;
    var el = document.getElementById('i2lateremail'), em = String(el ? el.value : D.email || '').trim();
    var done = function (kind, text) { laterBusy = false; laterKind = kind; laterMsg = text; laterOpen = true; if (S[cur]) render(false); var m = document.getElementById('i2latermsg'); if (m) try { m.focus({ preventScroll: true }); } catch (e) {} };
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(em) || em.length > 254) { done('err', esc(LATER_ERR['bad email'])); return; }
    var draft = draftData(), body = { action: 'intakeDraftSave', email: em, draft: draft }, size = JSON.stringify(draft).length;
    if (size > 60000) { done('err', esc(LATER_ERR['too large'])); return; }
    if (PREVIEW) { done('info', '<b>Preview: nothing was sent.</b> The live form would send this and email a link to ' + esc(em) + '.<details class="i2-sent"><summary>What would be sent</summary><pre>' + esc(JSON.stringify(body, null, 2)) + '</pre></details>'); return; }
    laterBusy = true; render(false);
    post(body, 45000).then(function (d) {
      if (d && d.ok) { done('info', 'Check your email. We sent a link to ' + esc(em) + '. This link works for 30 days. Once you open it and pick up where you left off, it stops working.'); return; }
      var er = d && d.error; done('err', esc(LATER_ERR[er] || 'The link did not send. Please try again later. Your answers are still saved on this device.'));
    }).catch(function (e) {
      /* a timeout may still have saved and emailed the link, so do not invite a second try right away */
      if (e && e.name === 'AbortError') { done('err', 'We are not sure that went through. Check your email in a few minutes before trying again.'); return; }
      done('err', 'The link did not send. Please check your connection and try again. Your answers are still saved on this device.');
    });
  }
  function cssq(s) { return String(s).replace(/["\\]/g, '\\$&'); }
  function addOwnVal(kind) {
    var el = ROOT.querySelector('[data-own="' + kind + '"]'); if (!el) return; var v = el.value.replace(/\s+/g, ' ').trim().slice(0, 80); if (!v) { el.focus(); return; }
    var r = ownAdd(kind, v);
    if (r === 'full' && kind === 'title') { msgKind = 'info'; msg = 'You already have 5 titles. Remove one to add another.'; render(); return; }
    if (r === 'full') { render(false); return; }
    save(); render(false); var n = ROOT.querySelector('[data-own="' + kind + '"]'); if (n) n.focus();
  }
  /* adds one typed value to its list; returns 'full' when the list has no room (used by the Add button and by Continue) */
  function ownAdd(kind, v) {
    if (kind === 'title') { var tl = titleList(); if (tl.indexOf(v) >= 0) return 'ok'; if (tl.length >= 5) return 'full'; tl.push(v); V.titles = tl; clearBad('v2.titles'); }
    else if (kind === 'strength') { if (arr(V.strengthsOwn).indexOf(v) < 0 && arr(V.strengthsOwn).length >= OWN_MAX) return 'full'; V.strengthsOwn = uniq(arr(V.strengthsOwn).concat([v])); var sl = arr(V.strengths); if (sl.length < 5 && sl.indexOf(v) < 0) sl.push(v); V.strengths = sl; }
    else { V[kind] = uniq(arr(V[kind]).concat([v])).slice(0, 15); }
    return 'ok';
  }
  function clearBad(k) { bad = bad.filter(function (x) { return x !== k; }); var id = idOf(k), el = document.getElementById(id) || document.getElementById('g_' + id) || document.getElementById('a_' + k); if (el) { el.removeAttribute('aria-invalid'); el.removeAttribute('aria-describedby'); el.classList.remove('bad'); } }

  /* deal-breaker deck: drag, keys or buttons. Finding 16: answers given while a card is still flying off wait in a queue and
     are applied in order; leaving the screen applies them at once. */
  var dealQ = [], dealCommit = null, dealFlush = false;
  function answerDeal(a) {
    if (dealAnim) { dealQ.push(a); return; }
    var c = DEAL.filter(function (x) { return !V.deal[x.k]; })[0]; if (!c) { dealQ = []; return; }
    var el = document.getElementById('i2card'), tm = null, did = false;
    var commit = function () {
      if (did) return; did = true; clearTimeout(tm); dealAnim = false; dealCommit = null;
      V.deal[c.k] = a; save(); buzz();
      if (!dealFlush && S[cur].id === 'deal') render(false);
      if (dealQ.length) answerDeal(dealQ.shift());
    };
    if (el && !dealFlush && !RM() && el.animate) {
      dealAnim = true; dealCommit = commit;
      el.animate([{ transform: el.style.transform || 'none', opacity: 1 }, { transform: 'translateX(' + (a === 'no' ? -420 : 420) + 'px) rotate(' + (a === 'no' ? -14 : 14) + 'deg)', opacity: 0 }], { duration: dealQ.length ? 110 : 220, easing: 'ease-in' }).onfinish = commit;
      tm = setTimeout(commit, 600);
    } else commit();
  }
  function flushDeal() { if (!dealAnim && !dealQ.length) return; dealFlush = true; try { if (dealCommit) dealCommit(); while (dealQ.length) answerDeal(dealQ.shift()); } finally { dealFlush = false; } }
  function bindDeck(el) {
    var x0 = null, dx = 0;
    el.addEventListener('pointerdown', function (e) { x0 = e.clientX; dx = 0; try { el.setPointerCapture(e.pointerId); } catch (er) {} });
    el.addEventListener('pointermove', function (e) { if (x0 == null) return; dx = e.clientX - x0; el.style.transform = 'translateX(' + dx + 'px) rotate(' + (dx / 24) + 'deg)'; el.classList.toggle('lean-no', dx < -30); el.classList.toggle('lean-ok', dx > 30); });
    var end = function () { if (x0 == null) return; x0 = null; if (Math.abs(dx) > 90) answerDeal(dx < 0 ? 'no' : 'ok'); else { el.style.transform = ''; el.classList.remove('lean-no', 'lean-ok'); } };
    el.addEventListener('pointerup', end); el.addEventListener('pointercancel', end);
  }
  /* rank: drag and drop with the up/down buttons as the always-available way */
  function bindRank(ol) {
    var from = null;
    ol.addEventListener('dragstart', function (e) { var li = e.target.closest('li'); if (!li) return; from = +li.dataset.r; try { e.dataTransfer.setData('text/plain', String(from)); e.dataTransfer.effectAllowed = 'move'; } catch (er) {} });
    ol.addEventListener('dragover', function (e) { if (from != null) e.preventDefault(); });
    ol.addEventListener('drop', function (e) { e.preventDefault(); var li = e.target.closest('li'); if (!li || from == null) return; var to = +li.dataset.r, r = V.rank.slice(), x = r.splice(from, 1)[0]; r.splice(to, 0, x); V.rank = r; from = null; save(); render(false); });
  }
  /* voice input */
  function listen(k, btn) {
    if (!SR) return; var r; try { r = new SR(); } catch (e) { return; }
    r.lang = 'en-US'; r.interimResults = false; r.maxAlternatives = 1;
    btn.classList.add('on'); btn.querySelector('span').textContent = 'Listening…';
    r.onresult = function (ev) { var t = ev.results[0][0].transcript; var prev = String(get(k) || '').trim(); set(k, (prev ? prev + ' ' : '') + t); save(); };
    r.onend = function () { render(false); };
    r.onerror = function () { render(false); };
    try { r.start(); } catch (e) { render(false); }
  }
  /* drag a file onto the drop zone */
  document.addEventListener('dragover', function (e) { if (e.target.closest && e.target.closest('#i2drop')) { e.preventDefault(); e.target.closest('#i2drop').classList.add('over'); } });
  document.addEventListener('dragleave', function (e) { var z = e.target.closest && e.target.closest('#i2drop'); if (z) z.classList.remove('over'); });
  document.addEventListener('drop', function (e) { var z = e.target.closest && e.target.closest('#i2drop'); if (!z) return; e.preventDefault(); z.classList.remove('over'); onFile(e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]); });

  /* start: never past the first screen with a missing required answer, never straight onto Confirm (at most the review), and a
     hidden screen falls back to the nearest earlier one, not to the welcome (finding 8) */
  /* questions that became required on Dec 9, 2026 (C16): an older draft taken back to one of them is told why, once; an older
     draft taken back to the location screen (r1) is told what to add or check there */
  var ADDED_REQ = ['education', 'v2.whyShare', 'v2.proudestWin', 'gapWords'], addedAt = -1, addedText = '';
  function startAt() {
    if (!(cur >= 0) || cur >= S.length) cur = 0;
    cur = Math.min(cur, idx('review'));
    addedAt = -1;
    for (var i = 0; i < cur; i++) if (visible(i) && needOf(S[i]).length) {
      var nd = needOf(S[i]);
      addedText = S[i].id === 'where' ? locNote(nd) : nd.some(function (k) { return ADDED_REQ.indexOf(k) >= 0; }) ? 'We added a question since you started.' : '';
      if (addedText) addedAt = i; cur = i; break;
    }
    while (cur > 0 && !visible(cur)) cur--;
  }
  function useState(st) { D = st; V = D.v2; fixMod(); file = null; parsed = null; parsing = false; readOk = false; noFileOk = false; askNoRes = false; cur = atToCur(D._at); startAt(); }
  function hasLocal() { return !!(D._saved && (String(D.name || '').trim() || String(D.email || '').trim() || V.field)); }
  /* "finish later" link: /start/v2/?d=<key> (backend v1.27 intakeDraftLoad). Never in PREVIEW. The emailed answers replace the
     ones on this device as a whole; when this device already has answers, the person picks one set. The two are never mixed. */
  var dkey = null; try { dkey = new URLSearchParams(location.search).get('d'); } catch (e) {}
  function dropKey() { try { var u = new URL(location.href); u.searchParams.delete('d'); history.replaceState(history.state, '', u.pathname + u.search + u.hash); } catch (e) {} }
  var pendingDraft = null;
  function shell(inner) { ROOT.innerHTML = pathbar(0) + '<div class="i2-card-wrap"><section class="i2-sheet" data-screen="draft" aria-labelledby="i2title i2q"><p class="i2-step" id="i2title">Welcome back</p>' + inner + '</section></div>'; var q = document.getElementById('i2q'); if (q) try { q.focus({ preventScroll: true }); } catch (e) {} }
  /* round 3: the backend hands a draft out without using it up; this tells it the answers were applied or set aside */
  function draftDone() { if (PREVIEW || !/^[a-z0-9]{40}$/.test(String(dkey || ''))) return; try { post({ action: 'intakeDraftDone', key: dkey }).catch(function () {}); } catch (e) {} }
  /* round 4: applied only after a tap (a link scanner opening the page never uses the link up), and done is sent only when the
     saved copy reads back; if this browser will not save, the answers stay in the tab and the link keeps working */
  function applyDraft() {
    var st = cleanState(pendingDraft); pendingDraft = null; useState(st);
    if (save(true)) { dropKey(); draftDone(); msgKind = 'info'; msg = 'Your emailed answers are here, so you can pick up where you left off.' + (lostResume() ? ' Please attach your resume again; files are not saved in the link.' : ''); }
    else { msgKind = 'err'; msg = 'Your browser is not letting this page save your answers, so keep this tab open until you send the form.'; }
    render();
  }
  var USED = 'That link has already been used or has expired. If you opened it on another device, your answers are there. Otherwise you can start a fresh form here.';
  /* after 'expired', look again: another tab or window may have just opened these answers and saved them */
  function expired() {
    dropKey(); refreshFromStorage(false);
    var newer = (Number(D._saved) || 0) > startBase;
    if (!hasLocal()) cur = 0; else cur = atToCur(D._at); startAt(); msgKind = 'info';
    msg = hasLocal() && newer ? 'Your saved answers were opened in another tab or window. Here they are.' : hasLocal() ? 'That link has already been used or has expired. The answers saved on this device are still here.' : USED;
    render(false);
  }
  /* round 5: nothing is asked of the backend until the person taps Open or Use. The live backend starts a 60-minute clock on the
     first load, so a link scanner or a quick look must never load it. Keep sends only done (always ok) and makes no load call.
     ?d= leaves the address bar only once the draft is applied or set aside, or the link is used, expired or malformed; on a
     timeout or busy answer it stays, so a reload tries again. */
  var loadingDraft = false;
  function loadDraft() {
    if (loadingDraft) return; loadingDraft = true;
    shell('<p class="i2-reading" role="status"><span class="i2-dots" aria-hidden="true"><i></i><i></i><i></i></span>Opening your saved answers…</p>');
    post({ action: 'intakeDraftLoad', key: dkey }, 45000).then(function (d) {
      loadingDraft = false;
      if (d && d.ok && d.draft && typeof d.draft === 'object' && !Array.isArray(d.draft)) { pendingDraft = d.draft; applyDraft(); return; }
      if (d && d.error === 'expired') { expired(); return; }
      /* an old backend that does not know the action: after two such answers for the same link, treat it as used or expired */
      if (d && d.error === 'unknown action') { var uk = 'sp_i2_unk_' + dkey, un = 0; try { un = Number(sessionStorage.getItem(uk)) + 1; sessionStorage.setItem(uk, String(un)); } catch (e) {} if (un >= 2) { expired(); return; } }
      refreshFromStorage(false); cur = atToCur(D._at); startAt(); msgKind = 'info'; msg = 'We could not open your saved answers just now, so you are seeing the answers on this device. Reload this page in a few minutes to try the link again.'; render(false);
    }).catch(function (e) {
      loadingDraft = false; refreshFromStorage(false); cur = atToCur(D._at); startAt(); msgKind = 'info';
      msg = (e && e.name === 'AbortError' ? 'Your saved answers are taking too long to open' : 'We could not reach our server to open your saved answers') + ', so you are seeing the answers on this device. Reload this page to try the link again.';
      render(false);
    });
  }
  ROOT.addEventListener('click', function (e) {
    var b = e.target.closest('[data-draft]'); if (!b || loadingDraft || !dkey || !ROOT.querySelector('[data-screen="draft"]')) return;
    if (b.getAttribute('data-draft') === 'use') { loadDraft(); return; }
    dropKey(); draftDone(); dkey = null; startAt(); save(); msgKind = 'info'; msg = 'We kept the answers on this device. The emailed answers were set aside and that link will no longer work.'; render();
  });
  /* round 6: another tab or window saved newer answers. On the ready or choice screen, show the right screen for what is now
     on this device; in the form, take the newer copy. */
  window.addEventListener('storage', function (e) {
    if (e.key !== KEY || !e.newValue || loadingDraft) return;
    var o = storedCopy(); if (!o || (Number(o._saved) || 0) <= base) return;
    if (ROOT.querySelector('[data-screen="draft"]')) { refreshFromStorage(false); if (dkey) draftScreen(); return; }
    refreshFromStorage(true);
  });
  function draftScreen() {
    if (!hasLocal()) shell('<h2 class="i2-h" id="i2q" tabindex="-1">Your saved answers are ready</h2><p class="i2-p">Tap below to pick up where you left off.</p>' +
      '<div class="i2-ctas"><button type="button" class="btn gold" data-draft="use">Open my saved answers</button></div>');
    else shell('<h2 class="i2-h" id="i2q" tabindex="-1">Which answers do you want to use?</h2><p class="i2-p">This device already has answers saved from before. If you use the emailed answers, they replace these. We never mix the two.</p>' +
      '<div class="i2-ctas"><button type="button" class="btn gold" data-draft="use">Use the emailed answers</button><button type="button" class="btn ghost" data-draft="keep">Keep what is on this device</button></div>');
  }
  if (dkey != null && !PREVIEW) {
    if (!/^[a-z0-9]{40}$/.test(dkey)) expired();
    else draftScreen();
  } else {
    if (dkey != null) { dropKey(); msgKind = 'info'; msg = 'Preview: saved-answer links open only on the live form, so nothing was loaded.'; }
    startAt(); render(false);
  }
})();
