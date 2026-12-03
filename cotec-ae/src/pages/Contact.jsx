import { company } from '../config/company.js';

export default function Contact() {
  return (
    <section className="container section">
      <h1>Contact</h1>
      <p>
        Telephone: <a href={company.phone.href}>{company.phone.display}</a><br />
        Email: <a href={`mailto:${company.email}`}>{company.email}</a>
      </p>
      <p>
        {company.legalName}<br />
        {company.address.line1}<br />
        {company.address.line2}<br />
        {company.address.city}, {company.address.country}
      </p>
      <p className="muted">An enquiry form can be added later.</p>
    </section>
  );
}
