import { company } from '../config/company.js';

export default function Footer() {
  const addr = company.address;
  return (
    <footer className="site-footer">
      <div className="container footer-grid">
        <div>
          <strong>{company.legalName}</strong>
          <p>
            {addr.line1}<br />
            {addr.line2}<br />
            {addr.city}, {addr.country}
          </p>
        </div>
        <div>
          <p>
            {company.phones.map((ph) => (
              <span key={ph.href}>
                {ph.label}: <a href={ph.href}>{ph.display}</a><br />
              </span>
            ))}
            Email: <a href={`mailto:${company.email}`}>{company.email}</a>
          </p>
          <p>DUNS: {company.duns}</p>
          <p>Trade licence: {company.tradeLicence.number} (DIEZ)</p>
        </div>
      </div>
      <div className="container footer-legal">
        <small>© {new Date().getFullYear()} {company.legalName}. All rights reserved.</small>
      </div>
    </footer>
  );
}
