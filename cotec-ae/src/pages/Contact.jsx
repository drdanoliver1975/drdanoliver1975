import { company } from '../config/company.js';

export default function Contact() {
  return (
    <section className="container section">
      <h1>Contact</h1>
      <p>
        Telephone: <a href={company.phone.href}>{company.phone.display}</a>
      </p>
      <p>
        {company.legalName}<br />
        {company.address.line1}<br />
        {company.address.line2}<br />
        {company.address.city}, {company.address.country}
      </p>
      <p className="muted">An enquiry form will be added once the contact email is confirmed.</p>
    </section>
  );
}
