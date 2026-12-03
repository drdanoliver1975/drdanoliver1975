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
  tradeLicence: {
    number: '42513', // DIEZ / Dubai Silicon Oasis trade licence
    permitNumber: '006-0042513-060324',
    tradeName: 'COTEC INTERNATIONAL CONSULTANCY - FZCO',
    legalStatus: 'Freezone Company',
    issued: '2024-03-06',
    expires: '2027-03-05',
    issuingAuthority: 'Dubai Integrated Economic Zones Authority (DIEZ)',
    activity: 'Information Technology Consultants',
  },
  premises: {
    unitNumber: '42513-001', // from unit lease
    makani: 'A1 - 3641379065',
    landlord: 'IFZA Property FZCO',
  },
  // Manager contact from the lease and licence. Not shown on the site
  // until the public contact details are confirmed.
  managerName: 'Cindy Cornelia Maria Haast',
  email: '', // public enquiry email not yet confirmed (lease lists cindy@cotec.uk for the GM)
  domain: 'cotec.ae',
  // Establishment card 261079665 was cancelled 2026-03-06 for reissue (confirmed by client).
};
