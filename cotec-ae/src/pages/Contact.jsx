import { company } from '../config/company.js';

export default function Contact() {
  return (
    <section className="container section">
      <h1>Contact</h1>
      <p>
        {company.phones.map((ph) => (
          <span key={ph.href}>
            {ph.label}: <a href={ph.href}>{ph.display}</a><br />
          </span>
        ))}
        Email: <a href={`mailto:${company.email}`}>{company.email}</a>
      </p>
      <p>
        {company.legalName}<br />
        {company.address.line1}<br />
        {company.address.line2}<br />
        {company.address.city}, {company.address.country}
      </p>
      <p className="muted">For course enquiries, please contact Cotec UK on the details above.</p>
    </section>
  );
}
