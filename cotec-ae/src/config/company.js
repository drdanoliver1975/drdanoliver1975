// Single source of truth for registration details shown on the site.
// Edit here only; components read from this file.
export const company = {
  legalName: 'Cotec International Consultancy - FZCO',
  shortName: 'Cotec',
  address: {
    line1: 'IFZA Business Park DDP',
    line2: 'Dubai Silicon Oasis',
    city: 'Dubai',
    country: 'United Arab Emirates',
    postcode: '', // not supplied; left blank on purpose
  },
  phone: {
    display: '+971 50 765 4068', // assumed UAE mobile format from "507654068"; please confirm
    href: 'tel:+971507654068',
  },
  duns: '850116709',
  tradeLicence: '', // "reg. AE" supplied without a licence number; to be added
  email: '', // not supplied
  domain: 'cotec.ae',
};
