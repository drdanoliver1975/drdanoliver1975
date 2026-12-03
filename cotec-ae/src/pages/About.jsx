import { company } from '../config/company.js';

export default function About() {
  return (
    <section className="container section">
      <h1>About {company.shortName}</h1>
      <p>
        {company.legalName} is an IT consultancy registered in Dubai, based in the
        Dubai Silicon Oasis free zone. We help organisations choose, set up and
        grow their Microsoft cloud and Dynamics 365 platforms.
      </p>
      <h2>Our approach</h2>
      <p>
        We make learning and technology simple by connecting it to everyday work
        and turning complex ideas into manageable steps. Our training is accessible
        to people at every level, and our consultancy focuses on outcomes the
        business can measure.
      </p>
      <h2>Our mission</h2>
      <p>
        To help IT professionals and businesses use technology well, so that
        individuals reach their goals and organisations grow.
      </p>
      <dl className="facts">
        <dt>Legal name</dt><dd>{company.legalName}</dd>
        <dt>Trade licence</dt><dd>{company.tradeLicence.number} (DIEZ)</dd>
        <dt>Registered address</dt>
        <dd>{company.address.line1}, {company.address.line2}, {company.address.city}, {company.address.country}</dd>
        <dt>DUNS</dt><dd>{company.duns}</dd>
      </dl>
    </section>
  );
}
