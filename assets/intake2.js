/* Steady Path Careers: the intake form (/start/ and /start/v2/). Short intake (Dec 9, 2026): six screens on five named stops
   (welcome, resume, titles, where and pay, contact, check and send) in place of the 35-screen form. What it no longer asks is
   asked at the client's first Yes in the portal (the answers sheet) or read from the resume by Steady Path.
   It sends the same keys with the same meanings as before, so the backend (app.intake) is unchanged; answers saved by the
   longer form (this device, or an emailed finish-later link) are still cleaned, kept and sent unchanged.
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
  /* App mode (Dec 10, 2026): the mobile app opens this form in an in-app browser sheet at ?app=1. It stays on for this browser
     tab's session (a sessionStorage flag, nothing else), so a reload or a finish-later restore in the same sheet keeps it; a
     finish-later link opened later in a normal browser is a new session and is not in app mode. In app mode the intake sends
     app: true and the done screen's main button opens the app (steadypath://signin), with the portal kept as a smaller link.
     The app also passes s, a state value (16 to 64 of A-Z a-z 0-9 _ -), kept for the tab session beside the flag and added to
     every steadypath://signin link so the app can match the hand-back to the sheet it opened. s is never sent to the backend;
     a missing or malformed s is dropped. */
  var APP_S_RX = /^[A-Za-z0-9_-]{16,64}$/;
  var APP_S = '';
  var APP = (function () {
    var on = false, q = null; try { q = new URLSearchParams(location.search); on = q.get('app') === '1'; } catch (e) {}
    try {
      if (on) { var s = q.get('s') || ''; sessionStorage.setItem('sp_i2_app', '1'); if (APP_S_RX.test(s)) { APP_S = s; sessionStorage.setItem('sp_i2_app_s', s); } else sessionStorage.removeItem('sp_i2_app_s'); }
      else if (sessionStorage.getItem('sp_i2_app') === '1') { on = true; var t = sessionStorage.getItem('sp_i2_app_s') || ''; APP_S = APP_S_RX.test(t) ? t : ''; }
    } catch (e) {}
    return on;
  })();
  var TERMS_VERSION = '2026-11-12';
  var BOOK = 'https://calendar.app.google/8wyFoDK5k6k1iamT9';

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function arr(v) { return Array.isArray(v) ? v : []; }
  function uniq(a) { var o = []; a.forEach(function (x) { if (x && o.indexOf(x) < 0) o.push(x); }); return o; }
  var mq = null; try { mq = window.matchMedia('(prefers-reduced-motion: reduce)'); } catch (e) {}
  function RM() { return mq ? mq.matches : true; }
  function buzz() { try { if (!RM() && navigator.vibrate) navigator.vibrate(8); } catch (e) {} }

  /* ---------------- options ---------------- */
  /* O: the answer lists. relocating, yesno, education and settings are asked on screen; times, urgency, settings, empTypes,
     standOut, companyTypes, shifts and software are used by cleanState() to keep only real options in drafts saved before
     the short intake. O.education must stay identical to the portal's DA_EDU (a site check compares them). DEAL, STYLE,
     STRENGTHS and F below are used the same way, to clean and send those older answers. */
  var O = {
    times: ['Mornings', 'Afternoons', 'Evenings', 'Weekends'],
    relocating: ['No, I already live here', 'Yes, to New Jersey', 'Yes, to New York', 'Yes, either one'],
    urgency: ['I need something as soon as possible', 'Soon, within a month or two', 'Steady, a few months is fine', 'Taking my time to find the right fit'],
    yesno: ['Yes', 'No'],
    education: ['High school or GED', 'Some college', "Associate's degree", "Bachelor's degree", "Master's or higher", 'Doctorate', 'Trade or certificate program', 'Prefer not to show'],
    settings: ['On site', 'Hybrid', 'Remote', 'Open to all'],
    empTypes: ['Full-time', 'Part-time', 'Contract', 'Temp-to-hire', 'Per diem'],
    shifts: ['Weekday days', 'Evenings', 'Overnights', 'Weekends', 'Rotating shifts'],
    standOut: ['Health insurance', 'Dental and vision coverage', 'Retirement plan or 401(k) match', 'Generous paid time off', 'Flexible hours', 'Ability to work remote', 'Hybrid schedule', 'One location (not split across offices)', 'Guaranteed base pay (not commission or production only)', 'Signing bonus', 'Paid training or continuing education', 'Clear path to promotion', 'Tuition help', 'Short commute', 'Weekends off', 'Stable, established employer', 'Mission-driven organization'],
    companyTypes: ['Startup', 'Mid-size company', 'Large corporation', 'Government', 'Nonprofit', 'Healthcare system', 'Private practice', 'No preference'],
    software: ['Microsoft Office (Word, Excel, Outlook)', 'Google Workspace', 'Workday', 'ADP', 'UKG', 'SAP', 'Oracle', 'Dayforce', 'NetSuite', 'QuickBooks', 'Salesforce or another CRM', 'Epic or another medical records system', 'Zendesk or another help desk tool', 'Point of sale (POS)', 'Power BI, Tableau or SQL', 'None of these']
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

  /* Fields: name, the old "Type of work" values it stands for, suggested titles, skills, extra strengths, and its old module
     questions ([key, label, kind, options, help]). The titles screen offers the names and titles ("Browse by field"); the rest
     is used to clean and send answers from drafts saved before the short intake. */
  var F = {
    clinical: { t: 'Healthcare, clinical', s: 'Dentists, doctors, PAs, therapists', old: ['Dental'],
      titles: ['General Dentist', 'Associate Dentist', 'Lead Dentist', 'Dental Director', 'Physician Assistant', 'Physical Therapist', 'Primary Care Physician'],
      skills: ['Treatment planning', 'Restorative care', 'Endodontics', 'Oral surgery', 'Implants', 'Invisalign or clear aligners', 'Pediatric patients', 'Patients with special needs', 'Infection control', 'Digital imaging'],
      str: ['Patient education', 'Chairside manner'],
      mod: [
        [['specialty', 'Your specialty', 'one', ['General dentistry', 'Pediatric dentistry', 'Orthodontics', 'Oral surgery', 'Endodontics', 'Periodontics', 'Prosthodontics', 'Primary care', 'Internal medicine', 'Pediatrics', 'Emergency medicine', 'Physician assistant', 'Physical therapy', 'Occupational therapy', 'Speech therapy', 'Pharmacy', 'Something else']]],
        [['licStates', 'States where you hold a license', 'many', ['New York', 'New Jersey', 'Connecticut', 'Pennsylvania', 'Another state']], ['licStatus', 'License status', 'one', ['Active', 'Pending', 'Expired']], ['board', 'Board certified?', 'one', ['Yes', 'In progress', 'No', 'Not applicable']]],
        [['practice', 'Where would you like to work?', 'many', ['Private practice', 'Group practice', 'Hospital', 'DSO or corporate group', 'Community health center', 'Academic or teaching']], ['volume', 'Patient volume you prefer', 'one', ['Lighter', 'Moderate', 'High volume', 'No preference']]],
        [['ownership', 'Interested in an ownership or partnership track?', 'one', ['Yes', 'Maybe later', 'No']], ['call', 'On-call schedule', 'one', ['None, please', 'Occasional is fine', 'Regular call is fine']], ['ehr', 'Records systems you have used', 'many', ['Dentrix', 'Eaglesoft', 'Open Dental', 'Axium', 'Epic', 'Cerner', 'athenahealth', 'eClinicalWorks', 'Something else']]]
      ] },
    nursing: { t: 'Nursing and allied health', s: 'RN, LPN, NP, CNA, MA, techs', old: ['Nursing (RN or LPN)', 'Healthcare support (CNA, medical assistant, techs, aides)'],
      titles: ['Registered Nurse', 'Licensed Practical Nurse', 'Nurse Practitioner', 'Certified Nursing Assistant', 'Medical Assistant', 'Patient Care Technician'],
      skills: ['Patient assessment', 'Medication administration', 'IV therapy', 'Wound care', 'Charting in an EHR', 'Triage', 'Care planning', 'Patient education'],
      str: ['Bedside manner', 'Calm in emergencies'],
      mod: [
        [['license', 'Your license or role', 'many', ['RN', 'LPN', 'NP', 'CNA', 'Medical assistant', 'Technician', 'Something else']], ['compact', 'Do you hold a compact (multistate) license?', 'one', ['Yes', 'No', 'Not sure']]],
        [['unit', 'Units or specialties', 'many', ['Med-surg', 'ICU', 'Emergency', 'Operating room', 'Labor and delivery', 'Pediatrics', 'Home health', 'Long-term care', 'Outpatient or clinic', 'School nurse', 'Something else']]],
        [['shiftPref', 'Shift preferences', 'many', ['Days', 'Nights', '12-hour shifts', '8-hour shifts', 'Weekends are fine']], ['certs', 'Certifications', 'many', ['BLS', 'ACLS', 'PALS', 'NRP', 'TNCC', 'CCRN', 'None yet']]]
      ] },
    it: { t: 'IT and tech', s: 'Support, network, cloud, security, dev, data', old: ['IT and tech'],
      titles: ['IT Support Specialist', 'Help Desk Technician', 'Network Administrator', 'Systems Administrator', 'Cloud Engineer', 'Security Analyst', 'Data Analyst', 'Software Developer'],
      skills: ['Troubleshooting', 'Active Directory', 'Microsoft 365 admin', 'Networking (TCP/IP, DNS)', 'Cloud (AWS or Azure)', 'Scripting', 'SQL', 'Ticketing systems', 'Security tools', 'Documentation'],
      str: ['Explaining tech simply', 'Curiosity'],
      mod: [
        [['family', 'Which kind of tech work?', 'many', ['Help desk and support', 'Network', 'Cloud', 'Security', 'Software development', 'Data and analytics', 'Systems admin', 'Project or product']]],
        [['stack', 'Tools and tech you know', 'many', ['Windows', 'Linux', 'Mac', 'Microsoft 365', 'Azure', 'AWS', 'Google Cloud', 'Active Directory', 'Cisco', 'Python', 'SQL', 'JavaScript', 'Java', 'ServiceNow', 'Jira']]],
        [['certs', 'Certifications', 'many', ['A+', 'Network+', 'Security+', 'CCNA', 'AWS', 'Azure', 'Google Cloud', 'CISSP', 'ITIL', 'In progress', 'None yet']], ['oncall', 'On-call rotations', 'one', ['No, please', 'Occasional is fine', 'Fine with it']], ['clearance', 'Security clearance', 'one', ['None', 'Public trust', 'Secret', 'Top secret', 'Could obtain one']]]
      ] },
    finance: { t: 'Finance and accounting', s: 'Accounting, payroll, AP/AR, analysts', old: ['Payroll, HR or finance'],
      titles: ['Staff Accountant', 'Senior Accountant', 'Payroll Specialist', 'Accounts Payable Specialist', 'Financial Analyst', 'Bookkeeper', 'Controller'],
      skills: ['Month-end close', 'Reconciliations', 'Payroll processing', 'Accounts payable', 'Accounts receivable', 'Financial reporting', 'Budgeting', 'Audit support', 'Tax compliance', 'Excel modeling'],
      str: ['Accuracy', 'Meeting deadlines'],
      mod: [
        [['cred', 'Credentials', 'many', ['CPA (licensed)', 'CPA (in progress)', 'CMA', 'EA', 'None']], ['industry', 'Where have you worked?', 'many', ['Public accounting', 'Corporate', 'Nonprofit', 'Government', 'Healthcare', 'Banking or financial services']]],
        [['fsoft', 'Finance software', 'many', ['QuickBooks', 'NetSuite', 'SAP', 'Oracle', 'Workday', 'ADP', 'Sage', 'Bill.com', 'Excel (advanced)', 'Excel (basic)']], ['busy', 'Busy season with long hours', 'one', ['Fine', 'I would rather not', 'No']]]
      ] },
    sales: { t: 'Sales and customer success', s: 'Account management, CSM, business development', old: ['Sales', 'Customer service'],
      titles: ['Account Executive', 'Account Manager', 'Customer Success Manager', 'Sales Representative', 'Business Development Representative', 'Sales Manager'],
      skills: ['Prospecting', 'Closing', 'Account management', 'Renewals', 'Upselling', 'Pipeline management', 'Presentations', 'Negotiation', 'Onboarding customers', 'CRM hygiene'],
      str: ['Building relationships', 'Resilience'],
      mod: [
        [['market', 'Who have you sold to?', 'many', ['Businesses (B2B)', 'Consumers (B2C)']], ['motion', 'Inside or outside sales', 'one', ['Inside', 'Outside (field)', 'Either']], ['deal', 'Typical deal size', 'one', ['Under $1,000', '$1,000 to $10,000', '$10,000 to $100,000', 'Over $100,000', 'Not sure']]],
        [['comp', 'Pay mix you are comfortable with', 'one', ['Base salary only', 'Base plus commission', 'Mostly commission is fine']], ['quota', 'Quota results, if you want to share (optional)', 'text', null, 'For example: 112% of quota in 2025']],
        [['crm', 'CRM tools', 'many', ['Salesforce', 'HubSpot', 'Microsoft Dynamics', 'Zoho', 'Something else', 'None']], ['industries', 'Industries you have sold into (optional)', 'text', null, 'For example: payroll software, insurance, telecom']]
      ] },
    insurance: { t: 'Insurance', s: 'Producers, account managers, underwriting, claims', old: ['Insurance'],
      titles: ['Commercial Lines Account Manager', 'Personal Lines Account Manager', 'Insurance Producer', 'Client Executive', 'Underwriter', 'Claims Adjuster', 'Customer Service Representative'],
      skills: ['Renewals', 'Endorsements', 'Certificates of insurance', 'Coverage reviews', 'Marketing to carriers', 'New business', 'Cross-selling', 'Claims handling', 'Agency management systems'],
      str: ['Explaining coverage clearly', 'Client retention'],
      mod: [
        [['lines', 'Lines of business', 'many', ['Personal P&C', 'Commercial P&C', 'Life', 'Health', 'Employee benefits', 'Specialty']], ['role', 'Kind of role', 'many', ['Producer', 'Account manager', 'Customer service', 'Underwriter', 'Claims', 'Agency operations']]],
        [['licStates', 'Where are you licensed?', 'many', ['New Jersey', 'New York', 'Pennsylvania', 'Connecticut', 'Other states', 'Not licensed yet']], ['book', 'Book of business', 'one', ['No book', 'A small book', 'An established book']]]
      ] },
    office: { t: 'Office, admin and HR', s: 'Reception, admin, HR, payroll support', old: ['Office and admin'],
      titles: ['Administrative Assistant', 'Office Manager', 'Executive Assistant', 'Receptionist', 'HR Generalist', 'HR Coordinator', 'Data Entry Specialist'],
      skills: ['Scheduling', 'Data entry', 'Phones and front desk', 'Record keeping', 'Onboarding new hires', 'Benefits administration', 'Recruiting coordination', 'Invoicing', 'Event planning'],
      str: ['Keeping things organized', 'Discretion'],
      mod: [
        [['role', 'Kind of role', 'many', ['Front desk or reception', 'Admin assistant', 'Office manager', 'Executive assistant', 'Data entry', 'HR generalist', 'Recruiting', 'Payroll']], ['side', 'Front desk or back office', 'one', ['Front desk', 'Back office', 'Either']]],
        [['typing', 'Typing and data entry', 'one', ['Basic', 'Comfortable', 'Fast and accurate']], ['hrCerts', 'HR certifications', 'many', ['SHRM-CP', 'SHRM-SCP', 'PHR', 'SPHR', 'None']]]
      ] },
    trades: { t: 'Skilled trades and construction', s: 'Electrical, plumbing, HVAC, maintenance', old: ['Construction and skilled trades', 'Facilities and maintenance'],
      titles: ['Electrician', 'Plumber', 'HVAC Technician', 'Maintenance Technician', 'Carpenter', 'Welder', 'Construction Laborer', 'Foreman'],
      skills: ['Reading blueprints', 'Preventive maintenance', 'Troubleshooting', 'Code compliance', 'Power tools', 'Safety practices', 'Estimating', 'Leading a crew'],
      str: ['Safety first', 'Working with my hands'],
      mod: [
        [['trade', 'Your trade', 'many', ['Electrician', 'Plumber', 'HVAC', 'Carpenter', 'Welder', 'General construction', 'Maintenance', 'Painter', 'Something else']], ['status', 'License or union status', 'many', ['Licensed', 'Apprentice', 'Union member', 'None yet']]],
        [['tools', 'Your own tools', 'one', ['Full set', 'Some tools', 'None']], ['vehicle', "Valid driver's license and your own vehicle?", 'one', ['Yes', 'License only', 'No']], ['osha', 'OSHA training', 'many', ['OSHA 10', 'OSHA 30', 'None']], ['radius', 'How far will you go for job sites?', 'one', ['Local only', 'Up to 30 miles', 'Up to 60 miles', 'Anywhere in NJ or NY']]]
      ] },
    education: { t: 'Education', s: 'Teachers, aides, school staff', old: ['Education and school jobs'],
      titles: ['Teacher', 'Special Education Teacher', 'Teacher Assistant', 'Paraprofessional', 'Substitute Teacher', 'School Counselor'],
      skills: ['Lesson planning', 'Classroom management', 'IEPs', 'Differentiated instruction', 'Parent communication', 'Assessment', 'Google Classroom'],
      str: ['Patience', 'Encouraging others'],
      mod: [
        [['role', 'Kind of role', 'many', ['Teacher', 'Paraprofessional or aide', 'Substitute', 'Special education', 'Counselor', 'Administrator', 'College or university']], ['cert', 'Teaching certification', 'one', ['Certified', 'In progress', 'Not certified']]],
        [['grades', 'Grade levels', 'many', ['Pre-K', 'Elementary', 'Middle school', 'High school', 'College']], ['subjects', 'Subjects (optional)', 'text', null, 'For example: math, ESL, special education'], ['schoolType', 'School type', 'many', ['Public', 'Private', 'Charter']], ['calendar', 'Schedule', 'one', ['School year', 'Year-round', 'Either']]]
      ] },
    retail: { t: 'Retail, hospitality and service', s: 'Stores, restaurants, hotels, service', old: ['Retail', 'Hospitality and food service'],
      titles: ['Store Manager', 'Assistant Store Manager', 'Sales Associate', 'Shift Supervisor', 'Restaurant Manager', 'Front Desk Agent'],
      skills: ['Customer service', 'Cash handling', 'Opening and closing', 'Inventory', 'Visual merchandising', 'Scheduling staff', 'Hitting sales goals'],
      str: ['Friendly under pressure', 'Reliability'],
      mod: [
        [['area', 'Where would you like to work?', 'many', ['Retail store', 'Restaurant or food service', 'Hotel', 'Customer service desk', 'Personal services']], ['level', 'Management or floor', 'one', ['Management', 'Floor or staff', 'Either']]],
        [['weekends', 'Weekends and holidays', 'one', ['Fine', 'Some are fine', 'No']], ['physical', 'On your feet all day', 'one', ['Fine', 'Light duty preferred']]]
      ] },
    logistics: { t: 'Logistics, warehouse and drivers', s: 'Warehouse, forklift, CDL, delivery', old: ['Warehouse and logistics', 'Driving (CDL or delivery)'],
      titles: ['Warehouse Associate', 'Forklift Operator', 'CDL Driver', 'Delivery Driver', 'Dispatcher', 'Inventory Specialist', 'Warehouse Supervisor'],
      skills: ['Picking and packing', 'Shipping and receiving', 'Inventory counts', 'Forklift', 'Pallet jack', 'Route planning', 'Safety rules', 'Scanners and WMS'],
      str: ['Dependable', 'Safety first'],
      mod: [
        [['role', 'Kind of role', 'many', ['Warehouse associate', 'Forklift operator', 'CDL driver', 'Delivery driver (non-CDL)', 'Dispatcher', 'Inventory or supply chain', 'Supervisor']]],
        [['cdl', 'CDL', 'one', ['Class A', 'Class B', 'None']], ['endorse', 'Endorsements (if any)', 'many', ['Hazmat', 'Tanker', 'Doubles or triples', 'Passenger', 'None']], ['forklift', 'Forklift certified?', 'one', ['Yes', 'No']], ['lifting', 'Lifting comfort', 'one', ['Up to 25 lb', 'Up to 50 lb', 'Over 50 lb']]]
      ] },
    legal: { t: 'Legal', s: 'Attorneys, paralegals, legal assistants', old: ['Other'],
      titles: ['Paralegal', 'Legal Assistant', 'Associate Attorney', 'Compliance Specialist', 'Contracts Administrator', 'Litigation Paralegal'],
      skills: ['Legal research', 'Drafting', 'E-filing', 'Discovery', 'Case management software', 'Contract review', 'Client intake', 'Calendaring deadlines'],
      str: ['Precise writing', 'Confidentiality'],
      mod: [
        [['role', 'Kind of role', 'many', ['Attorney', 'Paralegal', 'Legal assistant', 'Compliance', 'Contracts administration']], ['bar', 'Bar admissions', 'many', ['New York', 'New Jersey', 'Another state', 'None']]],
        [['areas', 'Practice areas', 'many', ['Litigation', 'Corporate', 'Real estate', 'Family', 'Immigration', 'Employment', 'Intellectual property', 'Personal injury', 'Something else']], ['where', 'Firm or in-house', 'one', ['Law firm', 'In-house', 'Government', 'Either']]]
      ] },
    other: { t: 'Something else', s: 'Tell us in your own words', old: ['Other'],
      titles: [], skills: [], str: [],
      mod: [
        [['describe', 'Describe the work you do or want', 'area', null, 'For example: security officer, social services caseworker, government clerk. We may text you a quick question.']]
      ] }
  };
  var FIELDS = ['clinical', 'nursing', 'it', 'finance', 'sales', 'insurance', 'office', 'trades', 'education', 'retail', 'logistics', 'legal', 'other'];

  /* ---------------- icons (inline SVG, 24 box) ---------------- */
  var IC = {
    shield: '<path d="M12 2l8 3v6c0 5-3.4 9.4-8 11-4.6-1.6-8-6-8-11V5z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    clip: '<rect x="5" y="4" width="14" height="18" rx="2"/><rect x="9" y="2" width="6" height="4" rx="1"/><path d="M8 11h8M8 15h8M8 19h5"/>',
    pin: '<path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>',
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
  var cur = 0 /* set from the saved place once the screens exist (atToCur) */, file = null, parsing = false, readOk = false, noFileOk = false /* "Add it later" or "Submit without it" */, askNoRes = false /* the Send confirm when no resume is attached */, leaving = false, msg = '', msgKind = '', bad = [], busy = false, sent = null, payOk = '';
  var laterOpen = false, laterBusy = false, laterMsg = '', laterKind = '', laterEmail = null /* what is typed in the finish-later email box, so a redraw keeps it */, parseT = null;
  /* in this page only, never saved: titles read from the resume, which contact boxes the resume filled, whether education came
     from the resume, what is open ("Fix this", "Browse by field", the optional links), and the one-time notes already shown
     (a one-word name, a state outside New York and New Jersey) */
  var resTitles = [], prefilled = [], goAfterRead = false /* Continue was tapped while the resume was being read */, eduRead = false, fixOpen = false, browseOpen = false, opened = {}, nameOk = '', mktOk = '';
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
  /* funnel: a random id per browser tab, nothing personal. Short intake: only the screen and its stop are sent; field is always ''
     (the backend's ievent still takes the key), so until Send nothing the person picked or typed leaves this device. */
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
    try { post({ action: 'ievent', sid: SID, screen: screen, stop: Math.max(0, Math.min(4, stop | 0)), field: '' }).catch(function () {}); } catch (e) {}
  }
  /* "finish later" draft: everything on this device except the agreement boxes, the signature, the honeypot and any file */
  function draftData() { var c = cleanState(JSON.parse(JSON.stringify(D))); c._at = curToAt(cur); return c; }

  /* ---------------- helpers that read answers ---------------- */
  function field() { return FIELDS.indexOf(V.field) >= 0 ? F[V.field] : null; }
  function fieldsAll() { return uniq([V.field].concat(arr(V.alsoOpen))).filter(function (k) { return FIELDS.indexOf(k) >= 0; }); }
  function remoteOnly() { var s = arr(V.settingsPick); return s.length === 1 && s[0] === 'Remote'; }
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
  var parseAll = typeof RR.parseFull === 'function' ? RR.parseFull : function (t) { return { profile: parseResume(t), jobs: [] }; };
  var readContact = typeof RR.contact === 'function' ? RR.contact : function () { return {}; };

  /* ---------------- screens ---------------- */
  /* Six screens, always shown, always in this order, on five named stops. */
  var STOPS = ['Welcome', 'Your resume', 'Your search', 'You', 'Send'], SHORT = ['Start', 'Resume', 'Search', 'You', 'Send'];
  /* A screen: id, stop (0-4), html(), need (the required answers: a list, or a function returning one), next or nextLabel (the button). */
  var S = [];
  function add(s) { S.push(s); }
  /* Sam (assets/sam-live.js): decorative, short timing, once per page view; the still image without the script or under reduced motion */
  var SAM_HI = '<span class="sam-live sam-c" data-pose="wave" data-move="wave" data-once="intake-hi"><img class="i2-sam" src="/img/sam/sam-wave.svg?v=sp-20261115sam" alt="" width="60" height="88" decoding="async"></span>';
  var SAM_DONE = '<span class="sam-live sam-c" data-pose="cheer" data-move="cheer" data-once="intake-done"><img class="i2-sam" src="/img/sam/sam-cheer.svg?v=sp-20261115sam" alt="" width="60" height="88" decoding="async"></span>';

  add({ id: 'welcome', stop: 0, bare: 1, html: function () {
    var resume = D._saved && D.name ? '<p class="i2-note">Welcome back, ' + esc(String(D.name).split(' ')[0]) + '. Your answers are saved on this device, so you can pick up where you left off.</p>' : '';
    return '<div class="i2-hi">' + SAM_HI + '<div><p class="i2-k">Steady Path Careers</p><h2 class="i2-h">Hi, welcome.</h2><p class="i2-p">About 3 minutes. Have your resume handy if you can.</p></div></div>' +
      '<ul class="i2-facts"><li>' + icon('spark', 'ic sm') + '<span>Free for 14 days. No card. Then $99 a month only if you choose to continue.</span></li><li>' + icon('shield', 'ic sm') + '<span>We never apply for you, log in as you, or contact employers.</span></li><li>' + icon('shield', 'ic sm') + '<span>We never sell your answers. Nothing goes to an employer unless you send it yourself.</span></li><li>' + icon('clip', 'ic sm') + '<span>What happens next: we go through your answers within 2 business days and email you. Matches show up in your portal.</span></li><li>' + icon('pin', 'ic sm') + '<span>We search on-site and hybrid jobs in New Jersey, New York City and nearby counties (Nassau, Suffolk, Westchester, Rockland), and remote jobs open to people in your state.</span></li></ul>' +
      '<p class="i2-note i2-saves">Your answers save on this device as you go. Until you tap Send or ask for a finish-later link, we only see which step you are on. No name, no answers.</p>' + resume +
      (PREVIEW ? '<p class="i2-warn"><b>Preview.</b> This version sends nothing. At the end you will see exactly what it would send.</p>' : '');
  }, next: 'Build my search', after: '<p class="i2-talk">Want to talk to a person first? Call or text <a href="tel:+17327590008">(732) 759-0008</a>.</p>' });

  /* the resume: a file, "I don't have a resume" (a title or a line of history), or later. What was read is shown in one line,
     and "Fix this" opens the same answers to change. */
  add({ id: 'resume', stop: 1, need: function () {
    /* r41 (m9): with no resume, we need at least a most recent job title or one line of work history to build from */
    return V.noResume && blank(D.jobNowTitle) && blank(D.history) ? ['jobNowTitle'] : [];
  }, html: function () {
    var said = readSay(), fix = file && !V.noResume;
    var st = parsing ? '<p class="i2-reading" role="status"><span class="i2-dots" aria-hidden="true"><i></i><i></i><i></i></span>Reading your resume…</p>' :
      fix && readOk && said ? '<p class="i2-okline" role="status">' + icon('shield', 'ic sm') + '<span><span id="i2readsay">' + esc(said) + '</span> <button type="button" class="i2-link" data-act="fix" aria-expanded="' + fixOpen + '" aria-controls="i2fix">Fix this</button></span></p>' :
      fix ? '<p class="i2-okline" role="status">' + icon('clip', 'ic sm') + '<span>Your file is attached. We could not read it here, and that is fine. We read it ourselves. <button type="button" class="i2-link" data-act="fix" aria-expanded="' + fixOpen + '" aria-controls="i2fix">Add a few details</button></span></p>' : '';
    var lost = lostResume() ? '<div class="i2-info" id="i2lost"><b>Your resume file did not carry over.</b> ' + esc(D.resumeName) + ' was not kept when this page was reloaded or reopened. Attach it again, or tap Add it later.</div>' : '';
    var details = fix && fixOpen && !parsing ? '<div class="i2-morebox" id="i2fix"><div class="i2-two">' + inp('jobNowTitle', 'Most recent job title', 'text', { ph: 'Business Operations Analyst', ac: 'organization-title', cap: 'words' }) + inp('jobNowEmployer', 'Employer', 'text', { ph: 'AT&T', ac: 'organization', cap: 'words' }) + '</div>' +
      chips('stillThere', 'Still in that job?', O.yesno, { one: 1 }) + inp('years', 'Years of work experience', 'text', { im: 'numeric', ac: 'off', ph: '8' }) + chips('education', 'Highest education', O.education, { one: 1 }) + '</div>' : '';
    var none = V.noResume ? '<div class="i2-morebox" id="i2none"><p class="i2-p"><b>No resume? No problem.</b> We will build your resume from these. Please give us at least your most recent job title or one line of work history.</p>' +
      inp('jobNowTitle', 'Most recent job title', 'text', { ph: 'Business Operations Analyst', ac: 'organization-title', cap: 'words' }) +
      inp('history', 'Anything about your work history (optional)', 'area', { ph: 'Comfort Dental, General Dentist, Nov 2024 to Mar 2025…' }) + '</div>' :
      '<button type="button" class="i2-link" data-act="noresume">I don\'t have a resume</button>';
    return h('Start with your resume', 'PDF or Word (.docx) reads best. It is read on this device to fill in the next steps.') + lost +
      '<label class="i2-drop" id="i2drop"><input type="file" id="i2file" accept=".pdf,.doc,.docx,.rtf,.txt"><span class="i2-dropin">' + icon('clip', 'ic') +
      '<b>' + (file ? esc(file.name) : D.resumeName ? 'Attach ' + esc(D.resumeName) + ' again' : 'Tap to choose a file') + '</b><span>' + (file ? 'Tap to change it' : 'or drag it here. PDF, Word, .rtf or .txt, up to 10 MB.') + '</span></span></label>' +
      '<p class="i2-note">In Google Docs: File, then Download, then PDF.</p>' + st + details + none;
  }, nextLabel: function () { return file || V.noResume ? 'Continue' : 'Add it later'; } });

  add({ id: 'titles', stop: 2, need: ['v2.titles'], html: function () {
    var on = titleList(), f = field(), seen = [];
    var group = function (label, list) {
      list = list.filter(function (t) { return seen.indexOf(t) < 0; }); if (!list.length) return '';
      seen = seen.concat(list);
      return (label ? '<p class="i2-sub">' + esc(label) + '</p>' : '') + '<div class="chips">' + list.map(function (t) { var c = on.indexOf(t) >= 0, full = !c && on.length >= 5; return '<label' + (full ? ' class="off"' : '') + '><input type="checkbox" data-title="' + esc(t) + '"' + (c ? ' checked' : '') + (full ? ' disabled' : '') + '>' + esc(t) + '</label>'; }).join('') + '</div>';
    };
    var chipsHtml = group('From your resume', resTitles) + group(f && f.titles.length ? F[V.field].t : '', f ? f.titles : []) + group('Your picks', on);
    var br = browseOpen || !!f;
    return h('What jobs should we find?', 'Pick 2 to 5. Add your own if one is missing.') +
      '<div id="g_f_v2_titles" role="group" aria-label="Job titles">' + chipsHtml + '</div>' +
      addOwn('title', 'Add a title', 'Payroll Analyst') + '<p class="i2-count" aria-live="polite">' + on.length + ' of 5 picked' + (on.length < 2 ? ', pick at least 2' : '') + '</p>' +
      '<div class="i2-more"><button type="button" class="i2-link" data-act="browse" aria-expanded="' + br + '" aria-controls="i2fields">Need ideas? Browse by field</button>' +
      (br ? '<div class="chips i2-fields" id="i2fields" role="radiogroup" aria-label="Fields">' + FIELDS.map(function (k) { var c = V.field === k; return '<button type="button" class="i2-chipbtn' + (c ? ' on' : '') + '" role="radio" aria-checked="' + c + '" data-fld="' + k + '">' + esc(F[k].t) + '</button>'; }).join('') + '</div>' : '') + '</div>';
  } });

  /* the town cleaner and its markup are unchanged from the r1 location screen (passed review Dec 9, 2026) */
  add({ id: 'where', stop: 2, need: ['city', 'locBad', 'locMismatch', 'locComma', 'locState', 'locZip', 'locConfirm', 'v2.settingsPick', 'v2.payFloor'], html: function () {
    var l = locRaw(), hr = V.payUnit === 'Hourly';
    return h('Where, and what pay?', 'We search on-site and hybrid jobs in New Jersey, New York City and Nassau, Suffolk, Westchester and Rockland counties, and remote jobs open to people in your state.') +
      '<div class="i2-loc"><div class="q i2-loct" id="q_f_city"><label class="lab" for="f_city">Town or city <span class="req" aria-hidden="true">*</span></label><input id="f_city" data-loc="t" type="text" aria-required="true" autocomplete="address-level2" autocapitalize="words" spellcheck="false" value="' + esc(l.t) + '"></div>' +
      '<div class="q" id="q_f_locState"><label class="lab" for="f_locState">State <span class="req" aria-hidden="true">*</span></label><select id="f_locState" data-loc="s" aria-required="true" autocomplete="address-level1"><option value="">Pick one</option>' + STATES.map(function (x) { return '<option value="' + x[0] + '"' + (l.s === x[0] ? ' selected' : '') + '>' + esc(x[1]) + '</option>'; }).join('') + '</select></div>' +
      '<div class="q" id="q_f_locZip"><label class="lab" for="f_locZip">ZIP (optional)</label><input id="f_locZip" data-loc="z" type="text" inputmode="numeric" autocomplete="postal-code" autocapitalize="off" maxlength="10" value="' + esc(l.z) + '"></div></div>' +
      '<p class="i2-note" id="i2locsay" aria-live="polite">' + esc(locSay()) + '</p>' +
      '<p class="i2-note" id="i2nonus"' + (nonUS(l.t) ? '' : ' hidden') + '>Steady Path Careers works with job seekers in the United States right now.</p>' +
      '<div class="q"><div class="lab" id="l_f_v2_settingsPick">Where do you want to work? <span class="req" aria-hidden="true">*</span></div>' + cards('v2.settingsPick', O.settings) + '</div>' +
      '<div class="i2-seg" role="radiogroup" aria-label="Pay type">' + ['Yearly', 'Hourly'].map(function (u) { var on = (V.payUnit || 'Yearly') === u; return '<button type="button" role="radio" aria-checked="' + on + '" class="' + (on ? 'on' : '') + '" data-unit="' + u + '">' + u + '</button>'; }).join('') + '</div>' +
      inp('v2.payFloor', hr ? 'Lowest hourly pay you would accept' : 'Lowest pay you would accept', 'text', { req: 1, im: 'text', ac: 'off', cap: 'off', help: (hr ? 'Like 28 or 28/hr.' : 'Like 65000, 65k or 30/hr.') + ' Employers never see this.' }) +
      '<p class="i2-note" id="i2payok" aria-live="polite">' + esc(payLine()) + '</p>' +
      more('move', 'Moving soon?', function () { return chips('relocating', 'Moving to New Jersey or New York?', O.relocating, { one: 1 }) + (/^Yes/.test(D.relocating || '') ? inp('moveWhen', 'When, and to what town or area?', 'text', { ph: 'March 2027, Jersey City or Hoboken' }) : ''); }) +
      (remoteOnly() ? '' : more('commute', 'Change commute (we use about 50 miles)', function () {
        var on = commuteSet(), m = on ? Number(V.commuteMin) : 45, lab = !on ? 'Slide to choose your longest commute' : m >= 120 ? 'Any distance' : m + ' minutes each way';
        return '<div class="q"><label class="lab" for="i2com">' + esc(lab) + '</label><input type="range" id="i2com" min="15" max="120" step="15" value="' + m + '" data-range="commuteMin" aria-valuetext="' + esc(on ? lab : 'Not chosen') + '"><div class="i2-ends"><span>15 min</span><span>Any distance</span></div></div>';
      })) +
      more('skip', 'Employers to skip?', function () { return '<div class="help">A past employer, or anywhere you would rather not go. We never send you their jobs or contact them.</div>' + tags('avoid') + addOwn('avoid', 'Add an employer to skip', 'Company name'); });
  } });

  add({ id: 'contact', stop: 3, need: ['name', 'email', 'phone'], html: function () {
    /* r46: the phone stays required, because the backend refuses a submission without one */
    return h('Where should we send your matches?', 'Your email is how you sign in. No password.') +
      (prefilled.length ? '<p class="i2-info" id="i2pre">We filled these in from your resume. Please check them.</p>' : '') +
      inp('name', 'Your name, as it should appear on your resume', 'text', { ac: 'name', req: 1, cap: 'words' }) +
      inp('email', 'Email you check daily', 'email', { ac: 'email', req: 1, im: 'email' }) +
      inp('phone', 'Phone', 'tel', { ac: 'tel', req: 1, im: 'tel', ph: '732-555-0123', help: 'Only us, and only about your search.' }) +
      '<label class="i2-agree"><input type="checkbox" data-b2="textOk"' + (V.textOk ? ' checked' : '') + '><span>Optional: you may text me about my search at this number. Message and data rates may apply. Reply STOP anytime.</span></label>' +
      more('ref', 'Did someone send you our way?', function () { return inp('referred', 'Their name (optional). It helps us thank them.', 'text', { ph: 'First and last name', ac: 'off', cap: 'words' }); });
  } });

  add({ id: 'confirmSend', stop: 4, need: ['agreeTrue', 'agreeTrial', 'signature'], html: function () {
    return h('Check and send', 'Last step.') + reattach() + summary() +
      '<label class="i2-agree" id="a_agreeTrue"><input type="checkbox" data-b="agreeTrue"' + (D.agreeTrue && D.agreeAdult ? ' checked' : '') + '><span>I\'m 18 or older, and everything I entered is true. I understand nothing goes on a document unless I said it is true, and that I approve every document before it is used.</span></label>' +
      '<label class="i2-agree" id="a_agreeTrial"><input type="checkbox" data-b="agreeTrial"' + (D.agreeTrial ? ' checked' : '') + '><span>I understand it is free for 14 days, that I submit all applications myself, and that no job, interview or pay is promised. I agree to the <a href="/terms/" target="_blank" rel="noopener">Terms of Service</a> and <a href="/privacy/" target="_blank" rel="noopener">Privacy Policy</a>.</span></label>' +
      inp('signature', 'Type your name as a signature', 'text', { req: 1, ac: 'off', cap: 'words' }) +
      '<div class="hp" aria-hidden="true"><label>Website<input tabindex="-1" autocomplete="off" data-k="website"></label></div>';
  }, next: function () { return PREVIEW ? 'See what would be sent' : (busy ? 'Sending…' : 'Send'); } });
  /* the boxes: box A says both "18 or older" and "everything is true", so it sets both answers */
  var BOX = { agreeTrue: ['agreeAdult', 'agreeTrue'], agreeTrial: ['agreeTrial'] };

  /* Saved places (_at). FROZEN Dec 9, 2026: never edit these three. A saved place is an index into OLD_IDS, the order drafts were
     saved under before r46 (37 screens); 100 or more is 100 + an index into R46_ORDER, a form one script wrote briefly before
     release. OLD_TO_NEW sends each old screen to the short screen that now holds its answers, or to Send, which says the other
     answers are kept. This form writes _at as the OLD_IDS index of its own screen, so a draft it saves opens on the same screen
     in a page still running the older script (a cached copy during an update), and the other way round; the same holds for
     finish-later links, where the backend keeps _at as a plain number. startAt() then stops at the first screen with a missing
     required answer, so an old draft never skips a question. */
  var OLD_IDS = Object.freeze(['welcome', 'referred', 'contact', 'reach', 'where', 'resume', 'confirm', 'edu', 'linkedin', 'situation', 'urgency', 'auth', 'field', 'mod0', 'mod1', 'mod2', 'mod3', 'titles', 'seniority', 'skills', 'software', 'pay', 'setting', 'commute', 'schedule', 'standout', 'rank', 'companies', 'deal', 'style', 'strengths', 'win', 'why', 'know', 'docs', 'review', 'confirmSend']);
  var R46_ORDER = Object.freeze(['welcome', 'situation', 'field', 'titles', 'seniority', 'pay', 'setting', 'contact', 'reach', 'where', 'commute', 'resume', 'confirm', 'edu', 'linkedin', 'urgency', 'auth', 'mod0', 'mod1', 'mod2', 'mod3', 'skills', 'software', 'schedule', 'standout', 'rank', 'companies', 'deal', 'style', 'strengths', 'win', 'why', 'know', 'docs', 'referred', 'review', 'confirmSend']);
  var OLD_TO_NEW = Object.freeze({ welcome: 'welcome', referred: 'confirmSend', contact: 'contact', reach: 'contact', where: 'where', commute: 'where', pay: 'where', setting: 'where', seniority: 'where',
    situation: 'titles', field: 'titles', titles: 'titles', resume: 'resume', confirm: 'resume', edu: 'confirmSend', linkedin: 'confirmSend', urgency: 'confirmSend', auth: 'confirmSend',
    mod0: 'confirmSend', mod1: 'confirmSend', mod2: 'confirmSend', mod3: 'confirmSend', skills: 'confirmSend', software: 'confirmSend', schedule: 'confirmSend', standout: 'confirmSend',
    rank: 'confirmSend', companies: 'confirmSend', deal: 'confirmSend', style: 'confirmSend', strengths: 'confirmSend', win: 'confirmSend', why: 'confirmSend', know: 'confirmSend',
    docs: 'confirmSend', review: 'confirmSend', confirmSend: 'confirmSend' });
  function oldId(at) { at = Number(at); if (!(at >= 0)) return ''; return (at >= 100 ? R46_ORDER[Math.min(R46_ORDER.length - 1, Math.floor(at - 100))] : OLD_IDS[Math.floor(at)]) || ''; }
  function atToCur(at) { var id = oldId(at); return Object.prototype.hasOwnProperty.call(OLD_TO_NEW, id) ? idx(OLD_TO_NEW[id]) : 0; }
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
    var desc = o.help ? ' aria-describedby="' + id + '_h"' : '';
    var field = type === 'area' ? '<textarea id="' + id + '" data-k="' + k + '"' + desc + (o.req ? ' aria-required="true"' : '') + (o.ph ? ' placeholder="' + esc(o.ph) + '"' : '') + '>' + esc(v) + '</textarea>'
      : '<input id="' + id + '" data-k="' + k + '" type="' + type + '"' + desc + (o.req ? ' aria-required="true"' : '') + (o.im ? ' inputmode="' + o.im + '"' : '') + (o.ac ? ' autocomplete="' + o.ac + '"' : '') + ' autocapitalize="' + (o.cap || (type === 'text' ? 'sentences' : 'off')) + '"' + (type !== 'text' || o.cap === 'words' || o.cap === 'off' ? ' spellcheck="false"' : '') + ' value="' + esc(v) + '"' + (o.ph ? ' placeholder="' + esc(o.ph) + '"' : '') + '>';
    return '<div class="q" id="q_' + id + '">' + lab + help + field + '</div>';
  }
  function blank(v) { return !String(v == null ? '' : v).trim(); }
  function chips(k, label, opts, o) {
    o = o || {}; var v = get(k), id = idOf(k), one = !!o.one;
    return '<div class="q" id="q_' + id + '">' + (label ? '<div class="lab" id="l_' + id + '">' + esc(label) + (o.req ? ' <span class="req" aria-hidden="true">*</span>' : '') + '</div>' : '') + (o.help ? '<div class="help">' + esc(o.help) + '</div>' : '') +
      '<div class="chips" id="g_' + id + '" role="' + (one ? 'radiogroup' : 'group') + '"' + (label ? ' aria-labelledby="l_' + id + '"' : '') + '>' +
      opts.map(function (x) { var on = one ? v === x : arr(v).indexOf(x) >= 0; return '<label><input type="' + (one ? 'radio' : 'checkbox') + '" name="' + id + '" data-c="' + k + '" value="' + esc(x) + '"' + (on ? ' checked' : '') + '>' + esc(x) + '</label>'; }).join('') + '</div></div>';
  }
  /* pick any of the cards ("Open to all" clears the others); its label is the "l_" element above it */
  function cards(k, opts) {
    var v = arr(get(k)), id = idOf(k);
    return '<div class="i2-cards" id="g_' + id + '" role="group" aria-labelledby="l_' + id + '">' + opts.map(function (x) { var on = v.indexOf(x) >= 0; return '<button type="button" class="i2-opt' + (on ? ' on' : '') + '" role="checkbox" aria-checked="' + on + '" data-card="' + k + '" data-v="' + esc(x) + '">' + esc(x) + '</button>'; }).join('') + '</div>';
  }
  function addOwn(kind, label, ph) { var id = 'own_' + kind; return '<div class="i2-own"><label class="vh" for="' + id + '">' + esc(label) + '</label><input id="' + id + '" type="text" placeholder="' + esc(label + (ph ? ', like ' + ph : '')) + '" data-own="' + kind + '" maxlength="80"><button type="button" class="btn ghost" data-add="' + kind + '">Add</button></div>'; }
  function tags(k) { var a = arr(V[k]); return a.length ? '<div class="chips">' + a.map(function (x, i) { return '<button type="button" class="i2-chipbtn on" data-untag="' + k + '" data-i="' + i + '" aria-label="Remove ' + esc(x) + '">' + esc(x) + ' &times;</button>'; }).join('') + '</div>' : ''; }
  /* an optional part of a screen behind a link. It stays open while it holds an answer, so whatever is sent is on screen. */
  var MORE_SET = { move: function () { return !!D.relocating || !blank(D.moveWhen); }, commute: function () { return commuteSet(); }, skip: function () { return arr(V.avoid).length > 0; }, ref: function () { return !blank(D.referred); } };
  function moreOpen(k) { return !!opened[k] || MORE_SET[k](); }
  function more(k, label, body) {
    var on = moreOpen(k);
    return '<div class="i2-more"><button type="button" class="i2-link" data-open="' + k + '" aria-expanded="' + on + '" aria-controls="i2m_' + k + '">' + esc(label) + '</button>' + (on ? '<div class="i2-morebox" id="i2m_' + k + '">' + body() + '</div>' : '') + '</div>';
  }

  /* ---------------- what was read, and the check before sending ---------------- */
  /* "Account Executive at Acme Payroll, your current job, about 8 years" (and the education, unless noEdu) from the answers as
     they are now; readSay() puts "We read: " before it */
  function workSay(noEdu) {
    var t = String(D.jobNowTitle || '').trim(), e = String(D.jobNowEmployer || '').trim(), y = String(D.years || '').trim(), p = [];
    if (t || e) p.push(t && e ? t + ' at ' + e : t || e);
    if (D.stillThere === 'Yes') p.push('your current job'); else if (D.stillThere === 'No') p.push('a past job');
    if (y) p.push(/^\d+$/.test(y) ? 'about ' + y + (y === '1' ? ' year' : ' years') : y + ' years');
    if (D.education && !noEdu) p.push(D.education);
    return p.join(', ');
  }
  function readSay() { var w = workSay(); return w ? 'We read: ' + w + '.' : ''; }
  /* answers a draft saved by the longer form may hold for questions this form no longer asks: still kept and sent */
  var KEPT_STR = ['contactBy', 'endedOn', 'licenses', 'school', 'linkedin', 'start', 'workAuth', 'sponsorship', 'softwareOther', 'standOutOther', 'notWantOther', 'numbers', 'gaps', 'gapWords', 'neverMention', 'privateSearch', 'anythingElse', 'nycHybrid'];
  var KEPT_V2 = ['situation', 'urgency', 'seniority', 'payTarget', 'currentPay', 'travel', 'getThere', 'relocateAreas', 'proudestWin', 'whyShare', 'whyLooking', 'accommodations', 'resumeStyle', 'coverTone', 'linkedinMakeover', 'alsoOpen', 'empTypes', 'standOut', 'rank', 'companyTypes', 'dream', 'strengths', 'strengthsOwn', 'shifts', 'software'];
  function oldAnswers() {
    var some = function (v) { return Array.isArray(v) ? v.length > 0 : typeof v === 'boolean' ? v : !blank(v); };
    return KEPT_STR.some(function (k) { return some(D[k]); }) || arr(D.times).length > 0 || KEPT_V2.some(function (k) { return some(V[k]); }) ||
      ['skills', 'deal', 'style', 'mod'].some(function (k) { return plain(V[k]) && Object.keys(V[k]).length > 0; });
  }
  function summary() {
    var f = field(), p = payOf(V.payFloor), c = commuteSet() && !remoteOnly(), rows = [
      ['Resume', 'resume', [file ? 'Attached: ' + file.name : V.noResume ? 'No resume. We will build one from your answers.' : lostResume() ? D.resumeName + ' is not attached' : 'Not attached yet. You can add it from your portal.',
        workSay(true), blank(D.history) ? '' : 'Work history: ' + D.history, D.education ? 'Education: ' + D.education + (eduRead ? ' (from your resume)' : '') : '']],
      ['Looking for', 'titles', [titleList().join(', '), f ? 'Field: ' + f.t : '']],
      ['Where', 'where', [locSend() || locStr(), 'Work settings: ' + settingsOld().join(', '), c ? 'Commute: ' + commuteOld(V.commuteMin) : '', D.relocating ? 'Moving: ' + D.relocating + (blank(D.moveWhen) ? '' : ', ' + D.moveWhen) : '', arr(V.avoid).length ? 'Employers to skip: ' + V.avoid.join(', ') : '']],
      ['Lowest pay', 'where', [p ? paySaid(p) : '']],
      ['Contact', 'contact', [D.name, D.email, D.phone, V.textOk ? 'Texts about your search: yes' : '', blank(D.referred) ? '' : 'Sent our way by ' + D.referred]]
    ];
    return rows.map(function (r) { return '<div class="i2-rev"><div class="i2-revh"><b>' + esc(r[0]) + '</b><button type="button" class="i2-link" data-jump="' + idx(r[1]) + '" aria-label="Edit ' + esc(r[0]) + '">Edit</button></div><p>' + r[2].filter(function (x) { return !blank(x); }).map(esc).join('<br>') + '</p></div>'; }).join('') +
      (oldAnswers() ? '<p class="i2-note" id="i2kept">We also kept the other answers you gave earlier.</p>' : '');
  }
  /* finding 8: the file itself never survives a reload (only its name does), so say so where it matters */
  function lostResume() { return !file && !!D.resumeName && !V.noResume; }
  /* One gate for sending without a resume file. "I don't have a resume" (V.noResume) is a separate path and never sees it. A
     resume that was named but is no longer in this page is never sent and never reported as attached. "Add it later" on the
     resume screen counts as the choice (noFileOk); otherwise, on Send with no file, the inline confirm below shows: "Submit
     without it" sends, "Add my resume" goes back. The form can always be sent: a lost intake is worse than a late resume. */
  function reattach() {
    if (file || V.noResume) return '';
    if (noFileOk) return '<div class="i2-info" id="i2nores"><b>You chose to send without your resume.</b> We can\'t start your search until we have it. Upload it from your portal any time. <button type="button" class="i2-link" data-jump="' + idx('resume') + '">Add my resume now</button></div>';
    if (!lostResume() && !askNoRes) return '';
    return '<div class="i2-err" id="i2nores">' + (lostResume() ? '<b>Your resume is not attached.</b> ' + esc(D.resumeName) + ' did not carry over when this page was reloaded or reopened, so it will not be sent. ' : '') +
      'We can\'t start your search until we have your resume. You can submit now and upload it from your portal any time.' +
      '<div class="i2-ctas" style="margin-top:10px"><button type="button" class="btn ghost" data-act="sendnoresume">Submit without it</button><button type="button" class="btn gold" data-jump="' + idx('resume') + '">Add my resume</button></div></div>';
  }
  function idx(id) { for (var i = 0; i < S.length; i++) if (S[i].id === id) return i; return 0; }

  /* ---------------- flow ---------------- */
  function needOf(s) { var n = typeof s.need === 'function' ? s.need() : (s.need || []); return n.filter(function (k) { return missingKey(k); }); }
  function missingKey(k) {
    var v = get(k);
    if (k === 'email') return !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(String(v || '').trim());
    if (k === 'phone') return String(v || '').replace(/\D/g, '').length < 10;
    if (k === 'v2.titles') return titleList().length < 2;
    if (k === 'v2.payFloor') return !payFloorYear();
    if (k === 'city' || k === 'locState' || k === 'locZip' || k === 'locConfirm' || k === 'locComma' || k === 'locBad' || k === 'locMismatch') return locMissing().indexOf(k) >= 0;
    /* a name and a signature: at least 2 characters with a letter in it. Nothing stricter (a one-word name is asked about once, on Continue). */
    if (k === 'name' || k === 'signature') { var sg = String(v || '').trim(); return sg.length < 2 || !LETTER.test(sg); }
    if (k === 'agreeTrue') return !(D.agreeTrue && D.agreeAdult);
    return Array.isArray(v) ? !v.length : !v;
  }
  var LETTER = /[A-Za-zÀ-ɏͰ-ϿЀ-ӿ֐-ۿ぀-ヿ一-鿿가-힯]/;
  var LABEL = { name: 'your name', jobNowTitle: 'your most recent job title, or one line of work history', email: 'an email that works', phone: 'a phone number (10 digits)', locState: 'your state, so we search in the right place', locZip: 'a 5-digit ZIP, or leave it blank', locConfirm: 'a check of your town, state and ZIP (tap Continue on that screen if they are right)', 'v2.titles': 'at least 2 job titles', 'v2.settingsPick': 'where you want to work (On site, Hybrid, Remote or Open to all)', agreeTrue: 'a tick in the box that starts "I\'m 18 or older"', agreeTrial: 'a tick in the box that starts "I understand"', signature: 'your typed name as a signature (at least 2 characters, with a letter)' };

  /* answers that need their own sentence, not "Please add ..." */
  var FULLMSG = { city: 'Type the town or city you live in or want to work near.', locBad: 'Type the town or city you live in or want to work near.', locMismatch: 'That looks like a different state. Check the town and state.', locComma: 'Please type just the town or city name.' };
  function msgFor(m) { var full = uniq(m.filter(function (k) { return FULLMSG[k]; }).map(function (k) { return FULLMSG[k]; })), rest = m.filter(function (k) { return !FULLMSG[k]; }); return full.concat(rest.length ? ['Please add ' + rest.map(labelOf).join(', ') + '.'] : []).join(' '); }
  /* pay that was typed but cannot be read gets an example, not "please add" */
  function labelOf(k) {
    if (k !== 'v2.payFloor') return LABEL[k] || k;
    var f = payOf(V.payFloor);
    return blank(V.payFloor) ? 'the lowest pay you would accept' : f && f.unit === 'Yearly' && f.n < 1000 ? 'a yearly pay, or tap Hourly if ' + money2(f.n) + ' is your hourly rate' : 'a pay we can read, like 65000, 65k or 30/hr';
  }
  /* Focus (finding 4): after a full render, focus goes to the new question (or to an error); after an in-place render(false),
     it goes back to the control that was used, found again by its data attributes. */
  var FKEYS = [['card', 'v'], ['c', 'value'], ['fld'], ['title'], ['unit'], ['k'], ['own'], ['untag', 'i'], ['act'], ['open'], ['nav'], ['b'], ['b2'], ['loc'], ['range'], ['add'], ['jump']];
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
        if (!had && cur > 0) { history.replaceState({ i2: cur - 1 }, ''); history.pushState({ i2: cur }, ''); }
        else history.replaceState({ i2: cur }, '');
      } else if (cur !== histAt) { if (popping) history.replaceState({ i2: cur }, ''); else history.pushState({ i2: cur }, ''); }
      histAt = cur;
    } catch (e) {}
  }
  window.addEventListener('popstate', function (e) {
    var hs = e.state; if (!hs || typeof hs !== 'object' || typeof hs.i2 !== 'number' || histAt < 0) return;
    if (busy || sent || ROOT.querySelector('[data-screen="draft"]')) return;
    var t = Math.max(0, Math.min(S.length - 1, Math.floor(hs.i2)));
    /* Forward can never pass a screen with a missing required answer */
    for (var i = 0; i < t; i++) if (needOf(S[i]).length) { t = i; break; }
    cur = t; msg = ''; bad = []; laterOpen = false; laterMsg = ''; goAfterRead = false;
    save(); popping = true; try { render(); } finally { popping = false; }
  });
  /* a warning before leaving the page, only when there are answers and the form has not been sent */
  function hasAnswers() { return !!(String(D.name || '').trim() || String(D.email || '').trim() || String(D.phone || '').trim() || String(D.city || '').trim() || String(D.referred || '').trim() || V.field || titleList().length || file || D.resumeName); }
  window.addEventListener('beforeunload', function (e) { if (sent || leaving || !hasAnswers()) return; e.preventDefault(); e.returnValue = ''; });
  function samScan() { try { if (window.SamLive && typeof window.SamLive.scan === 'function') window.SamLive.scan(ROOT); } catch (e) {} }
  function render(focus) {
    histSync();
    var s = S[cur], st = s.stop, ae = document.activeElement, keep = focus === false ? focusSel(ae) : null, had = focus === false && ae && ROOT.contains(ae) && ae !== ROOT;
    var caret = null; try { if (keep && ae.selectionStart != null) caret = [ae.selectionStart, ae.selectionEnd]; } catch (e) {}
    var cls = msgKind === 'err' ? 'i2-err' : 'i2-info', role = msgKind === 'err' ? 'alert' : 'status';
    if (addedAt !== cur) addedAt = -1; /* the line shows only on the screen the draft opened at, until the person moves on */
    /* r1: no "Question N of M"; the five named stops never change */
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
      else { var f = q || document.getElementById('i2title'); try { f.focus({ preventScroll: true }); } catch (e) {} }
    }
    samScan();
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
    var back = cur > 0 ? '<button type="button" class="btn ghost" data-nav="back">Back</button>' : '<span></span>';
    var label = typeof s.next === 'function' ? s.next() : s.next || (s.nextLabel ? s.nextLabel() : 'Continue');
    var later = s.id === 'resume' ? '<div class="i2-later"><p>Resume on your computer? <button type="button" class="i2-link" data-act="later" aria-expanded="' + laterOpen + '" aria-controls="i2laterbox">Email me a link to finish later</button></p><p id="i2latersay">This sends your answers so far to Steady Path so the link can bring them back.</p>' + (laterOpen ? laterBox() : '') + '</div>' : '';
    return '<div class="i2-nav">' + back + '<button type="button" class="btn gold" data-nav="next"' + (busy ? ' disabled' : '') + '>' + esc(label) + '</button></div>' + later;
  }
  function laterBox() {
    var lm = laterMsg ? '<div class="' + (laterKind === 'err' ? 'i2-err' : 'i2-info') + '" id="i2latermsg" role="' + (laterKind === 'err' ? 'alert' : 'status') + '" tabindex="-1">' + laterMsg + '</div>' : '';
    return '<div class="i2-laterbox" id="i2laterbox"><p class="i2-note">We will email you a private link that opens this form where you left off. This link works for 30 days. Once you open it and pick up where you left off, it stops working. Your agreement boxes, signature and resume file are not saved in it.</p>' +
      '<div class="i2-own"><label class="vh" for="i2lateremail">Email for the link</label><input id="i2lateremail" type="email" inputmode="email" autocomplete="email" placeholder="you@example.com" value="' + esc(laterEmail != null ? laterEmail : D.email || '') + '"><button type="button" class="btn ghost" data-act="latersend"' + (laterBusy ? ' disabled' : '') + '>' + (laterBusy ? 'Sending…' : 'Send me the link') + '</button></div>' + lm + '</div>';
  }
  function pathbar(st) {
    var pts = [[20, 34], [110, 18], [200, 30], [290, 14], [380, 26]];
    var d = 'M20 34 C 60 34 70 18 110 18 S 170 30 200 30 S 250 14 290 14 S 350 26 380 26';
    var prog = S.length > 1 ? cur / (S.length - 1) : 0;
    return '<div class="i2-path" role="img" aria-label="Stop ' + (st + 1) + ' of 5, ' + esc(STOPS[st]) + '"><svg viewBox="0 0 400 52" preserveAspectRatio="xMidYMid meet" aria-hidden="true" focusable="false"><path class="i2-track" d="' + d + '"/><path class="i2-fill" pathLength="1" d="' + d + '" style="stroke-dashoffset:' + (1 - prog).toFixed(3) + '"/>' +
      pts.map(function (p, i) { return '<circle class="i2-dot' + (i < st ? ' on' : i === st ? ' now' : '') + '" cx="' + p[0] + '" cy="' + p[1] + '" r="' + (i === st ? 8 : 6) + '"/>'; }).join('') + '</svg>' +
      '<ol class="i2-stops" aria-hidden="true">' + SHORT.map(function (n, i) { return '<li class="' + (i < st ? 'on' : i === st ? 'now' : '') + '">' + esc(n) + '</li>'; }).join('') + '</ol></div>';
  }
  /* finding 11: an error or a question about the answer takes focus, so it is read out first */
  function focusFirst() {
    var t = (msg && document.getElementById('i2msg')) || document.getElementById('i2q') || document.getElementById('i2title');
    try { t.focus({ preventScroll: true }); } catch (e) {}
    var top = ROOT.getBoundingClientRect().top + (window.pageYOffset || 0) - 12;
    if (Math.abs((window.pageYOffset || 0) - top) > 40) window.scrollTo({ top: top, behavior: RM() ? 'auto' : 'smooth' });
  }
  /* finding 11: inputs, chip groups, cards and title groups all carry an id the error can point at */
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
  /* where we search on-site and hybrid jobs (the Job matcher's SERVICE AREA): New Jersey, the five New York City boroughs and
     Nassau, Suffolk, Westchester and Rockland counties; elsewhere, remote jobs only. Said once, never blocks.
     New York is told apart by the ZIP's first 3 digits only where that is certain: 100-104 (the five boroughs, with 110-114
     and 116), 106-108 (Westchester) and 110-119 (Queens, Nassau, Suffolk) are in the area; 120-149 is upstate. With no ZIP,
     or 105 and 109 (shared with Putnam and Orange counties), the note says which areas get on-site and hybrid matches. */
  var NY_IN = /^1(0[0-4678]|1\d)/, NY_OUT = /^1([2-3]\d|4\d)/;
  function mktNote() {
    var l = locNow(), s = arr(V.settingsPick), z = /^\d{5}/.test(l.z) ? l.z.slice(0, 3) : '', rem = s.indexOf('Remote') >= 0 || s.indexOf('Open to all') >= 0;
    var tail = rem ? ' Tap Continue to keep your answers.' : ' Add Remote, or tap Continue to keep your answers.';
    if (!l.s || l.s === 'NJ') return null;
    if (l.s !== 'NY') return rem ? null : { key: l.s + '|' + s.join(','), msg: 'Outside New York and New Jersey we search remote jobs.' + tail };
    if (remoteOnly() || NY_IN.test(z)) return null;
    return { key: 'NY|' + z + '|' + s.join(','), msg: NY_OUT.test(z)
      ? 'For now, in your part of New York we send remote jobs only, not on-site or hybrid jobs near you.' + tail
      : 'In New York, on-site and hybrid matches cover New York City and Nassau, Suffolk, Westchester and Rockland counties. Elsewhere in New York we send remote jobs only, not on-site or hybrid jobs.' + tail };
  }
  function go(dir) {
    goAfterRead = false;
    if (dir > 0) {
      /* r41 (M4): text typed in an "add your own" box counts. Continue adds it first instead of throwing it away. */
      var typed = ROOT.querySelectorAll('[data-own]');
      for (var ti = 0; ti < typed.length; ti++) { var tv = typed[ti].value.replace(/\s+/g, ' ').trim().slice(0, 80); if (tv && ownAdd(typed[ti].getAttribute('data-own'), tv) === 'full' && typed[ti].getAttribute('data-own') === 'title') { msgKind = 'info'; msg = 'You already have 5 titles. Remove one to add another.'; render(); return; } }
      if (typed.length) save();
      /* Send checks every screen before it, so answers saved before a question became required (an older draft or finish-later
         link) are asked for instead of being sent without them */
      if (S[cur].id === 'confirmSend' && backToMissing(0, cur)) return;
      var s = S[cur];
      /* Continue while the resume is being read: wait, and move on by itself once reading ends (fin below), so nothing the
         resume fills in can change a screen that is already showing */
      if (s.id === 'resume' && parsing) { goAfterRead = true; msgKind = 'info'; msg = 'Still reading your resume. One moment.'; render(); return; }
      if (s.id === 'where') { var ln0 = locNow(); loc = { t: ln0.t, s: ln0.s, z: ln0.z }; D.city = locStr(); locSrc = D.city; } /* the box is redrawn with this, and the line above it already showed it */
      var m = needOf(s);
      if (m.length) { bad = m; msgKind = 'err'; msg = msgFor(m); render(); return; }
      if (s.id === 'where') {
        var pq = payQuestion(), pk = (V.payUnit || 'Yearly') + '|' + V.payFloor + '|' + V.payTarget; if (pq && payOk !== pk) { payOk = pk; bad = []; msgKind = 'info'; msg = esc(pq); render(); return; }
        var mk = mktNote(); if (mk && mktOk !== mk.key) { mktOk = mk.key; bad = []; msgKind = 'info'; msg = esc(mk.msg); render(); return; }
      }
      if (s.id === 'contact') { var nm = String(D.name || '').trim(); if (nm.split(/\s+/).length < 2 && nameOk !== nm) { nameOk = nm; bad = []; msgKind = 'info'; msg = esc('Is that your full name? Tap Continue to keep it.'); render(); return; } }
      if (s.id === 'resume' && !file && !V.noResume) noFileOk = true; /* "Add it later" */
      /* the one resume gate: after the required answers are checked, so "Submit without it" really sends */
      if (s.id === 'confirmSend' && !file && !V.noResume && !noFileOk) { askNoRes = true; bad = []; msg = ''; render(); var ng = document.getElementById('i2nores'); if (ng) { ng.setAttribute('tabindex', '-1'); try { ng.focus({ preventScroll: true }); } catch (e) {} if (ng.scrollIntoView) try { ng.scrollIntoView({ block: 'nearest' }); } catch (e) {} } return; }
      if (s.id === 'confirmSend') { submit(); return; }
    }
    var j = cur + dir; if (j < 0 || j >= S.length) return;
    cur = j; msg = ''; bad = []; laterOpen = false; laterMsg = '';
    save(); render();
  }
  /* Takes the person to the first screen from `from` up to (not including) `to` that is missing a required answer, with the usual
     message, and returns true; returns false when nothing is missing. */
  function backToMissing(from, to) {
    for (var i = from; i < to; i++) {
      var m = needOf(S[i]);
      if (m.length) { cur = i; bad = m; msgKind = 'err'; msg = msgFor(m); laterOpen = false; laterMsg = ''; save(); render(); return true; }
    }
    return false;
  }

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
      version: '4', situation: V.situation || '', urgency: V.urgency || '', field: V.field ? F[V.field].t : '', alsoOpen: arr(V.alsoOpen).map(function (k) { return F[k].t; }),
      seniority: V.seniority || '', yearsExperience: String(D.years || ''), mustSkills: mustSkills, skills: haveSkills,
      payType: pf ? pf.unit : V.payUnit || 'Yearly', payFloorEntered: String(V.payFloor || ''), payTarget: tgt ? String(tgt) : '', currentPay: String(V.currentPay || ''),
      travel: V.travel || '', commuteMinutes: remoteOnly() || !commuteSet() ? '' : String(V.commuteMin), employmentTypes: et, topPriorities: arr(V.rank), companyTypes: arr(V.companyTypes),
      dreamCompanies: arr(V.dream), dealBreakers: dealList(), workStyle: STYLE.map(function (p, i) { return V.style[i] || ''; }).filter(Boolean),
      strengths: arr(V.strengths), proudestWin: V.proudestWin || '', whyShare: String(V.whyShare || '').trim().slice(0, WHY_MAX), whyLooking: V.whyLooking || '', accommodations: V.accommodations || '',
      resumeStyle: V.resumeStyle || '', coverTone: V.coverTone || '', textOk: !!V.textOk, linkedinMakeover: !!V.linkedinMakeover, resumePlan: file ? 'attached' : V.noResume ? 'build' : 'later', needsResumeBuild: !file && !!V.noResume, resumeAttached: !!file, /* r41 (B1): true only when a file is really in this page to send; a name alone is not a resume. v1.48: resumePlan tells "No resume? No problem" (build: we build it) from Skip for now or Submit without it (later: they upload it from the portal) */
      fieldAnswers: modAnswers()
    };
    if (APP) b.app = true; /* app mode only: outside it the body is unchanged */
    return b;
  }
  function modAnswers() { var f = field(), o = {}, m = modOf(); if (!f) return o; f.mod.forEach(function (sc) { sc.forEach(function (q) { var v = m[q[0]]; if (v != null && (Array.isArray(v) ? v.length : String(v).trim())) o[q[1]] = v; }); }); return o; }
  window.__i2payload = payload; /* for tests */
  window.__i2go = function (id) { cur = idx(id); msg = ''; bad = []; render(); }; /* for tests: open one screen by its id */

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
           email" is true for everyone and never says whether an email is already a client's. In app mode no web link is asked
           for: the app sends its own sign-in code. */
        if (!APP && BACKEND.kind === 'supabase' && own(d, 'clientId') && d.clientId === '' && b.email) post({ action: 'requestLink', email: b.email }).catch(function () {});
        /* the one-time app key k is taken out of the answer here and only ever goes into the steadypath:// link: never stored,
           never in an https address, never logged */
        var appKey = own(d, 'k') && typeof d.k === 'string' ? d.k : ''; delete d.k;
        sent = d; ievent('sent', 4); try { localStorage.removeItem(KEY); if (d.token) localStorage.setItem('sp_token', d.token); } catch (e) {} finish(false, appKey, b.email); return; }
      msgKind = d.error === 'recent' ? 'info' : 'err';
      msg = d.error === 'recent' ? 'An intake from this email came in a few minutes ago, so this one was not saved twice. You can <a href="/portal/">sign in to your portal</a> anytime.' :
        d.error === 'missing' ? 'A few required answers are missing: ' + esc((d.fields || []).join(', ')) + '.' :
        d.error === 'file too large' ? 'That resume file is over 10 MB. Try a PDF, or go back and choose "No resume".' : 'Something went wrong on our side. Please try again in a few minutes, or email hello@steadypathcareers.com.';
      render();
    }).catch(function () { busy = false; msgKind = 'err'; msg = 'Your intake did not send. Please check your connection and try again. Your answers are saved on this device.'; render(); });
  }
  /* app mode, no token: "Email me a sign-in link instead" asks for the usual web sign-in link, only when tapped, once */
  var linkEmail = '', linkAsked = false;
  function askLink() {
    if (!linkEmail || linkAsked) return; linkAsked = true;
    var m = document.getElementById('i2altmsg'), done = function () { if (m) m.textContent = 'We sent a sign-in link to this email. Links are limited to 5 a day.'; };
    var fail = function () { linkAsked = false; if (m) m.textContent = 'That did not send. Please check your connection and try again.'; };
    try { post({ action: 'requestLink', email: linkEmail }).then(function (d) { if (d && d.ok) done(); else fail(); }, fail); } catch (e) { fail(); }
  }
  function finish(preview, appKey, email) {
    var token = !preview && sent && sent.token ? sent.token : '';
    /* app mode: a new account opens the app with its one-time key (or, from an older backend with no key, with the email). No
       token (an email already on file, or a new account past the hourly session cap) opens the app with the email: the words are
       the same in both cases and never say whether an account exists, and the web sign-in link is sent only if they tap for it. */
    var app = APP && !preview, appUrl = app ? 'steadypath://signin?' + (token && appKey ? 'k=' + encodeURIComponent(appKey) : 'email=' + encodeURIComponent(email || '')) + (APP_S ? '&s=' + encodeURIComponent(APP_S) : '') : '';
    var lead = !app ? 'Check your email for your sign-in link. If you already have an account, we sent a sign-in link to your email. Links are limited to 5 a day.' :
      token ? 'Your account is ready. Tap Open the app to sign in.' : 'Thanks, you are all set. Tap Open the app. If you see Email me a sign-in link, tap it. We will email you a link and a 6 digit code.';
    linkEmail = app && !token ? String(email || '') : ''; linkAsked = false;
    /* Supabase (C1-B): the session is already saved on this device, so "Open my portal" carries no token in its address; the ?t=
       link stays only where the device could not keep it. Apps Script: unchanged. */
    var tokenUrl = token && !(BACKEND.kind === 'supabase' && (function () { try { return localStorage.getItem('sp_token') === token; } catch (e) { return false; } })()) ? token : '';
    var noRes = !file && !V.noResume; /* sent without a resume file (not the "I don't have a resume" path) */
    var portal = '<a class="btn gold" href="/portal/' + (tokenUrl ? '?t=' + encodeURIComponent(tokenUrl) : '') + '">Open my portal</a>';
    /* app mode: the same portal link, smaller, so the portal steps on this screen (resume upload, Find Your Fit) still have a target */
    var alt = app ? '<p class="i2-note" id="i2alt">' + portal.replace('class="btn gold"', 'class="i2-link"').replace('>Open my portal<', '>Open my portal in the browser<') +
      (linkEmail ? ' <button type="button" class="i2-link" data-act="applink">Email me a sign-in link instead</button>' : '') + '</p><p class="i2-note" id="i2altmsg" role="status"></p>' : '';
    ROOT.innerHTML = pathbar(4).replace('class="i2-path"', 'class="i2-path done"') + '<div class="i2-card-wrap"><section class="i2-sheet i2-done" aria-labelledby="i2title"><div class="i2-hi">' + SAM_DONE + '<h2 class="i2-h" id="i2title" tabindex="-1">You are in.</h2></div>' +
      '<p class="i2-p"' + (app ? ' id="i2app"' : '') + '>' + lead + ' We set up your search within 2 business days and email you the job titles we suggest. We aim for 5 to 10 matches a week. When you say Yes to a job, we ask a few quick questions for your documents. Your resume, cover letter and interview prep usually arrive within 1 to 2 business days of your Yes.</p>' +
      (noRes ? '<div class="i2-info" id="i2upl"><b>Your search starts once you upload your resume.</b> Open your portal and tap Upload my resume on the Home screen. You can also find it in Your search settings, under Your resume.' + (token ? '' : ' If the portal asks you to sign in, use the email you gave on this form.') + '</div>' : '') +
      /* r46: true while the backend property FIT is on (the portal shows Find Your Fit to every client then). It was on when this shipped. */
      '<p class="i2-note i2-wait" id="i2wait">While you wait: take Find Your Fit in your portal.</p>' +
      '<div class="i2-ctas">' + (preview ? '' : app ? '<a class="btn gold" href="' + esc(appUrl) + '">Open the app</a>' : portal) + '<a class="btn ghost" href="' + BOOK + '" target="_blank" rel="noopener">Book an optional intro call</a></div>' + alt +
      (preview ? '<details class="i2-sent" open><summary>Preview: what this would send</summary><p class="i2-note">Every field the current form sends is here with the same name. The new answers are under "v2". The resume file itself is attached only when it is really sent.</p><pre>' + esc(JSON.stringify(sent, null, 2)) + '</pre><button type="button" class="btn ghost" data-act="restart">Start the preview over</button></details>' : '') +
      '</section></div>';
    samScan();
    try { document.getElementById('i2title').focus({ preventScroll: true }); } catch (e) {}
    try { if (window.SPFX && window.SPFX.burst && !RM()) { var r = ROOT.getBoundingClientRect(); window.SPFX.burst(r.left + r.width / 2, Math.max(60, r.top + 60), { n: 22 }); } } catch (e) {}
    window.scrollTo({ top: ROOT.getBoundingClientRect().top + (window.pageYOffset || 0) - 12, behavior: RM() ? 'auto' : 'smooth' });
  }

  /* ---------------- events ---------------- */
  function onFile(f) {
    if (!f) return;
    /* r41 (m8): only resume file types are taken */
    if (!/\.(pdf|docx|doc|txt|rtf)$/i.test(String(f.name || ''))) { msgKind = 'err'; msg = 'That kind of file will not work here. Please choose a PDF, a Word file (.docx or .doc), or a .rtf or .txt file. Or tap "I don\'t have a resume".'; render(); return; }
    if (f.size > 10 * 1024 * 1024) { msgKind = 'err'; msg = 'That file is over 10 MB. Please choose a smaller file, or tap "I don\'t have a resume".'; render(); return; }
    file = f; D.resumeName = f.name; V.noResume = false; noFileOk = false; goAfterRead = false; readOk = false; parsing = true; fixOpen = false; msg = ''; save(); render(false);
    var mine = f, done = false;
    var fin = function (full, read, text) {
      if (done || file !== mine) return; done = true; clearTimeout(parseT);
      var p = (full && full.profile) || {};
      parsing = false; readOk = !!read; /* "We read" is said only after the text really was read */
      /* Fill only blanks (never overwrite something the client typed), and only what the "We read" line shows. School, licenses
         and LinkedIn are not filled from here: they are asked at the first Yes or read by Steady Path, never sent unseen. */
      if (!D.jobNowTitle && p.title) D.jobNowTitle = p.title; if (!D.jobNowEmployer && p.employer) D.jobNowEmployer = p.employer;
      if (!D.stillThere && p.current) D.stillThere = p.current; if (!D.years && p.years) D.years = p.years;
      if (!D.education && p.education) { D.education = p.education; eduRead = true; }
      /* the contact screen's boxes, also only where blank; that screen says they came from the resume */
      var c = text ? readContact(text) : {};
      ['name', 'email', 'phone'].forEach(function (k) { if (blank(D[k]) && c && typeof c[k] === 'string' && c[k] && prefilled.indexOf(k) < 0) { D[k] = c[k]; prefilled.push(k); } });
      /* up to 3 titles held, offered (unticked) on the titles screen */
      resTitles = uniq(arr(full && full.jobs).map(function (j) { return String(j && j.title || '').trim(); }).filter(String)).slice(0, 3);
      save();
      if (S[cur].id === 'resume') { if (msgKind === 'info' && /^Still reading/.test(msg)) msg = ''; if (goAfterRead) { go(1); return; } render(false); }
      goAfterRead = false;
    };
    /* a file that takes too long counts as unreadable, so nobody waits forever (one timer, cleared when reading ends) */
    clearTimeout(parseT); parseT = setTimeout(function () { fin(null); }, 20000);
    fileText(f).then(function (t) { fin(parseAll(t), !!String(t || '').trim(), t); }).catch(function () { fin(null); });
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
      if (k === 'education') eduRead = false;
      buzz(); clearBad(k); save();
      if (['relocating', 'stillThere', 'education'].indexOf(k) >= 0) render(false);
      return;
    }
    if (t.dataset.b) { if (!own(BOX, t.dataset.b)) return; BOX[t.dataset.b].forEach(function (k) { D[k] = t.checked; }); clearBad(t.dataset.b); save(); return; }
    if (t.dataset.b2) { V[t.dataset.b2] = t.checked; save(); return; }
    if (t.dataset.title != null) { var tl = titleList().filter(function (x) { return x !== t.dataset.title; }); if (t.checked && tl.length < 5) tl.push(t.dataset.title); V.titles = tl; clearBad('v2.titles'); save(); render(false); return; }
  });
  /* the visitor is doing something else on the resume screen (a field focused or typed in): Continue tapped while the resume
     was being read no longer moves on by itself */
  ROOT.addEventListener('focusin', function (e) { var t = e.target; if (goAfterRead && t && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName)) goAfterRead = false; });
  ROOT.addEventListener('input', function (e) {
    var t = e.target;
    goAfterRead = false;
    if (t.id === 'i2lateremail') { laterEmail = t.value; return; }
    if (t.dataset.loc) {
      var lk = t.dataset.loc; locSet(lk, t.value); /* the non-US line changes while typing, never on leaving the box, so a tap on Continue never moves under the finger */
      if (lk === 't') { ['city', 'locBad', 'locMismatch', 'locComma'].forEach(clearBad); var nu = document.getElementById('i2nonus'); if (nu) nu.hidden = !nonUS(t.value); } else clearBad(lk === 'z' ? 'locZip' : 'locState'); sayLoc();
      save(); return;
    }
    if (t.dataset.k) { set(t.dataset.k, t.value); clearBad(t.dataset.k);
      var rs = document.getElementById('i2readsay'); if (rs) rs.textContent = readSay(); /* "We read" says what is now in the boxes */
      if (t.dataset.k === 'v2.payFloor') {
        payOk = '';
        /* a unit typed in the lowest-pay box ("30/hr", "65000/yr") moves the Yearly/Hourly toggle to match */
        var pp = payParse(t.value);
        if (pp && pp.unit && pp.unit !== (V.payUnit || 'Yearly')) { V.payUnit = pp.unit; save(); render(false); return; }
        var pl = document.getElementById('i2payok'); if (pl) pl.textContent = payLine();
      }
      save(); return; }
    if (t.dataset.range === 'commuteMin') { var v = +t.value; V.commuteMin = v; save();
      var lab = v >= 120 ? 'Any distance' : v + ' minutes each way'; t.setAttribute('aria-valuetext', lab); var l = ROOT.querySelector('label[for="' + t.id + '"]'); if (l) l.textContent = lab; }
  });
  ROOT.addEventListener('keydown', function (e) {
    var t = e.target;
    if (t.id === 'i2lateremail' && e.key === 'Enter') { e.preventDefault(); sendLater(); return; }
    if (t.dataset && t.dataset.own != null && e.key === 'Enter') { e.preventDefault(); addOwnVal(t.dataset.own); return; }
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
    if (d.card) { var k = d.card, a = arr(get(k)).slice(), v = d.v; if (a.indexOf(v) >= 0) a = a.filter(function (x) { return x !== v; }); else { if (v === 'Open to all') a = ['Open to all']; else { a = a.filter(function (x) { return x !== 'Open to all'; }); a.push(v); } } set(k, a); clearBad(k); save(); buzz(); render(false); return; }
    if (d.fld) { V.field = V.field === d.fld ? '' : d.fld; V.alsoOpen = arr(V.alsoOpen).filter(function (x) { return x !== d.fld; }); save(); buzz(); render(false); return; }
    if (d.unit) { V.payUnit = d.unit; payOk = ''; save(); render(false); return; }
    if (d.add) { addOwnVal(d.add); return; }
    if (d.untag) { var ta = arr(V[d.untag]).slice(); ta.splice(+d.i, 1); V[d.untag] = ta; save(); render(false); return; }
    if (d.jump != null) { goAfterRead = false; cur = Math.max(0, Math.min(S.length - 1, +d.jump || 0)); msg = ''; bad = []; laterOpen = false; save(); render(); return; }
    if (d.open && own(MORE_SET, d.open)) { opened[d.open] = !moreOpen(d.open); render(false); return; }
    if (d.act === 'fix') { goAfterRead = false; fixOpen = !fixOpen; render(false); return; }
    if (d.act === 'browse') { browseOpen = !(browseOpen || !!field()); render(false); return; }
    if (d.act === 'sendnoresume') { noFileOk = true; msg = ''; bad = []; if (S[cur].id === 'confirmSend') { go(1); return; } render(false); return; }
    if (d.act === 'noresume') { goAfterRead = false; clearTimeout(parseT); parseT = null; V.noResume = true; file = null; noFileOk = false; readOk = false; D.resumeName = ''; parsing = false; resTitles = []; fixOpen = false; save(); render(false); var jt = document.getElementById('f_jobNowTitle'); if (jt) jt.focus(); return; }
    if (d.act === 'restart') { leaving = true; try { localStorage.removeItem(KEY); } catch (er) {} location.reload(); return; }
    if (d.act === 'later') { goAfterRead = false; laterOpen = !laterOpen; laterMsg = ''; render(false); var le = document.getElementById('i2lateremail'); if (le) le.focus(); return; }
    if (d.act === 'latersend') { sendLater(); return; }
    if (d.act === 'applink') { askLink(); return; }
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
    else { V[kind] = uniq(arr(V[kind]).concat([v])).slice(0, 15); }
    return 'ok';
  }
  function clearBad(k) { bad = bad.filter(function (x) { return x !== k; }); var id = idOf(k), el = document.getElementById(id) || document.getElementById('g_' + id) || document.getElementById('a_' + k); if (el) { el.removeAttribute('aria-invalid'); el.removeAttribute('aria-describedby'); el.classList.remove('bad'); } }

  /* drag a file onto the drop zone */
  document.addEventListener('dragover', function (e) { if (e.target.closest && e.target.closest('#i2drop')) { e.preventDefault(); e.target.closest('#i2drop').classList.add('over'); } });
  document.addEventListener('dragleave', function (e) { var z = e.target.closest && e.target.closest('#i2drop'); if (z) z.classList.remove('over'); });
  document.addEventListener('drop', function (e) { var z = e.target.closest && e.target.closest('#i2drop'); if (!z) return; e.preventDefault(); z.classList.remove('over'); onFile(e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]); });

  /* start: never past the first screen with a missing required answer (on the location screen, with what to add or check there),
     and a draft saved on a screen this form no longer has says so, once */
  var addedAt = -1, addedText = '';
  function startAt() {
    if (!(cur >= 0) || cur >= S.length) cur = 0;
    addedAt = -1; addedText = '';
    for (var i = 0; i < cur; i++) { var nd = needOf(S[i]); if (nd.length) { addedText = S[i].id === 'where' ? locNote(nd) : ''; cur = i; break; } }
    var was = oldId(D._at);
    if (!addedText && cur > 0 && was && !S.some(function (x) { return x.id === was; })) addedText = 'We made this form shorter. Your answers are kept.';
    if (addedText) addedAt = cur;
  }
  function useState(st) { D = st; V = D.v2; fixMod(); file = null; parsing = false; goAfterRead = false; readOk = false; noFileOk = false; askNoRes = false; cur = atToCur(D._at); startAt(); }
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
