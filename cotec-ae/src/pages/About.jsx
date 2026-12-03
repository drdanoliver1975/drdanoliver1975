import { company } from '../config/company.js';

export default function About() {
  return (
    <section className="container section">
      <h1>About {company.shortName}</h1>
      <p>
        {company.legalName} is registered in Dubai, UAE, and operates from
        {' '}{company.address.line1}, {company.address.line2}.
      </p>
      <p>[Placeholder: company history, team and values from cotec.uk.]</p>
      <dl className="facts">
        <dt>Legal name</dt><dd>{company.legalName}</dd>
        <dt>Registered address</dt>
        <dd>{company.address.line1}, {company.address.line2}, {company.address.city}, {company.address.country}</dd>
        <dt>DUNS</dt><dd>{company.duns}</dd>
      </dl>
    </section>
  );
}
